import io
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi import FastAPI

from app.api.dependencies import get_clients, get_documents, get_summarizer
from app.api.errors import PROBLEM_JSON
from app.config import Settings
from app.main import create_app
from app.schemas.clients import Client
from app.services.errors import (
    DependencyFailed,
    DependencyTimeout,
    DependencyUnavailable,
    WriteOutcomeUnknown,
)
from tests.component.conftest import Lines
from tests.conftest import TEST_API_KEY
from tests.fakes import FakeClients, FakeDocuments, FakeSummarizer

pytestmark = pytest.mark.usefixtures("isolated_logging")

KEY = {"X-API-Key": TEST_API_KEY}
TITLE = "Quarterly energy statement"
CONTENT = "The electricity supply rate rose this month, so the direct debit changed."
SUMMARY = "An energy statement about a higher electricity rate."
BODY: dict[str, Any] = {"title": TITLE, "content": CONTENT}
PATH = "/clients/{client_id}/documents"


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
    return FakeSummarizer(SUMMARY)


@pytest.fixture
def documents() -> FakeDocuments:
    return FakeDocuments()


@pytest.fixture(autouse=True)
def fakes(
    app: FastAPI, clients: FakeClients, summarizer: FakeSummarizer, documents: FakeDocuments
) -> None:
    app.dependency_overrides[get_clients] = lambda: clients
    app.dependency_overrides[get_summarizer] = lambda: summarizer
    app.dependency_overrides[get_documents] = lambda: documents


def path(client_id: str) -> str:
    return PATH.format(client_id=client_id)


def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
    assert response.status_code == status
    assert response.headers["content-type"] == PROBLEM_JSON
    body = response.json()
    assert body["status"] == status
    assert body["detail"] == detail
    for text in (TITLE, CONTENT, SUMMARY, "energy", "electricity"):
        assert text not in response.text


async def test_a_new_document_returns_201_with_every_key(
    client: httpx.AsyncClient,
    client_id: str,
    summarizer: FakeSummarizer,
    documents: FakeDocuments,
) -> None:
    response = await client.post(
        path(client_id), json={"title": f"  {TITLE} ", "content": CONTENT}, headers=KEY
    )

    assert response.status_code == 201
    assert response.headers["content-type"] == "application/json"
    assert "location" not in response.headers
    created = response.json()
    assert set(created) == {"id", "client_id", "title", "content", "created_at", "summary"}
    assert UUID(created["id"]).version == 4
    assert created["client_id"] == client_id
    assert (created["title"], created["content"], created["summary"]) == (TITLE, CONTENT, SUMMARY)
    assert created["created_at"].endswith("Z")
    assert summarizer.calls == [(TITLE, CONTENT)]
    assert list(documents.saved) == [created["id"]]


async def test_the_logs_hold_the_ids_and_no_text(
    client: httpx.AsyncClient, client_id: str, logs: Lines, output: io.StringIO
) -> None:
    response = await client.post(path(client_id), json=BODY, headers=KEY)

    [line] = [line for line in logs() if line["event"] == "Document created"]
    assert line["context"] == {"client_id": client_id, "document_id": response.json()["id"]}
    assert line["request_id"] == response.headers["x-request-id"]
    for text in (TITLE, CONTENT, SUMMARY):
        assert text not in output.getvalue()


@pytest.mark.parametrize("client_id_sent", ["not-a-uuid", str(uuid4()).upper(), str(uuid4())])
async def test_a_non_uuid_or_unknown_client_returns_404(
    client: httpx.AsyncClient,
    summarizer: FakeSummarizer,
    documents: FakeDocuments,
    client_id_sent: str,
) -> None:
    response = await client.post(path(client_id_sent), json=BODY, headers=KEY)

    assert_problem(response, 404, "Client not found")
    assert summarizer.calls == []
    assert documents.calls == []


async def test_an_invalid_body_returns_422_without_its_values(
    client: httpx.AsyncClient, client_id: str, documents: FakeDocuments
) -> None:
    response = await client.post(
        path(client_id), json={"title": "   ", "content": CONTENT, "summary": SUMMARY}, headers=KEY
    )

    assert_problem(response, 422, "The request is not valid")
    locs = [error["loc"] for error in response.json()["errors"]]
    assert ["body", "title"] in locs
    assert ["body", "summary"] in locs
    assert documents.calls == []


async def test_the_content_cap_comes_from_the_app_s_settings(
    settings: Settings, client_id: str, clients: FakeClients
) -> None:
    app = create_app(settings.model_copy(update={"document_content_max_chars": 10}))
    app.dependency_overrides[get_clients] = lambda: clients
    app.dependency_overrides[get_summarizer] = lambda: FakeSummarizer(SUMMARY)
    app.dependency_overrides[get_documents] = FakeDocuments
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as small:
        fits = await small.post(path(client_id), json={**BODY, "content": "x" * 10}, headers=KEY)
        over = await small.post(path(client_id), json={**BODY, "content": "x" * 11}, headers=KEY)
        document = (await small.get("/openapi.json")).json()

    assert fits.status_code == 201
    assert_problem(over, 422, "The request is not valid")
    content = document["components"]["schemas"]["DocumentCreate"]["properties"]["content"]
    assert content["maxLength"] == 10


