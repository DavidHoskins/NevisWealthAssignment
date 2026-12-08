import asyncio
from datetime import UTC, datetime

import pytest

from app.config import Settings
from app.schemas.clients import Client
from app.schemas.documents import DocumentSummary
from app.schemas.search import ClientResult, DocumentResult
from app.services.errors import DependencyUnavailable
from app.services.search import search
from tests.fakes import FakeClients, FakeDocuments

Q = "utility bill"


def client(number: int) -> Client:
    return Client(
        id=f"00000000-0000-4000-8000-00000000000{number}",
        first_name="Jane",
        last_name=f"Doe{number}",
        email=f"jane{number}@neviswealth.com",
    )


def summary(number: int) -> DocumentSummary:
    return DocumentSummary(
        id=f"10000000-0000-4000-8000-00000000000{number}",
        client_id="00000000-0000-4000-8000-000000000001",
        title=f"Bill {number}",
        summary="A bill.",
        created_at=datetime(2026, 12, 8, tzinfo=UTC),
    )


class Meeting:
    def __init__(self) -> None:
        self.arrived = 0
        self.everyone = asyncio.Event()

    async def wait(self) -> None:
        self.arrived += 1
        if self.arrived == 2:
            self.everyone.set()
        await asyncio.wait_for(self.everyone.wait(), timeout=1)


class MeetingClients(FakeClients):
    def __init__(self, meeting: Meeting) -> None:
        super().__init__()
        self.meeting = meeting

    async def search(self, q: str, size: int) -> list[Client]:
        await self.meeting.wait()
        return await super().search(q, size)


class MeetingDocuments(FakeDocuments):
    def __init__(self, meeting: Meeting) -> None:
        super().__init__()
        self.meeting = meeting

    async def search(self, q: str, size: int, min_similarity: float) -> list[DocumentSummary]:
        await self.meeting.wait()
        return await super().search(q, size, min_similarity)


class HangingDocuments(FakeDocuments):
    def __init__(self) -> None:
        super().__init__()
        self.cancelled = False

    async def search(self, q: str, size: int, min_similarity: float) -> list[DocumentSummary]:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        return []


async def test_both_searches_run_with_the_settings_and_their_results_merge(
    settings: Settings,
) -> None:
    clients, documents = FakeClients(), FakeDocuments()
    clients.found = [client(1), client(2)]
    documents.found = [summary(1)]

    results = await search(Q, clients, documents, settings)

    assert results == [
        ClientResult(client=client(1)),
        DocumentResult(document=summary(1)),
        ClientResult(client=client(2)),
    ]
    assert clients.searches == [(Q, 10)]
    assert documents.searches == [(Q, 10, 0.35)]


async def test_the_limits_and_k_come_from_the_settings(environment: None) -> None:
    settings = Settings(
        search_max_clients=3,
        search_max_documents=4,
        search_max_results=2,
        search_rrf_k=1,
        search_document_min_similarity=0.5,
    )
    clients, documents = FakeClients(), FakeDocuments()
    clients.found = [client(1), client(2)]
    documents.found = [summary(1), summary(2)]

    results = await search(Q, clients, documents, settings)

    assert results == [ClientResult(client=client(1)), DocumentResult(document=summary(1))]
    assert clients.searches == [(Q, 3)]
    assert documents.searches == [(Q, 4, 0.5)]


async def test_nothing_found_is_an_empty_list(settings: Settings) -> None:
    assert await search(Q, FakeClients(), FakeDocuments(), settings) == []


async def test_both_searches_run_at_the_same_time(settings: Settings) -> None:
    meeting = Meeting()
    clients, documents = MeetingClients(meeting), MeetingDocuments(meeting)
    clients.found = [client(1)]

    results = await search(Q, clients, documents, settings)

    assert results == [ClientResult(client=client(1))]


async def test_a_failed_client_search_fails_the_request(settings: Settings) -> None:
    clients, documents = (
        FakeClients({"search": DependencyUnavailable("opensearch")}),
        FakeDocuments(),
    )
    documents.found = [summary(1)]

    with pytest.raises(DependencyUnavailable):
        await search(Q, clients, documents, settings)


async def test_a_failed_document_search_fails_the_request(settings: Settings) -> None:
    clients, documents = FakeClients(), FakeDocuments()
    clients.found = [client(1)]
    documents.error = DependencyUnavailable("opensearch")

    with pytest.raises(DependencyUnavailable):
        await search(Q, clients, documents, settings)


async def test_a_failure_cancels_the_other_search(settings: Settings) -> None:
    clients, documents = (
        FakeClients({"search": DependencyUnavailable("opensearch")}),
        HangingDocuments(),
    )

    async with asyncio.timeout(1):
        with pytest.raises(DependencyUnavailable):
            await search(Q, clients, documents, settings)
    await asyncio.sleep(0)

    assert documents.cancelled


async def test_the_domain_error_keeps_its_own_cause(settings: Settings) -> None:
    cause = OSError("refused")
    error = DependencyUnavailable("opensearch")
    error.__cause__ = cause
    clients = FakeClients({"search": error})

    with pytest.raises(DependencyUnavailable) as raised:
        await search(Q, clients, FakeDocuments(), settings)

    assert raised.value is error
    assert raised.value.__cause__ is cause
