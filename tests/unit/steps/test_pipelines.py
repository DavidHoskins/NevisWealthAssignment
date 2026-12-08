import logging
from typing import Any

import pytest
from opensearchpy import RequestError, TransportError

from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE, Pipeline
from app.bootstrap.runner import StartupCheckError, Step
from app.bootstrap.steps.pipelines import ensure_ingest_pipeline, ensure_search_pipeline
from tests.fakes import (
    DEPLOYED_MODEL_ID,
    ContextFactory,
    FakeCluster,
    FakeClusterFactory,
    FakePipelines,
)
from tests.logs import messages

PIPELINE_CASES = pytest.mark.parametrize(
    ("step", "pipeline", "fake_attribute"),
    [
        (ensure_ingest_pipeline, INGEST_PIPELINE, "ingest"),
        (ensure_search_pipeline, SEARCH_PIPELINE, "search_pipeline"),
    ],
    ids=["ingest", "search"],
)
OTHER_FAKE_ATTRIBUTE = {"ingest": "search_pipeline", "search_pipeline": "ingest"}


def pipelines(cluster: FakeCluster, fake_attribute: str) -> FakePipelines:
    fake: FakePipelines = getattr(cluster, fake_attribute)
    return fake


def without_model_processor(pipeline: Pipeline) -> dict[str, Any]:
    body = pipeline.definition(DEPLOYED_MODEL_ID)
    body[pipeline.processors] = [
        entry for entry in body[pipeline.processors] if pipeline.processor not in entry
    ]
    return body


@PIPELINE_CASES
async def test_a_missing_pipeline_is_created_with_the_deployed_model_id(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    logs: pytest.LogCaptureFixture,
    step: Step,
    pipeline: Pipeline,
    fake_attribute: str,
) -> None:
    cluster = fake_cluster("green")

    await step(make_context(cluster, DEPLOYED_MODEL_ID))

    assert pipelines(cluster, fake_attribute).writes == [
        (pipeline.name, pipeline.definition(DEPLOYED_MODEL_ID))
    ]
    assert (
        f"Created {pipeline.kind} pipeline {pipeline.name} version {pipeline.version} "
        f"with model {DEPLOYED_MODEL_ID}" in messages(logs, logging.INFO)
    )
    assert pipelines(cluster, OTHER_FAKE_ATTRIBUTE[fake_attribute]).writes == []


@PIPELINE_CASES
async def test_a_pipeline_at_its_version_with_the_deployed_model_is_left_untouched(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    logs: pytest.LogCaptureFixture,
    step: Step,
    pipeline: Pipeline,
    fake_attribute: str,
) -> None:
    cluster = fake_cluster("green")
    fake = pipelines(cluster, fake_attribute)
    fake.pipelines[pipeline.name] = pipeline.definition(DEPLOYED_MODEL_ID)

    await step(make_context(cluster, DEPLOYED_MODEL_ID))

    assert fake.reads == [pipeline.name]
    assert fake.writes == []
    assert (
        f"Found {pipeline.kind} pipeline {pipeline.name} at version {pipeline.version} with model "
        f"{DEPLOYED_MODEL_ID}" in messages(logs, logging.INFO)
    )


@PIPELINE_CASES
@pytest.mark.parametrize("newer", [True, False], ids=["next-version", "no-version"])
async def test_a_pipeline_at_another_version_stops_startup(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    step: Step,
    pipeline: Pipeline,
    fake_attribute: str,
    newer: bool,
) -> None:
    cluster = fake_cluster("green")
    fake = pipelines(cluster, fake_attribute)
    body = pipeline.definition(DEPLOYED_MODEL_ID)
    del body["version"]
    if newer:
        body["version"] = pipeline.version + 1
    fake.pipelines[pipeline.name] = body

    with pytest.raises(StartupCheckError) as raised:
        await step(make_context(cluster, DEPLOYED_MODEL_ID))

    message = str(raised.value)
    assert pipeline.label in message
    assert (f"version {pipeline.version + 1}" if newer else "no version") in message
    assert f"expected {pipeline.version}" in message
    assert f"DELETE {pipeline.path}" in message
    assert fake.writes == []


@PIPELINE_CASES
@pytest.mark.parametrize("found_model", ["old-model", None], ids=["old-model", "no-model"])
async def test_a_pipeline_with_another_model_id_stops_startup(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    step: Step,
    pipeline: Pipeline,
    fake_attribute: str,
    found_model: str | None,
) -> None:
    cluster = fake_cluster("green")
    fake = pipelines(cluster, fake_attribute)
    fake.pipelines[pipeline.name] = (
        pipeline.definition(found_model) if found_model else without_model_processor(pipeline)
    )

    with pytest.raises(StartupCheckError) as raised:
        await step(make_context(cluster, DEPLOYED_MODEL_ID))

    message = str(raised.value)
    assert pipeline.label in message
    assert (found_model or "none") in message
    assert DEPLOYED_MODEL_ID in message
    assert f"DELETE {pipeline.path}" in message
    assert fake.writes == []


@PIPELINE_CASES
async def test_a_pipeline_step_without_the_model_id_stops_startup(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    step: Step,
    pipeline: Pipeline,
    fake_attribute: str,
) -> None:
    cluster = fake_cluster("green")
    fake = pipelines(cluster, fake_attribute)

    with pytest.raises(StartupCheckError, match="which the embedding model step sets") as raised:
        await step(make_context(cluster))

    assert pipeline.label in str(raised.value)
    assert fake.reads == []
    assert fake.writes == []


@PIPELINE_CASES
async def test_an_opensearch_error_while_reading_a_pipeline_stops_startup(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    step: Step,
    pipeline: Pipeline,
    fake_attribute: str,
) -> None:
    cluster = fake_cluster("green")
    error = TransportError(500, "internal_server_error", {})
    cluster.errors[pipelines(cluster, fake_attribute).get_method] = error

    with pytest.raises(StartupCheckError, match=rf"read the {pipeline.label}.*500") as raised:
        await step(make_context(cluster, DEPLOYED_MODEL_ID))

    assert raised.value.__cause__ is error


async def test_an_opensearch_error_while_creating_a_pipeline_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    error = RequestError(400, "illegal_argument_exception", {})
    cluster.errors["ingest.put_pipeline"] = error

    with pytest.raises(StartupCheckError, match=r"create the ingest pipeline.*400") as raised:
        await ensure_ingest_pipeline(make_context(cluster, DEPLOYED_MODEL_ID))

    assert raised.value.__cause__ is error
