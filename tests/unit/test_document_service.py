import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from app.schemas.clients import Client
from app.schemas.documents import document_create_model
from app.services.documents import create_document
from app.services.errors import (
    DependencyFailed,
    DependencyTimeout,
    DependencyUnavailable,
    NotFound,
    WriteOutcomeUnknown,
)
from tests.fakes import FakeClients, FakeDocuments, FakeSummarizer

SERVICE = "app.services.documents"
TITLE = "Quarterly energy statement"
CONTENT = "The electricity supply rate rose this month, so the direct debit changed."
SUMMARY = "An energy statement about a higher electricity rate."
USES = "Proof of payment, record of energy charges"
DATA = document_create_model(20000)(title=TITLE, content=CONTENT)


@pytest.fixture(autouse=True)
def service_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger=SERVICE)


@pytest.fixture
def client_id() -> str:
    return str(uuid4())


@pytest.fixture
def clients(client_id: str) -> FakeClients:
    fake = FakeClients()
    fake.clients[client_id] = Client(
        id=client_id, first_name="Jane", last_name="Doe", email="jane@neviswealth.com"
    )
    return fake


@pytest.fixture
def summarizer() -> FakeSummarizer:
    return FakeSummarizer(SUMMARY, USES)


@pytest.fixture
def documents() -> FakeDocuments:
    return FakeDocuments()


def service_records(caplog: pytest.LogCaptureFixture, level: int) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == SERVICE and r.levelno == level]


def assert_no_text(caplog: pytest.LogCaptureFixture) -> None:
    for record in caplog.records:
        logged = record.getMessage() + repr(vars(record))
        for text in (TITLE, CONTENT, SUMMARY, USES):
            assert text not in logged


async def test_a_document_is_summarised_saved_and_returned(
    client_id: str,
    clients: FakeClients,
    summarizer: FakeSummarizer,
    documents: FakeDocuments,
    caplog: pytest.LogCaptureFixture,
) -> None:
    before = datetime.now(UTC)

    created = await create_document(client_id, DATA, clients, summarizer, documents)

    assert UUID(created.id).version == 4
    assert created.client_id == client_id
    assert (created.title, created.content, created.summary) == (TITLE, CONTENT, SUMMARY)
    assert created.created_at.tzinfo == UTC
    assert before <= created.created_at <= datetime.now(UTC) + timedelta(seconds=1)
    assert summarizer.calls == [(TITLE, CONTENT)]
    assert summarizer.uses_calls == [(TITLE, CONTENT)]
    assert documents.saved == {created.id: created}
    assert documents.uses == {created.id: USES}
    assert "uses" not in created.model_dump()
    [record] = service_records(caplog, logging.INFO)
    assert record.getMessage() == "Document created"
    fields = vars(record)
    assert fields["context"] == {"client_id": client_id, "document_id": created.id}
    for name in ("summary_seconds", "uses_seconds", "save_seconds"):
        assert isinstance(fields[name], float)
        assert fields[name] >= 0
    assert_no_text(caplog)


async def test_without_uses_expansion_no_uses_line_is_asked_for_or_saved(
    client_id: str,
    clients: FakeClients,
    summarizer: FakeSummarizer,
    documents: FakeDocuments,
    caplog: pytest.LogCaptureFixture,
) -> None:
    created = await create_document(
        client_id, DATA, clients, summarizer, documents, uses_expansion=False
    )

    assert created.summary == SUMMARY
    assert summarizer.calls == [(TITLE, CONTENT)]
    assert summarizer.uses_calls == []
    assert documents.saved == {created.id: created}
    assert documents.uses == {created.id: None}
    [record] = service_records(caplog, logging.INFO)
    assert vars(record)["uses_seconds"] is None


async def test_each_document_gets_its_own_id(
    client_id: str, clients: FakeClients, summarizer: FakeSummarizer, documents: FakeDocuments
) -> None:
    data = DATA

    first = await create_document(client_id, data, clients, summarizer, documents)
    second = await create_document(client_id, data, clients, summarizer, documents)

    assert first.id != second.id
    assert len(documents.saved) == 2


