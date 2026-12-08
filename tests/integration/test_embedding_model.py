import logging
from typing import Any

import pytest
from opensearchpy import AsyncOpenSearch

from app.bootstrap.opensearch import live_model_state
from app.bootstrap.steps.cluster import ML_NODE_SETTING
from app.config import Settings
from tests.integration.helpers import RunSteps
from tests.logs import BOOTSTRAP, messages


@pytest.fixture
async def without_the_embedding_model(
    opensearch: AsyncOpenSearch, without_the_pipelines: None
) -> None:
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


@pytest.mark.usefixtures("without_the_embedding_model")
async def test_an_empty_cluster_gets_the_setting_and_a_deployed_model(
    opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)

    context = await run_steps()
    logged = [message.lower() for message in messages(caplog)]

    settings = await opensearch.cluster.get_settings(params={"flat_settings": "true"})
    assert settings["persistent"][ML_NODE_SETTING] == "false"
    assert context.embedding_model_id
    models = await configured_models(opensearch)
    assert list(models) == [context.embedding_model_id]
    [found] = models.values()
    assert found["model_state"] == "DEPLOYED"
    assert found["model_content_hash_value"] == Settings().embedding_model_content_hash
    assert any(message.startswith("set") and ML_NODE_SETTING in message for message in logged)
    assert any(message.startswith("registering embedding model") for message in logged)
    assert any(message.startswith("deploying embedding model") for message in logged)


async def test_a_second_run_registers_and_deploys_nothing(
    opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
) -> None:
    first = await run_steps()
    models_before = set(await configured_models(opensearch))
    tasks_before = await task_ids(opensearch)
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)
    caplog.clear()

    second = await run_steps()

    assert set(await configured_models(opensearch)) == models_before
    assert len(models_before) == 1
    assert await task_ids(opensearch) == tasks_before
    assert second.embedding_model_id == first.embedding_model_id
    logged = messages(caplog)
    assert any(ML_NODE_SETTING in message and "already false" in message for message in logged)
    assert f"Embedding model {second.embedding_model_id} is deployed" in logged


async def test_the_live_state_reads_the_nodes(
    opensearch: AsyncOpenSearch, run_steps: RunSteps
) -> None:
    context = await run_steps()
    assert context.embedding_model_id

    assert await live_model_state(opensearch, context.embedding_model_id) == "DEPLOYED"
    assert await live_model_state(opensearch, "no-such-model") == "not loaded on any node"
