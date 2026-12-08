import hmac
from collections.abc import Callable

import httpx
import pytest
from fastapi import HTTPException
from opensearchpy import AsyncOpenSearch

from app.api.dependencies import (
    get_clients,
    get_documents,
    get_email_reservations,
    require_api_key,
)
from app.bootstrap.context import StartupContext
from app.config import Settings
from app.repositories.clients import OpenSearchClients
from app.repositories.documents import OpenSearchDocuments
from app.repositories.emails import OpenSearchEmailReservations
from tests.conftest import TEST_API_KEYS as KEYS


@pytest.fixture
def settings(environment: None, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("API_KEYS", ",".join(KEYS))
    return Settings()


@pytest.mark.parametrize("key", KEYS)
async def test_a_configured_key_passes(settings: Settings, key: str) -> None:
    await require_api_key(key, settings)


@pytest.mark.parametrize(
    "key",
    [None, "", "wrong", f"{KEYS[0]}x", KEYS[0].upper()],
    ids=["missing", "empty", "wrong", "longer", "upper-cased"],
)
async def test_a_missing_or_wrong_key_raises_401(settings: Settings, key: str | None) -> None:
    with pytest.raises(HTTPException) as caught:
        await require_api_key(key, settings)

    assert caught.value.status_code == 401
    assert caught.value.detail == "Missing or invalid API key"
    assert caught.value.headers == {"WWW-Authenticate": "ApiKey"}


async def test_every_key_is_compared_with_compare_digest(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[object, object]] = []
    compare = hmac.compare_digest

    def recorder(a: bytes, b: bytes) -> bool:
        calls.append((a, b))
        return compare(a, b)

    monkeypatch.setattr("app.api.dependencies.hmac.compare_digest", recorder)

    await require_api_key(KEYS[0], settings)

    assert len(calls) == 2
    assert all(isinstance(a, bytes) and isinstance(b, bytes) for a, b in calls)


async def test_a_non_ascii_header_is_refused_without_error(settings: Settings) -> None:
    with pytest.raises(HTTPException) as caught:
        await require_api_key("kéy", settings)

    assert caught.value.status_code == 401


@pytest.mark.parametrize(
    ("dependency", "repository"),
    [(get_email_reservations, OpenSearchEmailReservations), (get_clients, OpenSearchClients)],
    ids=["email-reservations", "clients"],
)
async def test_the_repositories_use_the_startup_client(
    settings: Settings,
    dependency: Callable[[StartupContext], object],
    repository: type[OpenSearchEmailReservations | OpenSearchClients],
) -> None:
    async with (
        AsyncOpenSearch(hosts=["http://opensearch.invalid:9200"]) as opensearch,
        httpx.AsyncClient() as ollama,
    ):
        found = dependency(StartupContext(settings, opensearch, ollama))

    assert isinstance(found, repository)
    assert found.client is opensearch


async def test_the_documents_repository_uses_the_startup_client(settings: Settings) -> None:
    async with (
        AsyncOpenSearch(hosts=["http://opensearch.invalid:9200"]) as opensearch,
        httpx.AsyncClient() as ollama,
    ):
        found = get_documents(StartupContext(settings, opensearch, ollama))

    assert isinstance(found, OpenSearchDocuments)
    assert found.opensearch is opensearch
