import contextlib
import logging
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest
from opensearchpy import AsyncOpenSearch, NotFoundError

from app.bootstrap.context import StartupContext
from app.bootstrap.embedding import EmbeddingModel
from app.bootstrap.runner import run_startup_check
from app.bootstrap.steps.cluster import (
    PRIVATE_IP_SETTING,
    TRUSTED_ENDPOINTS_SETTING,
    trusted_endpoint_pattern,
)
from app.config import Settings
from app.repositories.documents import OpenSearchDocuments
from app.schemas.documents import Document
from tests.fakes import ContextFactory
from tests.integration.helpers import OPENSEARCH_STEPS, alias_targets
from tests.logs import BOOTSTRAP, messages

MINILM_INDEX = "documents-v2"
BGE_M3_INDEX = "documents-bge-m3-v2"
BGE_M3_PIPELINES = ("documents-ingest-bge-m3", "documents-hybrid-bge-m3")
REMOTE_NAME = "ollama/bge-m3"
CHANGES = ("Created", "Set cluster setting", "Added", "Moved", "Registering", "Deploying", "Pull")


async def remote_models(opensearch: AsyncOpenSearch) -> dict[str, Any]:
    response = await opensearch.plugins.ml.search_models(
        body={"size": 10, "query": {"term": {"name.keyword": REMOTE_NAME}}}
    )
    return {hit["_id"]: hit["_source"] for hit in response["hits"]["hits"]}


async def clear(opensearch: AsyncOpenSearch) -> None:
    for index in (MINILM_INDEX, BGE_M3_INDEX):
        with contextlib.suppress(NotFoundError):
            await opensearch.indices.delete(index=index)
    with contextlib.suppress(NotFoundError):
        await opensearch.ingest.delete_pipeline(id=BGE_M3_PIPELINES[0])
    with contextlib.suppress(NotFoundError):
        await opensearch.search_pipeline.delete(id=BGE_M3_PIPELINES[1])
    await opensearch.cluster.put_settings(
        body={"persistent": {TRUSTED_ENDPOINTS_SETTING: None, PRIVATE_IP_SETTING: None}}
    )


@pytest.fixture
async def clean_documents(opensearch: AsyncOpenSearch) -> AsyncIterator[None]:
    await clear(opensearch)
    yield
    await clear(opensearch)


@pytest.fixture
async def without_the_remote_model(opensearch: AsyncOpenSearch) -> None:
    for model_id in await remote_models(opensearch):
        with contextlib.suppress(NotFoundError):
            await opensearch.plugins.ml.undeploy_model(model_id=model_id)
        await opensearch.plugins.ml.delete_model(model_id=model_id)


@pytest.fixture
def start(startup_context: ContextFactory, caplog: pytest.LogCaptureFixture) -> Any:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)

    async def run(model: EmbeddingModel) -> tuple[StartupContext, list[str]]:
        caplog.clear()
        context = startup_context(Settings(embedding_model=model))
        await run_startup_check(context, OPENSEARCH_STEPS)
        return context, messages(caplog)

    return run


def document(title: str, content: str) -> Document:
    return Document(
        id=str(uuid4()),
        client_id=str(uuid4()),
        title=title,
        content=content,
        created_at=datetime.now(UTC),
        summary=title,
    )


BILL = (
    "Electricity bill, March 2026",
    "Northgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply "
    "at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing "
    "charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026.",
)
GARDEN = (
    "Garden maintenance notes",
    "Trim the beech hedge in late summer and clear the clippings from the borders.",
)


@pytest.mark.usefixtures("clean_documents", "without_the_remote_model")
async def test_a_clean_start_with_bge_m3_creates_everything_and_a_second_start_reuses_it(
    opensearch: AsyncOpenSearch, start: Any
) -> None:
    first, logged = await start("bge-m3")
    second, again = await start("bge-m3")

    settings = await opensearch.cluster.get_settings(params={"flat_settings": "true"})
    persistent = settings["persistent"]
    assert trusted_endpoint_pattern(Settings()) in persistent[TRUSTED_ENDPOINTS_SETTING]
    assert persistent[PRIVATE_IP_SETTING] == "true"
    [(model_id, model)] = (await remote_models(opensearch)).items()
    assert model_id == first.embedding_model_id == second.embedding_model_id
    assert model["model_state"] == "DEPLOYED"
    assert model["algorithm"] == "REMOTE"
    assert f"Embedding model {model_id} answered with a 1024-dimension vector" in logged
    assert await alias_targets(opensearch, "documents") == [BGE_M3_INDEX]
    mapping = await opensearch.indices.get_mapping(index=BGE_M3_INDEX)
    vector = mapping[BGE_M3_INDEX]["mappings"]["properties"]["embedding_chunks_vector"]
    assert vector["properties"]["knn"]["dimension"] == 1024
    ingest = await opensearch.ingest.get_pipeline(id=BGE_M3_PIPELINES[0])
    assert ingest[BGE_M3_PIPELINES[0]]["processors"][3]["text_embedding"]["model_id"] == model_id
    assert any(line.startswith("Created index documents-bge-m3-v2") for line in logged)
    assert "Startup check passed" in again
    assert [line for line in again if line.startswith(CHANGES)] == []
    assert f"Embedding model {model_id} answered with a 1024-dimension vector" in again


@pytest.mark.usefixtures("clean_documents")
async def test_with_bge_m3_a_saved_document_has_1024_dimension_vectors_and_is_found(
    opensearch: AsyncOpenSearch, start: Any
) -> None:
    await start("bge-m3")
    documents = OpenSearchDocuments(opensearch)
    bill, garden = document(*BILL), document(*GARDEN)

    await documents.save(bill, None)
    await documents.save(garden, None)

    stored = await opensearch.get(index="documents", id=bill.id)
    assert stored["_index"] == BGE_M3_INDEX
    vectors = stored["_source"]["embedding_chunks_vector"]
    assert vectors
    assert all(len(vector["knn"]) == 1024 for vector in vectors)
    found = await documents.search(
        "electricity bill", 10, Settings(embedding_model="bge-m3").document_min_similarity
    )
    assert found
    assert found[0].id == bill.id


@pytest.mark.usefixtures("clean_documents")
async def test_switching_models_moves_the_alias_and_keeps_each_indexs_documents(
    opensearch: AsyncOpenSearch, start: Any
) -> None:
    documents = OpenSearchDocuments(opensearch)
    await start("minilm")
    under_minilm = document(*BILL)
    await documents.save(under_minilm, None)

    _, to_bge_m3 = await start("bge-m3")
    under_bge_m3 = document(*BILL)
    await documents.save(under_bge_m3, None)
    in_bge_m3 = await documents.search("electricity bill", 10, 0.0)

    _, back = await start("minilm")
    in_minilm = await documents.search("electricity bill", 10, 0.0)

    assert f"Moved alias documents from {MINILM_INDEX} to {BGE_M3_INDEX}" in to_bge_m3
    assert f"Moved alias documents from {BGE_M3_INDEX} to {MINILM_INDEX}" in back
    assert not any(line.startswith("Created") for line in back)
    assert [summary.id for summary in in_bge_m3] == [under_bge_m3.id]
    assert [summary.id for summary in in_minilm] == [under_minilm.id]
    assert await alias_targets(opensearch, "documents") == [MINILM_INDEX]
    for index, saved in ((MINILM_INDEX, under_minilm), (BGE_M3_INDEX, under_bge_m3)):
        count = await opensearch.count(index=index)
        assert count["count"] == 1
        assert await opensearch.exists(index=index, id=saved.id)
