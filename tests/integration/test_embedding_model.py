import logging
from collections.abc import AsyncIterator
from typing import Any

import pytest
from opensearchpy import AsyncOpenSearch

from app.bootstrap.checks import (
    StartupContext,
    ensure_embedding_model,
    ensure_ml_node_setting,
    wait_for_cluster_health,
)
from app.config import Settings

LOGGER = "app.bootstrap.checks"
ML_NODE_SETTING = "plugins.ml_commons.only_run_on_ml_node"
STEPS = (wait_for_cluster_health, ensure_ml_node_setting, ensure_embedding_model)


@pytest.fixture
async def opensearch() -> AsyncIterator[AsyncOpenSearch]:
    async with AsyncOpenSearch(hosts=[Settings().opensearch_url]) as client:
        yield client


@pytest.fixture
async def without_the_embedding_model(opensearch: AsyncOpenSearch) -> None:
    for model_id in await configured_models(opensearch):
        await opensearch.plugins.ml.undeploy_model(model_id=model_id)
        await opensearch.plugins.ml.delete_model(model_id=model_id)
    await opensearch.cluster.put_settings(
        body={"persistent": {ML_NODE_SETTING: None}, "transient": {ML_NODE_SETTING: None}}
    )


async def configured_models(opensearch: AsyncOpenSearch) -> dict[str, Any]:
    response = await opensearch.plugins.ml.search_models(
        body={
            "size": 10,
            "query": {
                "bool": {
                    "filter": [{"term": {"name.keyword": Settings().embedding_model_name}}],
                    "must_not": [{"exists": {"field": "chunk_number"}}],
                }
            },
        }
    )
    return {hit["_id"]: hit["_source"] for hit in response["hits"]["hits"]}


async def task_ids(opensearch: AsyncOpenSearch) -> set[str]:
    response = await opensearch.plugins.ml.search_tasks(
        body={"size": 100, "query": {"match_all": {}}, "_source": False}
    )
    return {hit["_id"] for hit in response["hits"]["hits"]}


async def run_steps(opensearch: AsyncOpenSearch) -> StartupContext:
    context = StartupContext(Settings(), opensearch)
    for step in STEPS:
        await step(context)
    return context


def messages(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.name == LOGGER]


@pytest.mark.usefixtures("without_the_embedding_model")
async def test_an_empty_cluster_gets_the_setting_and_a_deployed_model(
    opensearch: AsyncOpenSearch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)

    context = await run_steps(opensearch)

    settings = await opensearch.cluster.get_settings(params={"flat_settings": "true"})
    assert settings["persistent"][ML_NODE_SETTING] == "false"
    models = await configured_models(opensearch)
    assert list(models) == [context.embedding_model_id]
    [found] = models.values()
    assert found["model_state"] == "DEPLOYED"
    assert found["model_content_hash_value"] == Settings().embedding_model_content_hash
    logged = [message.lower() for message in messages(caplog)]
    assert any(message.startswith("set") and ML_NODE_SETTING in message for message in logged)
    assert any("registering" in message for message in logged)
    assert any("deploying" in message for message in logged)


async def test_a_second_run_registers_and_deploys_nothing(
    opensearch: AsyncOpenSearch, caplog: pytest.LogCaptureFixture
) -> None:
    first = await run_steps(opensearch)
    models_before = set(await configured_models(opensearch))
    tasks_before = await task_ids(opensearch)
    caplog.set_level(logging.INFO, logger=LOGGER)
    caplog.clear()

    second = await run_steps(opensearch)

    assert set(await configured_models(opensearch)) == models_before
    assert len(models_before) == 1
    assert await task_ids(opensearch) == tasks_before
    assert second.embedding_model_id == first.embedding_model_id
    logged = messages(caplog)
    assert any(ML_NODE_SETTING in message and "already false" in message for message in logged)
    assert f"Embedding model {second.embedding_model_id} is deployed" in logged
