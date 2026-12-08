import contextlib
from collections.abc import AsyncIterator

import httpx
import pytest
from opensearchpy import AsyncOpenSearch, NotFoundError

from app.bootstrap.context import StartupContext
from app.bootstrap.indices import MAPPINGS
from app.bootstrap.opensearch import build_opensearch
from app.bootstrap.runner import run_startup_check
from app.bootstrap.steps.cluster import AUTO_CREATE_SETTING
from app.config import Settings
from tests.fakes import ContextFactory
from tests.integration.helpers import OPENSEARCH_STEPS, RunSteps


@pytest.fixture
def opensearch_url() -> str:
    return Settings().opensearch_url


@pytest.fixture
def ollama_url() -> str:
    return Settings().ollama_url


@pytest.fixture
async def opensearch() -> AsyncIterator[AsyncOpenSearch]:
    async with build_opensearch(Settings()) as client:
        yield client


@pytest.fixture
async def without_the_pipelines(opensearch: AsyncOpenSearch) -> None:
    for delete, name in (
        (opensearch.ingest.delete_pipeline, "documents-ingest"),
        (opensearch.search_pipeline.delete, "documents-hybrid"),
    ):
        with contextlib.suppress(NotFoundError):
            await delete(id=name)


@pytest.fixture
async def without_the_indices(opensearch: AsyncOpenSearch) -> None:
    for mapping in MAPPINGS:
        with contextlib.suppress(NotFoundError):
            await opensearch.indices.delete(index=mapping.index)


async def clear_the_auto_create_setting(opensearch: AsyncOpenSearch) -> None:
    await opensearch.cluster.put_settings(
        body={
            "persistent": {AUTO_CREATE_SETTING: None},
            "transient": {AUTO_CREATE_SETTING: None},
        }
    )


@pytest.fixture
async def without_the_auto_create_setting(opensearch: AsyncOpenSearch) -> AsyncIterator[None]:
    await clear_the_auto_create_setting(opensearch)
    yield
    await clear_the_auto_create_setting(opensearch)


@pytest.fixture
async def ollama(ollama_url: str) -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(base_url=ollama_url) as client:
        yield client


@pytest.fixture
def startup_context(opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient) -> ContextFactory:
    def build(settings: Settings | None = None) -> StartupContext:
        return StartupContext(settings or Settings(), opensearch, ollama)

    return build


@pytest.fixture
def run_steps(startup_context: ContextFactory) -> RunSteps:
    async def run() -> StartupContext:
        context = startup_context()
        await run_startup_check(context, OPENSEARCH_STEPS)
        return context

    return run
