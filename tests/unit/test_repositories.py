import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import unquote

import pytest
from aiohttp import web
from opensearchpy import (
    ConflictError,
    ConnectionError,
    ConnectionTimeout,
    NotFoundError,
    TransportError,
)

from app.bootstrap.indices import MAPPINGS
from app.bootstrap.opensearch import build_opensearch
from app.repositories.clients import CLIENTS, OpenSearchClients
from app.repositories.emails import CLIENT_EMAILS, EmailTaken, OpenSearchEmailReservations
from app.schemas.clients import Client, email_key
from app.services.errors import DependencyUnavailable, WriteOutcomeUnknown
from tests.unit.loopback import SettingsFor, closed_port, serve

KEY = email_key("jane.doe@neviswealth.com")
CLIENT_ID = "6f1c2a9e-0b7d-4c55-9a1e-3d2f8b7c4e10"
OTHER_ID = "0b0b5c1d-2e3f-4a5b-8c7d-9e0f1a2b3c4d"
CLIENT = Client(id=CLIENT_ID, first_name="Jane", last_name="Doe", email="jane.doe@neviswealth.com")
SLOW = object()
DROP = object()

Reply = tuple[int, Any] | object
Repositories = tuple[OpenSearchEmailReservations, OpenSearchClients]
Call = Callable[[OpenSearchEmailReservations, OpenSearchClients], Awaitable[object]]


def failure(status: int, kind: str) -> tuple[int, dict[str, Any]]:
    return status, {"error": {"type": kind, "reason": "x"}, "status": status}


def reservation(client_id: str = CLIENT_ID, **extra: object) -> tuple[int, dict[str, Any]]:
    body = {
        "_index": "client-emails-v1",
        "_id": KEY,
        "_version": 1,
        "_seq_no": 7,
        "_primary_term": 2,
        "found": True,
        "_source": {"client_id": client_id},
    }
    return 200, {**body, **extra}


def without_source() -> tuple[int, dict[str, Any]]:
    status, body = reservation()
    del body["_source"]
    return status, body


CREATED = (201, {"_index": "x-v1", "_id": "x", "result": "created", "_seq_no": 0})
DELETED = (200, {"_index": "client-emails-v1", "_id": KEY, "result": "deleted"})
NO_DOCUMENT = (404, {"_index": "client-emails-v1", "_id": KEY, "found": False})
NOT_DELETED = (404, {"_index": "client-emails-v1", "_id": KEY, "result": "not_found"})
VERSION_CONFLICT = failure(409, "version_conflict_engine_exception")
ERROR_ANSWERS = {
    400: failure(400, "illegal_argument_exception"),
    404: failure(404, "index_not_found_exception"),
    429: failure(429, "es_rejected_execution_exception"),
    500: failure(500, "exception"),
    503: failure(503, "unavailable"),
}
CALLS: dict[str, Call] = {
    "reserve": lambda emails, clients: emails.reserve(KEY, CLIENT_ID),
    "save": lambda emails, clients: clients.save(CLIENT),
    "exists": lambda emails, clients: clients.exists(CLIENT_ID),
    "release": lambda emails, clients: emails.release(KEY, CLIENT_ID),
}


@dataclass
class Seen:
    method: str
    path: str
    query: dict[str, str]
    body: Any = None
    raw_path: str = field(default="", compare=False)


class Loopback:
    def __init__(self, *replies: Reply) -> None:
        self.replies = list(replies)
        self.seen: list[Seen] = []

    async def handle(self, request: web.Request) -> web.Response:
        raw = await request.read()
        path = unquote(request.raw_path.partition("?")[0])
        body = json.loads(raw) if raw else None
        self.seen.append(Seen(request.method, path, dict(request.query), body, request.raw_path))
        reply = self.replies[len(self.seen) - 1]
        if reply is DROP:
            assert request.transport is not None
            request.transport.abort()
            return web.Response()
        if reply is SLOW:
            await asyncio.sleep(1)
            reply = CREATED
        assert isinstance(reply, tuple)
        status, answer = reply
        if isinstance(answer, str):
            return web.Response(text=answer, status=status)
        return web.json_response(answer, status=status)


@asynccontextmanager
async def repositories(
    settings_for: SettingsFor, loopback: Loopback, seconds: float = 15
) -> AsyncIterator[Repositories]:
    async with (
        serve(loopback.handle) as url,
        build_opensearch(settings_for(url, seconds)) as client,
    ):
        yield OpenSearchEmailReservations(client), OpenSearchClients(client)


async def run(settings_for: SettingsFor, method: str, *replies: Reply) -> Loopback:
    loopback = Loopback(*replies)
    async with repositories(settings_for, loopback) as (emails, clients):
        await CALLS[method](emails, clients)
    return loopback


async def failing(
    settings_for: SettingsFor, method: str, *replies: Reply, seconds: float = 15
) -> tuple[pytest.ExceptionInfo[DependencyUnavailable], Loopback]:
    loopback = Loopback(*replies)
    async with repositories(settings_for, loopback, seconds) as (emails, clients):
        with pytest.raises(DependencyUnavailable) as caught:
            await CALLS[method](emails, clients)
    assert caught.value.dependency == "opensearch"
    return caught, loopback


