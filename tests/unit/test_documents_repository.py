from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any, cast
from uuid import uuid4

import pytest
from opensearchpy import (
    AsyncOpenSearch,
    ConflictError,
    ConnectionError,
    ConnectionTimeout,
    RequestError,
    TransportError,
)

from app.repositories.documents import Documents, OpenSearchDocuments, uses_phrases
from app.schemas.documents import Document
from app.services.errors import DependencyUnavailable
from tests.fakes import FakeDocuments

TITLE = "Quarterly statement marker-7f3a"
CONTENT = "The supply rate rose marker-9c1d."
USES = "Proof of payment, billing information"
FAILED = "The document save failed"
TIMED_OUT = "The document save timed out; it may still be stored"
REFUSED_CONNECTION = (
    "Cannot connect to host opensearch:9200 ssl:default [Connect call failed ('172.18.0.2', 9200)]"
)


def body(status: int, error_type: str, reason: str) -> dict[str, Any]:
    cause = {"type": error_type, "reason": reason}
    return {"error": {"root_cause": [cause], **cause}, "status": status}


class FakeOpenSearch:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.error: BaseException | None = None

    async def create(
        self, *, index: str, id: str, body: dict[str, Any], params: dict[str, str]
    ) -> dict[str, str]:
        self.calls.append({"index": index, "id": id, "body": body, "params": params})
        if self.error is not None:
            raise self.error
        return {"result": "created"}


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


FAILURES = [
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
        400,
        "illegal_argument_exception",
        id="model-not-ready",
    ),
    pytest.param(
        TransportError(500, "status_exception", {"error": {"type": "status_exception"}}),
        500,
        "status_exception",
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
        500,
        "illegal_state_exception",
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
        429,
        "circuit_breaking_exception",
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
        409,
        "version_conflict_engine_exception",
        id="conflict",
    ),
    pytest.param(
        ConnectionError("N/A", REFUSED_CONNECTION, OSError(REFUSED_CONNECTION)),
        "N/A",
        REFUSED_CONNECTION,
        id="connection-refused",
    ),
    pytest.param(
        TransportError(503, "cluster_block_exception", body(503, "cluster_block_exception", "")),
        503,
        "cluster_block_exception",
        id="unavailable",
    ),
    pytest.param(
        TransportError(500, "x" * 150, {}),
        500,
        "x" * 100,
        id="long-error-type",
    ),
    pytest.param(
        TransportError(500, {"type": "unexpected"}, {}),
        500,
        None,
        id="error-type-not-text",
    ),
]


@pytest.mark.parametrize(("error", "status_code", "opensearch_error"), FAILURES)
async def test_every_opensearch_failure_is_dependency_unavailable(
    error: TransportError, status_code: object, opensearch_error: str | None
) -> None:
    fake = FakeOpenSearch()
    fake.error = error

    with pytest.raises(DependencyUnavailable) as raised:
        await repository(fake).save(document(), USES)

    assert raised.value.dependency == "opensearch"
    assert raised.value.reason == FAILED
    assert raised.value.fields == {"status_code": status_code, "opensearch_error": opensearch_error}
    assert raised.value.__cause__ is error


async def test_a_timeout_says_the_document_may_be_stored() -> None:
    fake = FakeOpenSearch()
    fake.error = ConnectionTimeout("TIMEOUT", "timed out", TimeoutError())

    with pytest.raises(DependencyUnavailable) as raised:
        await repository(fake).save(document(), USES)

    assert raised.value.dependency == "opensearch"
    assert raised.value.reason == TIMED_OUT
    assert raised.value.fields == {"status_code": "TIMEOUT", "opensearch_error": "timed out"}
    assert raised.value.__cause__ is fake.error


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


def through_the_client() -> tuple[Documents, Callable[[], None]]:
    fake = FakeOpenSearch()

    def fail() -> None:
        fake.error = TransportError(500, "illegal_state_exception", {})

    return repository(fake), fail


def through_the_fake() -> tuple[Documents, Callable[[], None]]:
    fake = FakeDocuments()

    def fail() -> None:
        fake.error = DependencyUnavailable("opensearch", FAILED)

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
