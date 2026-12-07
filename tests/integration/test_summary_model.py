import logging
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from opensearchpy import AsyncOpenSearch

from app.bootstrap.checks import StartupCheckError, StartupContext, ensure_summary_model
from app.config import Settings

LOGGER = "app.bootstrap.checks"
TINY_MODEL = "all-minilm:22m"
PULL_CACHE = "nevis-test-pull-cache"


async def listed(ollama: httpx.AsyncClient) -> dict[str, dict[str, Any]]:
    response = await ollama.get("/api/tags")
    response.raise_for_status()
    return {model["name"]: model for model in response.json()["models"]}


def messages(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.name == LOGGER]


@pytest.fixture
async def without_the_tiny_model(ollama: httpx.AsyncClient) -> AsyncIterator[None]:
    deleted = await ollama.request("DELETE", "/api/delete", json={"model": TINY_MODEL})
    assert deleted.status_code in {200, 404}
    yield
    copied = await ollama.post("/api/copy", json={"source": TINY_MODEL, "destination": PULL_CACHE})
    copied.raise_for_status()


async def test_the_configured_model_is_listed_and_a_second_run_pulls_nothing(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    settings = Settings()
    context = StartupContext(settings, opensearch, ollama=ollama)
    await ensure_summary_model(context)
    before = (await listed(ollama))[settings.summary_model]["modified_at"]
    caplog.set_level(logging.INFO, logger=LOGGER)

    await ensure_summary_model(context)

    logged = messages(caplog)
    assert f"Found summary model {settings.summary_model} in Ollama" in logged
    assert not any(message.startswith("Pulling") for message in logged)
    assert (await listed(ollama))[settings.summary_model]["modified_at"] == before


@pytest.mark.usefixtures("without_the_tiny_model")
async def test_a_missing_model_is_pulled_and_then_listed(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)
    assert TINY_MODEL not in await listed(ollama)

    await ensure_summary_model(
        StartupContext(Settings(summary_model=TINY_MODEL), opensearch, ollama=ollama)
    )

    assert TINY_MODEL in await listed(ollama)
    logged = messages(caplog)
    assert any(message.startswith(f"Pulling summary model {TINY_MODEL}") for message in logged)
    assert any(message.startswith(f"Pulling {TINY_MODEL}: pulling") for message in logged)
    assert f"Pulled summary model {TINY_MODEL}" in logged


async def test_a_model_the_registry_does_not_have_stops_startup(
    opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient
) -> None:
    missing = "nevis-test-missing:latest"
    context = StartupContext(Settings(summary_model=missing), opensearch, ollama=ollama)

    with pytest.raises(StartupCheckError, match="file does not exist"):
        await ensure_summary_model(context)

    assert missing not in await listed(ollama)