@pytest.mark.parametrize("alias", [CLIENTS, CLIENT_EMAILS])
def test_each_repository_uses_an_alias(alias: str) -> None:
    assert alias in {mapping.alias for mapping in MAPPINGS}
    assert alias not in {mapping.index for mapping in MAPPINGS}


async def test_reserve_creates_the_key_with_the_client_id(settings_for: SettingsFor) -> None:
    loopback = await run(settings_for, "reserve", CREATED)

    assert loopback.seen == [
        Seen("PUT", f"/client-emails/_create/{KEY}", {}, {"client_id": CLIENT_ID})
    ]


async def test_an_existing_reservation_raises_email_taken(settings_for: SettingsFor) -> None:
    loopback = Loopback(VERSION_CONFLICT)
    async with repositories(settings_for, loopback) as (emails, _):
        with pytest.raises(EmailTaken) as caught:
            await emails.reserve(KEY, CLIENT_ID)

    assert isinstance(caught.value.__cause__, ConflictError)
    assert len(loopback.seen) == 1


@pytest.mark.parametrize(
    "key",
    ["a/b@x.com", "a?b@x.com", "a#b@x.com", "a%2Fb@x.com", "a b\\c@x.com", "zoë@bücher.de"],
)
async def test_the_key_is_sent_as_one_opaque_path_segment(
    settings_for: SettingsFor, key: str
) -> None:
    loopback = Loopback(CREATED)
    async with repositories(settings_for, loopback) as (emails, _):
        await emails.reserve(key, CLIENT_ID)

    [seen] = loopback.seen
    assert seen.path == f"/client-emails/_create/{key}"
    assert seen.query == {}
    assert "?" not in seen.raw_path
    assert "#" not in seen.raw_path
    assert "/" not in seen.raw_path.removeprefix("/client-emails/_create/")


async def test_save_creates_the_client_and_waits_for_refresh(settings_for: SettingsFor) -> None:
    loopback = await run(settings_for, "save", CREATED)

    assert loopback.seen == [
        Seen(
            "PUT",
            f"/clients/_create/{CLIENT_ID}",
            {"refresh": "wait_for"},
            {
                "id": CLIENT_ID,
                "first_name": "Jane",
                "last_name": "Doe",
                "email": "jane.doe@neviswealth.com",
                "description": None,
                "social_links": [],
            },
        )
    ]


async def test_a_duplicate_client_id_is_unavailable_not_taken(settings_for: SettingsFor) -> None:
    caught, loopback = await failing(settings_for, "save", VERSION_CONFLICT)

    assert type(caught.value) is DependencyUnavailable
    assert isinstance(caught.value.__cause__, ConflictError)
    assert len(loopback.seen) == 1


@pytest.mark.parametrize(
    ("reply", "expected"),
    [((200, {"_id": CLIENT_ID, "found": True}), True), (NO_DOCUMENT, False)],
    ids=["found", "missing"],
)
async def test_exists_reads_the_client_without_its_source(
    settings_for: SettingsFor, reply: Reply, expected: bool
) -> None:
    loopback = Loopback(reply)
    async with repositories(settings_for, loopback) as (_, clients):
        assert await clients.exists(CLIENT_ID) is expected

    assert loopback.seen == [Seen("GET", f"/clients/_doc/{CLIENT_ID}", {"_source": "false"})]


async def test_release_deletes_this_clients_reservation(settings_for: SettingsFor) -> None:
    loopback = await run(settings_for, "release", reservation(), DELETED)

    assert loopback.seen == [
        Seen("GET", f"/client-emails/_doc/{KEY}", {}),
        Seen(
            "DELETE",
            f"/client-emails/_doc/{KEY}",
            {"if_seq_no": "7", "if_primary_term": "2"},
        ),
    ]


@pytest.mark.parametrize(
    ("replies", "methods"),
    [
        ((NO_DOCUMENT,), ["GET"]),
        ((reservation(OTHER_ID),), ["GET"]),
        ((reservation(), VERSION_CONFLICT), ["GET", "DELETE"]),
        ((reservation(), NOT_DELETED), ["GET", "DELETE"]),
    ],
    ids=["missing", "another-client", "changed-before-delete", "deleted-before-delete"],
)
async def test_release_leaves_a_missing_or_changed_reservation(
    settings_for: SettingsFor, replies: tuple[Reply, ...], methods: list[str]
) -> None:
    loopback = await run(settings_for, "release", *replies)

    assert [seen.method for seen in loopback.seen] == methods


@pytest.mark.parametrize("status", ERROR_ANSWERS)
@pytest.mark.parametrize("method", CALLS)
async def test_an_error_answer_is_unavailable(
    settings_for: SettingsFor, method: str, status: int
) -> None:
    caught, loopback = await failing(settings_for, method, ERROR_ANSWERS[status])

    assert not isinstance(caught.value, WriteOutcomeUnknown)
    cause = caught.value.__cause__
    assert isinstance(cause, TransportError)
    assert cause.status_code == status
    assert len(loopback.seen) == 1