@pytest.mark.parametrize(
    "transform",
    [
        lambda value: "abc",
        lambda value: "",
        lambda value: value.upper(),
        lambda value: value.replace("-", ""),
        lambda value: "{" + value + "}",
        lambda value: "urn:uuid:" + value,
        lambda value: value + " ",
    ],
    ids=["word", "empty", "uppercase", "no-hyphens", "braces", "urn", "trailing-space"],
)
async def test_a_non_canonical_id_is_not_found_before_any_call(
    client_id: str,
    summarizer: FakeSummarizer,
    documents: FakeDocuments,
    transform: Callable[[str], str],
) -> None:
    clients = FakeClients({"exists": AssertionError("exists was called")})

    with pytest.raises(NotFound) as raised:
        await create_document(
            transform(client_id),
            DATA,
            clients,
            summarizer,
            documents,
        )

    assert raised.value.detail == "Client not found"
    assert summarizer.calls == []
    assert documents.calls == []


async def test_an_unknown_client_is_not_found_and_nothing_is_summarised(
    clients: FakeClients, summarizer: FakeSummarizer, documents: FakeDocuments
) -> None:
    with pytest.raises(NotFound) as raised:
        await create_document(str(uuid4()), DATA, clients, summarizer, documents)

    assert raised.value.detail == "Client not found"
    assert summarizer.calls == []
    assert documents.calls == []


async def test_a_failed_client_check_is_raised_and_nothing_is_summarised(
    client_id: str, summarizer: FakeSummarizer, documents: FakeDocuments
) -> None:
    error = DependencyUnavailable("opensearch")
    clients = FakeClients({"exists": error})

    with pytest.raises(DependencyUnavailable) as raised:
        await create_document(client_id, DATA, clients, summarizer, documents)

    assert raised.value is error
    assert summarizer.calls == []
    assert documents.calls == []


@pytest.mark.parametrize(
    "error",
    [
        DependencyFailed("ollama", "The summary is empty"),
        DependencyUnavailable("ollama", "Ollama could not be reached"),
        DependencyTimeout("ollama", "No summary within SUMMARY_TIMEOUT_SECONDS"),
    ],
    ids=["failed", "unavailable", "timeout"],
)
async def test_a_summary_failure_is_raised_and_nothing_is_saved(
    client_id: str,
    clients: FakeClients,
    summarizer: FakeSummarizer,
    documents: FakeDocuments,
    error: Exception,
    caplog: pytest.LogCaptureFixture,
) -> None:
    summarizer.error = error

    with pytest.raises(type(error)) as raised:
        await create_document(client_id, DATA, clients, summarizer, documents)

    assert raised.value is error
    assert documents.calls == []
    assert summarizer.uses_calls == []
    assert service_records(caplog, logging.INFO) == []
    assert_no_text(caplog)


@pytest.mark.parametrize(
    "error",
    [
        DependencyFailed("ollama", "The uses line is empty"),
        DependencyUnavailable("ollama", "Ollama could not be reached"),
        DependencyTimeout("ollama", "No summary within SUMMARY_TIMEOUT_SECONDS"),
    ],
    ids=["failed", "unavailable", "timeout"],
)
async def test_a_uses_failure_is_raised_and_nothing_is_saved(
    client_id: str,
    clients: FakeClients,
    summarizer: FakeSummarizer,
    documents: FakeDocuments,
    error: Exception,
    caplog: pytest.LogCaptureFixture,
) -> None:
    summarizer.uses_error = error

    with pytest.raises(type(error)) as raised:
        await create_document(client_id, DATA, clients, summarizer, documents)

    assert raised.value is error
    assert summarizer.calls == [(TITLE, CONTENT)]
    assert documents.calls == []
    assert service_records(caplog, logging.INFO) == []
    assert_no_text(caplog)


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (DependencyUnavailable("opensearch"), "Document not saved"),
        (WriteOutcomeUnknown("opensearch"), "Document save outcome unknown; it may be stored"),
        (RuntimeError("boom"), "Document not saved"),
    ],
    ids=["failed", "outcome-unknown", "other"],
)
async def test_a_failed_save_is_raised_and_logs_the_ids(
    client_id: str,
    clients: FakeClients,
    summarizer: FakeSummarizer,
    documents: FakeDocuments,
    caplog: pytest.LogCaptureFixture,
    error: Exception,
    message: str,
) -> None:
    documents.error = error

    with pytest.raises(type(error)) as raised:
        await create_document(client_id, DATA, clients, summarizer, documents)

    assert raised.value is error
    [attempted] = documents.calls
    assert documents.saved == {}
    [record] = service_records(caplog, logging.ERROR)
    assert record.getMessage() == message
    assert vars(record)["context"] == {"client_id": client_id, "document_id": attempted.id}
    assert service_records(caplog, logging.INFO) == []
    assert_no_text(caplog)
