from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.api.dependencies import get_clients, get_documents
from app.api.errors import PROBLEM_JSON
from app.schemas.clients import Client
from app.schemas.documents import DocumentSummary
from app.services.errors import DependencyUnavailable
from tests.component.conftest import Lines
from tests.conftest import TEST_API_KEY
from tests.fakes import FakeClients, FakeDocuments

pytestmark = pytest.mark.usefixtures("isolated_logging")

KEY = {"X-API-Key": TEST_API_KEY}
Q = "marker-7f3a"
CLIENT = Client(
    id="00000000-0000-4000-8000-000000000001",
    first_name="John",
    last_name="Doe",
    email="john.doe@neviswealth.com",
)
SUMMARY = DocumentSummary(
    id="10000000-0000-4000-8000-000000000001",
    client_id=CLIENT.id,
    title="Electricity bill",
    summary="A bill.",
    created_at=datetime(2026, 12, 8, 9, 30, tzinfo=UTC),
)
CLIENT_ITEM = {
    "type": "client",
    "client": {
        "id": CLIENT.id,
        "first_name": "John",
        "last_name": "Doe",
        "email": "john.doe@neviswealth.com",
        "description": None,
        "social_links": [],
    },
}
DOCUMENT_ITEM = {
    "type": "document",
    "document": {
        "id": SUMMARY.id,
        "client_id": CLIENT.id,
        "title": "Electricity bill",
        "summary": "A bill.",
        "created_at": "2026-12-08T09:30:00Z",
    },
}


@pytest.fixture
def clients() -> FakeClients:
    return FakeClients()


@pytest.fixture
def documents() -> FakeDocuments:
    return FakeDocuments()


@pytest.fixture(autouse=True)
def fakes(app: FastAPI, clients: FakeClients, documents: FakeDocuments) -> None:
    app.dependency_overrides[get_clients] = lambda: clients
    app.dependency_overrides[get_documents] = lambda: documents


def assert_problem(response: httpx.Response, status: int) -> dict[str, Any]:
    assert response.status_code == status
    assert response.headers["content-type"] == PROBLEM_JSON
    assert Q not in response.text
    body: dict[str, Any] = response.json()
    return body


async def test_search_returns_both_kinds_merged(
    client: httpx.AsyncClient, clients: FakeClients, documents: FakeDocuments
) -> None:
    clients.found = [CLIENT]
    documents.found = [SUMMARY]

    response = await client.get("/search", params={"q": "  John Doe "}, headers=KEY)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == [CLIENT_ITEM, DOCUMENT_ITEM]
    assert clients.searches == [("John Doe", 10)]
    assert documents.searches == [("John Doe", 10, 0.56)]


async def test_a_document_item_has_no_content(
    client: httpx.AsyncClient, documents: FakeDocuments
) -> None:
    documents.found = [SUMMARY]

    response = await client.get("/search", params={"q": Q}, headers=KEY)

    [item] = response.json()
    assert "content" not in item["document"]


async def test_no_match_is_an_empty_list(client: httpx.AsyncClient) -> None:
    response = await client.get("/search", params={"q": Q}, headers=KEY)

    assert response.status_code == 200
    assert response.json() == []


async def test_search_needs_the_api_key(client: httpx.AsyncClient, clients: FakeClients) -> None:
    response = await client.get("/search", params={"q": Q})

    assert_problem(response, 401)
    assert response.headers["WWW-Authenticate"] == "ApiKey"
    assert clients.searches == []


@pytest.mark.parametrize(
    ("params", "msg"),
    [
        ({}, "Field required"),
        ({"q": "   "}, "String should have at least 1 character"),
        ({"q": "a" * 257}, "String should have at most 256 characters"),
        ({"q": " ".join([Q] * 11)}, "Value error, must have at most 10 words"),
        ({"q": f"{Q}\x00"}, "Value error, must not contain control characters"),
    ],
    ids=["missing", "blank", "too-long", "too-many-words", "control"],
)
async def test_an_invalid_q_is_422_without_the_value(
    client: httpx.AsyncClient, clients: FakeClients, params: dict[str, str], msg: str
) -> None:
    response = await client.get("/search", params=params, headers=KEY)

    body = assert_problem(response, 422)
    assert body["errors"] == [{"loc": ["query", "q"], "msg": msg}]
    assert "a" * 257 not in response.text
    assert clients.searches == []


@pytest.mark.parametrize("failing", ["clients", "documents"])
async def test_a_failed_search_is_503_and_logged(
    client: httpx.AsyncClient,
    clients: FakeClients,
    documents: FakeDocuments,
    logs: Lines,
    failing: str,
) -> None:
    clients.found = [CLIENT]
    documents.found = [SUMMARY]
    if failing == "clients":
        clients.errors["search"] = DependencyUnavailable("opensearch")
    else:
        documents.error = DependencyUnavailable("opensearch")

    response = await client.get("/search", params={"q": Q}, headers=KEY)

    body = assert_problem(response, 503)
    assert body["detail"] == "A dependency is unavailable"
    assert "john" not in response.text.lower()
    [error] = [line for line in logs() if line["level"] == "ERROR"]
    assert error["event"] == "Dependency error"
    assert Q not in str(logs())


async def test_openapi_documents_the_search_operation(client: httpx.AsyncClient) -> None:
    document = (await client.get("/openapi.json")).json()

    operation = document["paths"]["/search"]["get"]
    assert operation["security"] == [{"ApiKey": []}]
    assert set(operation["responses"]) == {"200", "401", "422", "503"}
    assert operation["responses"]["503"]["content"][PROBLEM_JSON]["schema"] == {
        "$ref": "#/components/schemas/Problem"
    }
    [parameter] = operation["parameters"]
    assert (parameter["name"], parameter["in"], parameter["required"]) == ("q", "query", True)
    items = operation["responses"]["200"]["content"]["application/json"]["schema"]["items"]
    assert items["discriminator"] == {
        "propertyName": "type",
        "mapping": {
            "client": "#/components/schemas/ClientResult",
            "document": "#/components/schemas/DocumentResult",
        },
    }
    assert items["oneOf"] == [
        {"$ref": "#/components/schemas/ClientResult"},
        {"$ref": "#/components/schemas/DocumentResult"},
    ]


async def test_openapi_shows_every_result_key_as_required(client: httpx.AsyncClient) -> None:
    schemas = (await client.get("/openapi.json")).json()["components"]["schemas"]

    assert set(schemas["ClientResult"]["required"]) == {"type", "client"}
    assert set(schemas["DocumentResult"]["required"]) == {"type", "document"}
    assert set(schemas["DocumentSummary"]["required"]) == {
        "id",
        "client_id",
        "title",
        "summary",
        "created_at",
    }
    assert "content" not in schemas["DocumentSummary"]["properties"]
