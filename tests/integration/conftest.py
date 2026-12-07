import contextlib
from collections.abc import AsyncIterator

import pytest
from opensearchpy import AsyncOpenSearch, NotFoundError

from app.config import Settings


@pytest.fixture
def opensearch_url() -> str:
    return Settings().opensearch_url


@pytest.fixture
def ollama_url() -> str:
    return Settings().ollama_url


@pytest.fixture
async def opensearch(opensearch_url: str) -> AsyncIterator[AsyncOpenSearch]:
    async with AsyncOpenSearch(hosts=[opensearch_url]) as client:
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
    for index in ("documents-v1", "client-emails-v1"):
        with contextlib.suppress(NotFoundError):
            await opensearch.indices.delete(index=index)


@pytest.fixture
async def without_the_auto_create_setting(opensearch: AsyncOpenSearch) -> None:
    await opensearch.cluster.put_settings(
        body={
            "persistent": {"action.auto_create_index": None},
            "transient": {"action.auto_create_index": None},
        }
    )
