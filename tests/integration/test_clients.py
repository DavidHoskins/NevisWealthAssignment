import asyncio
from collections import Counter
from collections.abc import AsyncIterator
from uuid import uuid4

import httpx
import pytest
from opensearchpy import AsyncOpenSearch

from app.config import Settings
from app.main import create_app
from app.repositories.clients import CLIENTS


@pytest.fixture
async def api() -> AsyncIterator[httpx.AsyncClient]:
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


def body(email: str) -> dict[str, object]:
    return {"first_name": "Jane", "last_name": "Doe", "email": email}


def unique_email() -> str:
    return f"jane.{uuid4().hex}@neviswealth.com"


async def stored_with(opensearch: AsyncOpenSearch, email: str) -> list[dict[str, object]]:
    found = await opensearch.search(
        index=CLIENTS, body={"query": {"term": {"email": email}}}, params={"size": 20}
    )
    return [hit["_source"] for hit in found["hits"]["hits"]]


async def test_a_created_client_is_found_at_once_and_its_email_is_taken(
    api: httpx.AsyncClient, opensearch: AsyncOpenSearch
) -> None:
    email = unique_email()

    created = await api.post("/clients", json=body(email))
    again = await api.post("/clients", json=body(email.upper()))

    assert created.status_code == 201
    client = created.json()
    found = await opensearch.search(index=CLIENTS, body={"query": {"term": {"id": client["id"]}}})
    assert [hit["_source"] for hit in found["hits"]["hits"]] == [client]
    assert again.status_code == 409
    assert again.json()["detail"] == "A client with this email already exists"
    assert await stored_with(opensearch, email) == [client]


async def test_ten_parallel_requests_with_one_email_create_one_client(
    api: httpx.AsyncClient, opensearch: AsyncOpenSearch
) -> None:
    email = unique_email()

    responses = await asyncio.gather(*(api.post("/clients", json=body(email)) for _ in range(10)))

    assert Counter(response.status_code for response in responses) == {201: 1, 409: 9}
    [created] = [response.json() for response in responses if response.status_code == 201]
    assert await stored_with(opensearch, email) == [created]