@pytest.mark.parametrize("method", ["exists", "release"])
async def test_a_404_that_is_not_json_is_unavailable(
    settings_for: SettingsFor, method: str
) -> None:
    caught, loopback = await failing(settings_for, method, (404, "Not Found"))

    assert type(caught.value) is DependencyUnavailable
    assert isinstance(caught.value.__cause__, NotFoundError)
    assert len(loopback.seen) == 1


async def test_a_missing_index_on_release_s_delete_is_unavailable(
    settings_for: SettingsFor,
) -> None:
    caught, loopback = await failing(settings_for, "release", reservation(), ERROR_ANSWERS[404])

    assert type(caught.value) is DependencyUnavailable
    cause = caught.value.__cause__
    assert isinstance(cause, TransportError)
    assert cause.status_code == 404
    assert [seen.method for seen in loopback.seen] == ["GET", "DELETE"]


@pytest.mark.parametrize(
    ("method", "replies"),
    [("reserve", (SLOW,)), ("save", (SLOW,)), ("release", (reservation(), SLOW))],
    ids=["reserve", "save", "release"],
)
async def test_a_timed_out_write_is_outcome_unknown(
    settings_for: SettingsFor, method: str, replies: tuple[Reply, ...]
) -> None:
    caught, loopback = await failing(settings_for, method, *replies, seconds=0.3)

    assert isinstance(caught.value, WriteOutcomeUnknown)
    assert isinstance(caught.value.__cause__, ConnectionTimeout)
    assert len(loopback.seen) == len(replies)


@pytest.mark.parametrize("method", ["exists", "release"])
async def test_a_timed_out_read_is_unavailable(settings_for: SettingsFor, method: str) -> None:
    caught, loopback = await failing(settings_for, method, SLOW, seconds=0.3)

    assert not isinstance(caught.value, WriteOutcomeUnknown)
    assert isinstance(caught.value.__cause__, ConnectionTimeout)
    assert [seen.method for seen in loopback.seen] == ["GET"]


@pytest.mark.parametrize(
    ("method", "replies"),
    [("reserve", (DROP,)), ("save", (DROP,)), ("release", (reservation(), DROP))],
    ids=["reserve", "save", "release"],
)
async def test_a_write_dropped_after_it_was_sent_is_outcome_unknown(
    settings_for: SettingsFor, method: str, replies: tuple[Reply, ...]
) -> None:
    caught, loopback = await failing(settings_for, method, *replies)

    assert len(loopback.seen) == len(replies)
    assert isinstance(caught.value, WriteOutcomeUnknown)
    cause = caught.value.__cause__
    assert isinstance(cause, ConnectionError)
    assert not isinstance(cause, ConnectionTimeout)


@pytest.mark.parametrize("method", ["exists", "release"])
async def test_a_dropped_read_is_unavailable(settings_for: SettingsFor, method: str) -> None:
    caught, loopback = await failing(settings_for, method, DROP)

    assert [seen.method for seen in loopback.seen] == ["GET"]
    assert not isinstance(caught.value, WriteOutcomeUnknown)
    assert isinstance(caught.value.__cause__, ConnectionError)


@pytest.mark.parametrize("method", CALLS)
async def test_a_refused_connection_is_unavailable(settings_for: SettingsFor, method: str) -> None:
    url = f"http://127.0.0.1:{closed_port()}"

    async with build_opensearch(settings_for(url)) as client:
        with pytest.raises(DependencyUnavailable) as caught:
            await CALLS[method](OpenSearchEmailReservations(client), OpenSearchClients(client))

    assert not isinstance(caught.value, WriteOutcomeUnknown)
    assert caught.value.dependency == "opensearch"
    cause = caught.value.__cause__
    assert isinstance(cause, ConnectionError)
    assert not isinstance(cause, ConnectionTimeout)


@pytest.mark.parametrize(
    ("method", "reply"),
    [
        pytest.param("reserve", (200, {}), id="reserve"),
        pytest.param("save", (200, {}), id="save"),
        pytest.param("exists", (200, {}), id="exists"),
        *(pytest.param(method, (200, []), id=f"{method}-not-a-dict") for method in CALLS),
        pytest.param("release", reservation(_seq_no=None), id="release-no-seq-no"),
        pytest.param("release", reservation(_primary_term=None), id="release-no-primary-term"),
        pytest.param("release", without_source(), id="release-no-source"),
        pytest.param("release", reservation(_source=None), id="release-null-source"),
        pytest.param("release", reservation(_source={}), id="release-no-client-id"),
        pytest.param("release", reservation(_source={"client_id": 5}), id="release-int-client-id"),
    ],
)
async def test_an_unexpected_answer_is_unavailable(
    settings_for: SettingsFor, method: str, reply: Reply
) -> None:
    caught, loopback = await failing(settings_for, method, reply)

    assert type(caught.value) is DependencyUnavailable
    assert caught.value.reason == "unexpected response"
    assert len(loopback.seen) == 1
