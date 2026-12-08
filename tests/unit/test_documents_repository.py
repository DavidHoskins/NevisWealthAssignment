import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any, cast
from uuid import uuid4

import pytest
from aiohttp import web
from opensearchpy import (
    AsyncOpenSearch,
    ConflictError,
    ConnectionError,
    ConnectionTimeout,
    RequestError,
    SerializationError,
    TransportError,
)

from app.bootstrap.opensearch import build_opensearch
from app.repositories.documents import Documents, OpenSearchDocuments, uses_phrases
from app.schemas.documents import Document
from app.services.errors import DependencyUnavailable, WriteOutcomeUnknown
from tests.fakes import FakeDocuments
from tests.unit.loopback import Handler, SettingsFor, closed_port, serve

TITLE = "Quarterly statement marker-7f3a"
CONTENT = "The supply rate rose marker-9c1d."
USES = "Proof of payment, billing information"


def body(status: int, error_type: str, reason: str) -> dict[str, Any]:
    cause = {"type": error_type, "reason": reason}
    return {"error": {"root_cause": [cause], **cause}, "status": status}


class FakeOpenSearch:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.error: BaseException | None = None
        self.answer: object = {"_id": "x", "result": "created"}

    async def create(
        self, *, index: str, id: str, body: dict[str, Any], params: dict[str, str]
    ) -> object:
        self.calls.append({"index": index, "id": id, "body": body, "params": params})
        if self.error is not None:
            raise self.error
        return self.answer


def document() -> Document:
    return Document(
        id=str(uuid4()),
        client_id=str(uuid4()),
        title=TITLE,
        content=CONTENT,
        created_at=datetime(2026, 12, 8, 11, 0, tzinfo=timezone(timedelta(hours=2))),
        summary="A summary.",
    )


def repository(fake: FakeOpenSearch) -> OpenSearchDocuments:
    return OpenSearchDocuments(cast(AsyncOpenSearch, fake))


async def test_save_creates_through_the_alias_with_wait_for_and_the_uses_line() -> None:
    fake = FakeOpenSearch()
    saved = document()

    await repository(fake).save(saved, USES)

    assert fake.calls == [
        {
            "index": "documents",
            "id": saved.id,
            "body": {
                "id": saved.id,
                "client_id": saved.client_id,
                "title": TITLE,
                "content": CONTENT,
                "created_at": "2026-12-08T09:00:00Z",
                "summary": "A summary.",
                "uses": ["Proof of payment", "billing information"],
            },
            "params": {"refresh": "wait_for"},
        }
    ]


@pytest.mark.parametrize(
    ("line", "phrases"),
    [
        pytest.param(
            "Record of payment, proof of address, billing information, utility usage.",
            ["Record of payment", "proof of address", "billing information", "utility usage"],
            id="trailing-full-stop",
        ),
        pytest.param(
            "  proof of income ,proof of employment  ",
            ["proof of income", "proof of employment"],
            id="spaces",
        ),
        pytest.param("proof of identity", ["proof of identity"], id="one-phrase"),
        pytest.param("proof of address, , ,. ,billing", ["proof of address", "billing"], id="gaps"),
        pytest.param(
            "Proof of address, proof of payment, proof of address., PROOF OF PAYMENT",
            ["Proof of address", "proof of payment"],
            id="duplicates",
        ),
        pytest.param("a, b, c, d, e, f, g", ["a", "b", "c", "d", "e"], id="at-most-five"),
        pytest.param(" . ", [], id="nothing-left"),
    ],
)
def test_the_uses_line_is_split_into_phrases(line: str, phrases: list[str]) -> None:
    assert uses_phrases(line) == phrases


async def test_save_without_a_uses_line_leaves_the_field_out() -> None:
    fake = FakeOpenSearch()
    saved = document()

    await repository(fake).save(saved, None)

    [call] = fake.calls
    assert call["body"] == saved.model_dump(mode="json")
    assert "uses" not in call["body"]


ERROR_ANSWERS = [
    pytest.param(
        RequestError(
            400,
            "illegal_argument_exception",
            body(
                400,
                "illegal_argument_exception",
                "Model not ready yet. Please deploy the model first.",
            ),
        ),
        id="model-not-ready",
    ),
    pytest.param(
        TransportError(500, "status_exception", {"error": {"type": "status_exception"}}),
        id="restart-window",
    ),
    pytest.param(
        TransportError(
            500,
            "illegal_state_exception",
            body(
                500,
                "illegal_state_exception",
                "analyzer standard throws exception: The number of tokens produced by calling "
                "_analyze has exceeded the allowed maximum of [25000].",
            ),
        ),
        id="token-limit",
    ),
    pytest.param(
        TransportError(
            429,
            "circuit_breaking_exception",
            body(
                429,
                "circuit_breaking_exception",
                "Memory Circuit Breaker is open, please check your resources!",
            ),
        ),
        id="ml-memory-breaker",
    ),
    pytest.param(
        ConflictError(
            409,
            "version_conflict_engine_exception",
            body(
                409,
                "version_conflict_engine_exception",
                "[d1]: version conflict, document already exists (current version [1])",
            ),
        ),
        id="conflict",
    ),
    pytest.param(
        TransportError(503, "cluster_block_exception", body(503, "cluster_block_exception", "")),
        id="unavailable",
    ),
    pytest.param(SerializationError("cannot serialize"), id="serialization"),
]