@pytest.mark.parametrize("enabled", [True, False])
async def test_uses_expansion_follows_the_app_s_settings(
    settings: Settings, client_id: str, clients: FakeClients, enabled: bool
) -> None:
    summarizer, documents = FakeSummarizer(SUMMARY), FakeDocuments()
    app = create_app(settings.model_copy(update={"document_uses_expansion": enabled}))
    app.dependency_overrides[get_clients] = lambda: clients
    app.dependency_overrides[get_summarizer] = lambda: summarizer
    app.dependency_overrides[get_documents] = lambda: documents
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
        response = await api.post(path(client_id), json=BODY, headers=KEY)

    assert response.status_code == 201
    assert summarizer.uses_calls == ([(TITLE, CONTENT)] if enabled else [])
    assert documents.uses == {response.json()["id"]: summarizer.uses if enabled else None}


@pytest.mark.parametrize(
    ("error", "status", "detail"),
    [
        (DependencyFailed("ollama", "The summary is empty"), 502, "A dependency failed"),
        (DependencyUnavailable("ollama"), 503, "A dependency is unavailable"),
        (DependencyTimeout("ollama"), 504, "A dependency timed out"),
    ],
    ids=["502", "503", "504"],
)
async def test_a_summary_failure_returns_its_status_and_stores_nothing(
    client: httpx.AsyncClient,
    client_id: str,
    summarizer: FakeSummarizer,
    documents: FakeDocuments,
    output: io.StringIO,
    logs: Lines,
    error: Exception,
    status: int,
    detail: str,
) -> None:
    summarizer.error = error

    response = await client.post(path(client_id), json=BODY, headers=KEY)

    assert_problem(response, status, detail)
    assert documents.calls == []
    assert [line["status"] for line in logs() if line["event"] == "Dependency error"] == [status]
    for text in (TITLE, CONTENT, SUMMARY):
        assert text not in output.getvalue()


@pytest.mark.parametrize(
    ("error", "event"),
    [
        (DependencyUnavailable("opensearch"), "Document not saved"),
        (WriteOutcomeUnknown("opensearch"), "Document save outcome unknown; it may be stored"),
    ],
    ids=["failed", "outcome-unknown"],
)
async def test_a_failed_save_returns_503_and_logs_the_document_id(
    client: httpx.AsyncClient,
    client_id: str,
    documents: FakeDocuments,
    logs: Lines,
    output: io.StringIO,
    error: Exception,
    event: str,
) -> None:
    documents.error = error

    response = await client.post(path(client_id), json=BODY, headers=KEY)

    assert_problem(response, 503, "A dependency is unavailable")
    [attempted] = documents.calls
    assert attempted.id not in response.text
    [line] = [
        line
        for line in logs()
        if line["level"] == "ERROR" and line["logger"] == "app.services.documents"
    ]
    assert line["event"] == event
    assert line["context"] == {"client_id": client_id, "document_id": attempted.id}
    for text in (TITLE, CONTENT, SUMMARY):
        assert text not in output.getvalue()


async def test_a_missing_key_returns_401_and_stores_nothing(
    client: httpx.AsyncClient, client_id: str, summarizer: FakeSummarizer
) -> None:
    response = await client.post(path(client_id), json=BODY)

    assert_problem(response, 401, "Missing or invalid API key")
    assert summarizer.calls == []


async def test_the_openapi_document_shows_the_upload(client: httpx.AsyncClient) -> None:
    document = (await client.get("/openapi.json")).json()

    operation = document["paths"][PATH]["post"]
    assert operation["security"] == [{"ApiKey": []}]
    assert operation["tags"] == ["documents"]
    responses = operation["responses"]
    assert set(responses) == {
        "201",
        "400",
        "401",
        "404",
        "413",
        "415",
        "422",
        "502",
        "503",
        "504",
    }
    assert responses["201"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/Document"
    }
    for code in ("404", "502", "503", "504"):
        assert responses[code]["content"] == {
            PROBLEM_JSON: {"schema": {"$ref": "#/components/schemas/Problem"}}
        }
    assert operation["requestBody"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/DocumentCreate"
    }
    schemas = document["components"]["schemas"]
    assert schemas["DocumentCreate"]["properties"]["content"]["maxLength"] == 20000
    assert set(schemas["Document"]["required"]) == {
        "id",
        "client_id",
        "title",
        "content",
        "created_at",
        "summary",
    }
