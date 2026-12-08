import dataclasses
from collections.abc import AsyncIterator
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI
from opensearchpy import AsyncOpenSearch

from app.config import Settings
from app.main import create_app
from tests.integration.test_radial_search import BILL_CONTENT, BILL_TITLE

UNREACHABLE_OLLAMA = "http://127.0.0.1:9"
BODY = {
    "title": "Electricity bill, November",
    "content": (
        "Northern Power electricity bill for November. Usage was 312 kWh at 28p per kWh. "
        "The total due is 87.36 pounds, paid by direct debit on 1 December."
    ),
}


@pytest.fixture
async def app() -> AsyncIterator[FastAPI]:
    app = create_app(Settings())
    async with app.router.lifespan_context(app):
        yield app


@pytest.fixture
async def api(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    key = app.state.settings.api_keys[0].get_secret_value()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        headers={"X-API-Key": key},
        timeout=150,
    ) as client:
        yield client


async def new_client(api: httpx.AsyncClient) -> str:
    response = await api.post(
        "/clients",
        json={
            "first_name": "Jane",
            "last_name": "Doe",
            "email": f"jane.{uuid4().hex}@neviswealth.com",
        },
    )
    assert response.status_code == 201
    client_id: str = response.json()["id"]
    return client_id


async def documents_of(opensearch: AsyncOpenSearch, client_id: str) -> list[str]:
    found = await opensearch.search(
        index="documents", body={"query": {"term": {"client_id": client_id}}}
    )
    return [hit["_id"] for hit in found["hits"]["hits"]]


async def test_an_upload_is_summarised_and_found_at_once(
    api: httpx.AsyncClient, opensearch: AsyncOpenSearch
) -> None:
    client_id = await new_client(api)

    response = await api.post(f"/clients/{client_id}/documents", json=BODY)

    assert response.status_code == 201, response.text
    created = response.json()
    assert created["client_id"] == client_id
    assert created["summary"].strip()
    assert await documents_of(opensearch, client_id) == [created["id"]]


async def found_documents(api: httpx.AsyncClient, q: str) -> list[str]:
    response = await api.get("/search", params={"q": q})
    assert response.status_code == 200, response.text
    return [item["document"]["id"] for item in response.json() if item["type"] == "document"]


async def test_an_uploaded_bill_gets_its_uses_phrases_embedded_as_its_last_chunks(
    api: httpx.AsyncClient, opensearch: AsyncOpenSearch
) -> None:
    client_id = await new_client(api)

    response = await api.post(
        f"/clients/{client_id}/documents", json={"title": BILL_TITLE, "content": BILL_CONTENT}
    )

    assert response.status_code == 201, response.text
    created = response.json()
    assert "uses" not in created
    source = (await opensearch.get(index="documents", id=created["id"]))["_source"]
    uses = source["uses"]
    assert 1 <= len(uses) <= 5
    assert all(phrase and phrase.strip() == phrase for phrase in uses)
    assert not any("," in phrase or "\n" in phrase for phrase in uses)
    assert source["embedding_chunks"][-len(uses) :] == uses
    assert len(source["embedding_chunks_vector"]) == len(source["embedding_chunks"])
    assert created["id"] in await found_documents(api, uses[0]), uses
    assert await found_documents(api, "NevisWealth") == []


async def test_an_unreachable_ollama_returns_503_and_stores_nothing(
    app: FastAPI, api: httpx.AsyncClient, opensearch: AsyncOpenSearch
) -> None:
    client_id = await new_client(api)
    async with httpx.AsyncClient(base_url=UNREACHABLE_OLLAMA) as unreachable:
        app.state.startup = dataclasses.replace(app.state.startup, ollama=unreachable)

        response = await api.post(f"/clients/{client_id}/documents", json=BODY)

    assert response.status_code == 503
    assert response.json()["detail"] == "A dependency is unavailable"
    assert await documents_of(opensearch, client_id) == []