@pytest.mark.parametrize("error", ERROR_ANSWERS)
async def test_an_error_answer_or_other_failure_is_unavailable_not_outcome_unknown(
    error: Exception,
) -> None:
    fake = FakeOpenSearch()
    fake.error = error

    with pytest.raises(DependencyUnavailable) as raised:
        await repository(fake).save(document(), USES)

    assert type(raised.value) is DependencyUnavailable
    assert raised.value.dependency == "opensearch"
    assert raised.value.__cause__ is error


@pytest.mark.parametrize("answer", [{}, {"_id": "x", "result": "updated"}, [], "created"], ids=str)
async def test_an_answer_that_is_not_created_is_unexpected(answer: object) -> None:
    fake = FakeOpenSearch()
    fake.answer = answer

    with pytest.raises(DependencyUnavailable) as raised:
        await repository(fake).save(document(), USES)

    assert type(raised.value) is DependencyUnavailable
    assert raised.value.dependency == "opensearch"
    assert raised.value.reason == "unexpected response"


async def test_no_document_text_reaches_the_error() -> None:
    fake = FakeOpenSearch()
    fake.error = RequestError(
        400,
        "mapper_parsing_exception",
        body(
            400,
            "mapper_parsing_exception",
            f"failed to parse field [title] of type [text]. Preview of field's value: '{TITLE}'",
        ),
    )

    with pytest.raises(DependencyUnavailable) as raised:
        await repository(fake).save(document(), USES)

    shown = f"{raised.value.reason} {raised.value.fields} {raised.value} {raised.value!r}"
    for marker in ("marker-7f3a", "marker-9c1d"):
        assert marker not in shown


async def slow(request: web.Request) -> web.StreamResponse:
    await asyncio.sleep(1)
    return web.json_response({"_id": "x", "result": "created"}, status=201)


async def drop(request: web.Request) -> web.StreamResponse:
    await request.read()
    assert request.transport is not None
    request.transport.abort()
    return web.Response()


async def save_against(
    settings_for: SettingsFor, url: str, seconds: float
) -> DependencyUnavailable:
    async with build_opensearch(settings_for(url, seconds)) as client:
        with pytest.raises(DependencyUnavailable) as raised:
            await OpenSearchDocuments(client).save(document(), USES)
    assert raised.value.dependency == "opensearch"
    return raised.value


@pytest.mark.parametrize(
    ("handler", "seconds", "cause"),
    [(slow, 0.3, ConnectionTimeout), (drop, 15, ConnectionError)],
    ids=["timed-out", "dropped"],
)
async def test_a_save_sent_without_an_answer_is_outcome_unknown(
    settings_for: SettingsFor, handler: Handler, seconds: float, cause: type[Exception]
) -> None:
    seen: list[str] = []

    async def counted(request: web.Request) -> web.StreamResponse:
        seen.append(request.method)
        return await handler(request)

    async with serve(counted) as url:
        error = await save_against(settings_for, url, seconds)

    assert isinstance(error, WriteOutcomeUnknown)
    assert isinstance(error.__cause__, cause)
    assert seen == ["PUT"]


async def test_a_refused_connection_is_unavailable(settings_for: SettingsFor) -> None:
    error = await save_against(settings_for, f"http://127.0.0.1:{closed_port()}", 15)

    assert not isinstance(error, WriteOutcomeUnknown)
    cause = error.__cause__
    assert isinstance(cause, ConnectionError)
    assert not isinstance(cause, ConnectionTimeout)


def through_the_client() -> tuple[Documents, Callable[[], None]]:
    fake = FakeOpenSearch()

    def fail() -> None:
        fake.error = TransportError(500, "illegal_state_exception", {})

    return repository(fake), fail


def through_the_fake() -> tuple[Documents, Callable[[], None]]:
    fake = FakeDocuments()

    def fail() -> None:
        fake.error = DependencyUnavailable("opensearch")

    return fake, fail


@pytest.mark.parametrize("build", [through_the_client, through_the_fake], ids=["client", "fake"])
async def test_the_fake_and_the_repository_agree(
    build: Callable[[], tuple[Documents, Callable[[], None]]],
) -> None:
    documents, fail = build()

    await documents.save(document(), USES)
    fail()

    with pytest.raises(DependencyUnavailable) as raised:
        await documents.save(document(), USES)
    assert raised.value.dependency == "opensearch"


async def test_the_fake_keeps_what_it_saved_and_refuses_a_duplicate() -> None:
    fake = FakeDocuments()
    first = document()

    await fake.save(first, USES)
    with pytest.raises(DependencyUnavailable):
        await fake.save(first.model_copy(update={"title": "Other"}), "Other uses")

    assert fake.saved == {first.id: first}
    assert fake.uses == {first.id: USES}
    assert [call.id for call in fake.calls] == [first.id, first.id]
