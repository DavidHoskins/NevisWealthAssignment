import logging
from datetime import UTC, datetime
from typing import Any, cast

import pytest
from opensearchpy import AsyncOpenSearch, ConnectionError, ConnectionTimeout, TransportError

from app.repositories.clients import OpenSearchClients
from app.repositories.documents import OpenSearchDocuments
from app.schemas.clients import Client
from app.schemas.documents import DocumentSummary
from app.search.queries import client_query, document_query
from app.services.errors import DependencyUnavailable, WriteOutcomeUnknown

Q = "marker-7f3a"
CLIENT = Client(
    id="00000000-0000-4000-8000-000000000001",
    first_name="Jane",
    last_name="Doe",
    email="jane.doe@neviswealth.com",
    description=None,
    social_links=[],
)
SUMMARY = DocumentSummary(
    id="10000000-0000-4000-8000-000000000001",
    client_id=CLIENT.id,
    title="Electricity bill",
    summary="A bill.",
    created_at=datetime(2026, 12, 8, tzinfo=UTC),
)


class FakeOpenSearch:
    def __init__(self, answer: object) -> None:
        self.answer = answer
        self.calls: list[dict[str, Any]] = []

    async def search(self, *, index: str, body: dict[str, Any]) -> object:
        self.calls.append({"index": index, "body": body})
        if isinstance(self.answer, BaseException):
            raise self.answer
        return self.answer


def answer(*hits: dict[str, Any]) -> dict[str, Any]:
    return {"hits": {"total": {"value": len(hits)}, "hits": list(hits)}}


def client_hit(source: dict[str, Any], score: float = 7.5) -> dict[str, Any]:
    return {
        "_index": "clients-v1",
        "_id": source.get("id"),
        "_score": score,
        "_source": source,
        "matched_queries": ["token", "prefix"],
        "sort": [score, source.get("id")],
    }


def document_hit(source: dict[str, Any], score: float = 0.8) -> dict[str, Any]:
    return {"_index": "documents-v1", "_id": source.get("id"), "_score": score, "_source": source}


def clients(fake: FakeOpenSearch) -> OpenSearchClients:
    return OpenSearchClients(cast(AsyncOpenSearch, fake))


def documents(fake: FakeOpenSearch) -> OpenSearchDocuments:
    return OpenSearchDocuments(cast(AsyncOpenSearch, fake))


async def find_clients(fake: FakeOpenSearch) -> list[Client]:
    return await clients(fake).search(Q, 7)


async def find_documents(fake: FakeOpenSearch) -> list[DocumentSummary]:
    return await documents(fake).search(Q, 5, 0.35)


SOURCE = SUMMARY.model_dump(mode="json")
MALFORMED: dict[str, object] = {
    "not-a-mapping": ["x"],
    "no-hits": {"took": 1},
    "hits-not-a-mapping": {"hits": []},
    "hit-list-not-a-list": {"hits": {"hits": {}}},
    "hit-not-a-mapping": {"hits": {"hits": ["x"]}},
    "no-source": {"hits": {"hits": [{"_id": "x", "_score": 1.0}]}},
}
SEARCHES = {"clients": find_clients, "documents": find_documents}


async def test_the_client_search_sends_the_client_query_through_the_alias() -> None:
    fake = FakeOpenSearch(answer(client_hit(CLIENT.model_dump()), client_hit(CLIENT.model_dump())))

    found = await find_clients(fake)

    assert found == [CLIENT, CLIENT]
    assert fake.calls == [{"index": "clients", "body": client_query(Q, 7)}]


async def test_the_document_search_sends_the_hybrid_query_through_the_alias() -> None:
    fake = FakeOpenSearch(answer(document_hit(SOURCE)))

    found = await find_documents(fake)

    assert found == [SUMMARY]
    assert fake.calls == [{"index": "documents", "body": document_query(Q, 5, 0.35)}]


@pytest.mark.parametrize("search", SEARCHES.values(), ids=list(SEARCHES))
async def test_no_hits_is_an_empty_list(search: Any) -> None:
    assert await search(FakeOpenSearch(answer())) == []


