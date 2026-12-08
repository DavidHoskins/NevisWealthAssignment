from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import httpx
import pytest
from opensearchpy import AsyncOpenSearch

from app.config import Settings
from app.main import create_app
from app.repositories.clients import OpenSearchClients
from app.repositories.documents import OpenSearchDocuments
from app.schemas.clients import Client
from app.schemas.documents import Document
from tests.integration.helpers import RunSteps
from tests.integration.test_radial_search import (
    BILL_CONTENT,
    BILL_TITLE,
    GARDEN_PASSAGE,
    GARDEN_TITLE,
)

JOHN = Client(
    id=str(uuid4()),
    first_name="John",
    last_name="Doe",
    email="john.doe@neviswealth.com",
    description="Retirement planning",
    social_links=["https://www.linkedin.com/in/johndoe"],
)
MARY = Client(
    id=str(uuid4()),
    first_name="Mary",
    last_name="Smith",
    email="mary.smith@example.com",
    description="Sent a utility bill as proof of her new address",
)
BILL = Document(
    id=str(uuid4()),
    client_id=MARY.id,
    title=BILL_TITLE,
    content=BILL_CONTENT,
    created_at=datetime(2026, 12, 7, tzinfo=UTC),
    summary="A fixed summary sentence for the test.",
)
BILL_USES = "Record of payment, proof of address, billing information, utility usage."
GARDEN = Document(
    id=str(uuid4()),
    client_id=JOHN.id,
    title=GARDEN_TITLE,
    content=" ".join([GARDEN_PASSAGE] * 10),
    created_at=datetime(2026, 12, 7, tzinfo=UTC),
    summary="A fixed summary sentence for the test.",
)
GARDEN_USES = "Garden maintenance records, daily tasks, plant care instructions"


@pytest.fixture
async def http(
    without_the_indices: None, opensearch: AsyncOpenSearch, run_steps: RunSteps
) -> AsyncIterator[httpx.AsyncClient]:
    await run_steps()
    clients, documents = OpenSearchClients(opensearch), OpenSearchDocuments(opensearch)
    for saved in (JOHN, MARY):
        await clients.save(saved)
    for document, uses in ((BILL, BILL_USES), (GARDEN, GARDEN_USES)):
        await documents.save(document, uses)
    settings = Settings()
    app = create_app(settings)
    key = settings.api_keys[0].get_secret_value()
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
            headers={"X-API-Key": key},
        ) as client,
    ):
        yield client


async def search(http: httpx.AsyncClient, q: str) -> list[dict[str, Any]]:
    response = await http.get("/search", params={"q": q})
    assert response.status_code == 200, response.text
    items: list[dict[str, Any]] = response.json()
    return items


def ids(items: list[dict[str, Any]], kind: str) -> list[str]:
    return [item[kind]["id"] for item in items if item["type"] == kind]


async def test_utility_bill_returns_the_client_first_then_the_bill(
    http: httpx.AsyncClient,
) -> None:
    items = await search(http, "utility bill")

    assert [(item["type"], item[item["type"]]["id"]) for item in items] == [
        ("client", MARY.id),
        ("document", BILL.id),
    ]
    assert items[0]["client"] == MARY.model_dump()
    assert items[1]["document"] == {
        "id": BILL.id,
        "client_id": MARY.id,
        "title": BILL_TITLE,
        "summary": BILL.summary,
        "created_at": "2026-12-07T00:00:00Z",
    }


@pytest.mark.parametrize(
    "q",
    ["NevisWealth", "wealth", "nevisw", "neviswelth", "John Doe", "JOHN.Doe@NevisWealth.COM"],
)
async def test_each_kind_of_client_match_finds_john(http: httpx.AsyncClient, q: str) -> None:
    items = await search(http, q)

    assert JOHN.id in ids(items, "client")
    assert MARY.id not in ids(items, "client")


async def test_neviswealth_returns_no_documents(http: httpx.AsyncClient) -> None:
    items = await search(http, "NevisWealth")

    assert ids(items, "document") == []


async def test_address_proof_returns_the_bill_through_one_phrase_of_its_uses_line(
    http: httpx.AsyncClient,
) -> None:
    items = await search(http, "address proof")

    assert ids(items, "document") == [BILL.id]
    [bill] = [item["document"] for item in items if item["type"] == "document"]
    assert "uses" not in bill


async def test_document_items_have_no_content(http: httpx.AsyncClient) -> None:
    items = await search(http, "electricity bill")

    documents = [item["document"] for item in items if item["type"] == "document"]
    assert BILL.id in [document["id"] for document in documents]
    assert all("content" not in document for document in documents)
