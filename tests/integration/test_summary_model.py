import logging
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest

from app.bootstrap.runner import StartupCheckError
from app.bootstrap.steps.summary_model import ensure_summary_model
from app.config import Settings
from tests.integration.helpers import MakeContext
from tests.logs import BOOTSTRAP, messages

TINY_MODEL = "all-minilm:22m"
PULL_CACHE = "nevis-test-pull-cache"


async def listed(ollama: httpx.AsyncClient) -> dict[str, dict[str, Any]]:
    response = await ollama.get("/api/tags")
    response.raise_for_status()
    return {model["name"]: model for model in response.json()["models"]}


@pytest.fixture
async def without_the_tiny_model(ollama: httpx.AsyncClient) -> AsyncIterator[None]:
    deleted = await ollama.request("DELETE", "/api/delete", json={"model": TINY_MODEL})
    assert deleted.status_code in {200, 404}
    yield
    if TINY_MODEL in await listed(ollama):
        copied = await ollama.post(
            "/api/copy", json={"source": TINY_MODEL, "destination": PULL_CACHE}
        )
        copied.raise_for_status()


async def test_the_configured_model_is_listed_and_a_second_run_pulls_nothing(
    startup_context: MakeContext, ollama: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    context = startup_context()
    model = context.settings.summary_model
    await ensure_summary_model(context)
    before = (await listed(ollama))[model]["modified_at"]
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)

    await ensure_summary_model(context)

    logged = messages(caplog)
    assert f"Found summary model {model} in Ollama" in logged
    assert not any(message.startswith("Pulling") for message in logged)
    assert (await listed(ollama))[model]["modified_at"] == before


@pytest.mark.usefixtures("without_the_tiny_model")
async def test_a_missing_model_is_pulled_and_then_listed(
    startup_context: MakeContext, ollama: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)
    assert TINY_MODEL not in await listed(ollama)

    await ensure_summary_model(startup_context(Settings(summary_model=TINY_MODEL)))

    assert TINY_MODEL in await listed(ollama)
    logged = messages(caplog)
    assert any(message.startswith(f"Pulling summary model {TINY_MODEL}") for message in logged)
    assert any(message.startswith(f"Pulling {TINY_MODEL}: pulling") for message in logged)
    assert f"Pulled summary model {TINY_MODEL}" in logged


async def test_a_model_the_registry_does_not_have_stops_startup(
    startup_context: MakeContext, ollama: httpx.AsyncClient
) -> None:
    missing = "nevis-test-missing:latest"
    context = startup_context(Settings(summary_model=missing))

    with pytest.raises(StartupCheckError, match="file does not exist"):
        await ensure_summary_model(context)

    assert missing not in await listed(ollama)