@pytest.mark.parametrize("search", SEARCHES.values(), ids=list(SEARCHES))
@pytest.mark.parametrize(
    "error",
    [
        ConnectionError("N/A", "refused", OSError("refused")),
        ConnectionTimeout("TIMEOUT", "timed out", TimeoutError()),
        TransportError(500, "search_phase_execution_exception", {}),
        TransportError(400, "illegal_argument_exception", {}),
    ],
    ids=["connection", "timeout", "500", "400"],
)
async def test_an_opensearch_failure_is_dependency_unavailable(
    search: Any, error: Exception
) -> None:
    with pytest.raises(DependencyUnavailable) as raised:
        await search(FakeOpenSearch(error))

    assert not isinstance(raised.value, WriteOutcomeUnknown)
    assert raised.value.dependency == "opensearch"
    assert raised.value.__cause__ is error


@pytest.mark.parametrize("search", SEARCHES.values(), ids=list(SEARCHES))
@pytest.mark.parametrize("reply", MALFORMED.values(), ids=list(MALFORMED))
async def test_an_answer_of_the_wrong_shape_is_dependency_unavailable(
    search: Any, reply: object
) -> None:
    with pytest.raises(DependencyUnavailable) as raised:
        await search(FakeOpenSearch(reply))

    assert raised.value.reason == "unexpected response"


@pytest.mark.parametrize(
    "source",
    [
        {**CLIENT.model_dump(), "email": 5},
        {**CLIENT.model_dump(), "unknown": "x"},
        {key: value for key, value in CLIENT.model_dump().items() if key != "id"},
    ],
    ids=["wrong-type", "unknown-field", "missing-field"],
)
async def test_a_client_source_that_is_not_a_client_is_dependency_unavailable(
    source: dict[str, Any],
) -> None:
    with pytest.raises(DependencyUnavailable) as raised:
        await find_clients(FakeOpenSearch(answer(client_hit(source))))

    assert raised.value.reason == "unexpected response"
    assert raised.value.__cause__ is None
    assert raised.value.__context__ is None


@pytest.mark.parametrize(
    "source",
    [
        {**SOURCE, "content": "x"},
        {**SOURCE, "created_at": "yesterday"},
        {key: value for key, value in SOURCE.items() if key != "title"},
    ],
    ids=["content", "bad-date", "missing-field"],
)
async def test_a_document_source_that_is_not_a_summary_is_dependency_unavailable(
    source: dict[str, Any],
) -> None:
    with pytest.raises(DependencyUnavailable) as raised:
        await find_documents(FakeOpenSearch(answer(document_hit(source))))

    assert raised.value.reason == "unexpected response"


async def test_the_client_search_logs_ids_scores_and_matched_clauses_at_debug(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="app.repositories")
    fake = FakeOpenSearch(answer(client_hit(CLIENT.model_dump(), 9.25)))

    await find_clients(fake)

    [record] = [r for r in caplog.records if r.name == "app.repositories.clients"]
    assert record.levelno == logging.DEBUG
    assert record.getMessage() == "Client search"
    assert record.__dict__["q"] == Q
    assert record.__dict__["count"] == 1
    assert record.__dict__["hits"] == [
        {"id": CLIENT.id, "score": 9.25, "matched_queries": ["token", "prefix"]}
    ]
    assert Q not in record.getMessage()


async def test_the_document_search_logs_ids_and_scores_at_debug(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="app.repositories")
    fake = FakeOpenSearch(answer(document_hit(SOURCE, 0.7)))

    await find_documents(fake)

    [record] = [r for r in caplog.records if r.name == "app.repositories.documents"]
    assert record.levelno == logging.DEBUG
    assert record.getMessage() == "Document search"
    assert record.__dict__["q"] == Q
    assert record.__dict__["count"] == 1
    assert record.__dict__["hits"] == [{"id": SUMMARY.id, "score": 0.7}]
