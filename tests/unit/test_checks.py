import logging
import re
import time
from itertools import islice
from typing import Any

import pytest
from opensearchpy import (
    AuthenticationException,
    AuthorizationException,
    NotFoundError,
    RequestError,
    TransportError,
)
from opensearchpy import ConnectionError as OpenSearchConnectionError

from app.bootstrap import checks
from app.bootstrap.checks import (
    AUTO_CREATE_SETTING,
    ML_NODE_SETTING,
    NotReady,
    StartupCheckError,
    StartupContext,
    Step,
    ensure_auto_create_setting,
    ensure_cluster_settings,
    ensure_embedding_model,
    ensure_index,
    ensure_indices,
    ensure_ingest_pipeline,
    ensure_ml_node_setting,
    ensure_search_pipeline,
    ensure_summary_model,
    poll_until,
    request,
    retry_delays,
    run_startup_check,
    wait_for_cluster_health,
)
from app.bootstrap.indices import MAPPINGS, IndexMapping
from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE, Pipeline
from app.config import Settings
from tests.unit.fakes import (
    CONTENT_HASH,
    DEPLOYED_MODEL_ID,
    HANG,
    MODEL_NAME,
    FakeCluster,
    FakeClusterFactory,
    FakePipelines,
    answer,
    model,
)

LOGGER = "app.bootstrap.checks"


@pytest.fixture(autouse=True)
def short_delays(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(checks, "RETRY_DELAY_SECONDS", 0.01)
    monkeypatch.setattr(checks, "MAX_RETRY_DELAY_SECONDS", 0.04)


@pytest.fixture
def short_timeout(empty_environment: None) -> Settings:
    return Settings(
        opensearch_startup_timeout_seconds=0.2, embedding_model_deploy_timeout_seconds=0.2
    )


@pytest.fixture
def logs(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    caplog.set_level(logging.INFO, logger=LOGGER)
    return caplog


def records(caplog: pytest.LogCaptureFixture, level: int) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.name == LOGGER and record.levelno == level
    ]


def delays(caplog: pytest.LogCaptureFixture) -> list[object]:
    return [
        record.args[2]
        for record in caplog.records
        if record.name == LOGGER
        and record.levelno == logging.WARNING
        and isinstance(record.args, tuple)
    ]


def unreachable() -> OpenSearchConnectionError:
    return OpenSearchConnectionError("N/A", "refused", None)


def test_retry_delays_double_up_to_the_maximum() -> None:
    assert list(islice(retry_delays(0.5, 5.0), 6)) == [0.5, 1.0, 2.0, 4.0, 5.0, 5.0]


@pytest.mark.parametrize("status", ["yellow", "green"])
async def test_wait_for_cluster_health_passes_at_once_on_a_ready_cluster(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    status: str,
) -> None:
    cluster = fake_cluster(status)

    await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert cluster.calls == 1
    assert records(logs, logging.WARNING) == []
    assert records(logs, logging.INFO)[-1] == f"OpenSearch cluster is {status}"


async def test_wait_for_cluster_health_retries_until_the_cluster_is_ready(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    error = unreachable()
    cluster = fake_cluster(error, "red", "yellow")

    await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert cluster.calls == 3
    first, second = records(logs, logging.WARNING)
    assert first == f"OpenSearch not ready (attempt 1, {error}); retrying in 0.0 s"
    assert "attempt 2" in second
    assert "red" in second
    assert "yellow" in records(logs, logging.INFO)[-1]
    assert delays(logs) == [0.01, 0.02]


async def test_wait_for_cluster_health_retries_a_server_error_until_the_cluster_is_ready(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster(TransportError(503, "master_not_discovered_exception", {}), "green")

    await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert cluster.calls == 2
    [warning] = records(logs, logging.WARNING)
    assert "503" in warning
    assert "green" in records(logs, logging.INFO)[-1]


@pytest.mark.parametrize(
    "error",
    [
        RequestError(400, "bad_request", {}),
        AuthenticationException(401, "unauthorized", {}),
        AuthorizationException(403, "forbidden", {}),
        NotFoundError(404, "not_found", {}),
    ],
    ids=["400", "401", "403", "404"],
)
async def test_a_client_error_fails_at_once_without_retrying(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    error: TransportError,
) -> None:
    cluster = fake_cluster(error)

    with pytest.raises(StartupCheckError, match=rf"OpenSearch.*{error.status_code}") as raised:
        await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert raised.value.__cause__ is error
    assert cluster.calls == 1
    assert records(logs, logging.WARNING) == []


@pytest.mark.parametrize(
    ("reply", "reason"),
    [("red", "cluster status red"), (unreachable(), str(unreachable()))],
    ids=["red", "unreachable"],
)
async def test_startup_fails_after_logged_retries_when_the_cluster_never_becomes_ready(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    reply: object,
    reason: str,
) -> None:
    cluster = fake_cluster(reply)

    with pytest.raises(StartupCheckError, match="OpenSearch") as raised:
        await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert f"({cluster.calls} attempts, last: {reason})" in str(raised.value)
    assert cluster.calls >= 4
    assert len(records(logs, logging.WARNING)) == cluster.calls
    slept = delays(logs)
    assert slept[:4] == [0.01, 0.02, 0.04, 0.04]
    assert set(slept[3:]) == {0.04}


async def test_a_health_request_that_hangs_is_bounded_by_the_timeout(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster(HANG)
    started = time.monotonic()

    with pytest.raises(StartupCheckError, match="OpenSearch"):
        await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert time.monotonic() - started < 1
    assert cluster.calls == 1


async def test_an_unexpected_error_is_not_retried(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster(ValueError("boom"))

    with pytest.raises(ValueError, match="boom"):
        await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert cluster.calls == 1


async def test_run_startup_check_runs_the_steps_in_order_and_logs_that_it_passed(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    context = StartupContext(short_timeout, fake_cluster("green").client)
    seen: list[tuple[str, StartupContext]] = []

    async def first(step_context: StartupContext) -> None:
        seen.append(("first", step_context))

    async def second(step_context: StartupContext) -> None:
        seen.append(("second", step_context))

    await run_startup_check(context, (first, second))

    assert seen == [("first", context), ("second", context)]
    assert records(logs, logging.INFO)[-1] == "Startup check passed"


async def test_run_startup_check_stops_at_the_first_failing_step(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    context = StartupContext(short_timeout, fake_cluster("green").client)
    called: list[str] = []

    async def failing(_: StartupContext) -> None:
        raise StartupCheckError("OpenSearch is down")

    async def never(_: StartupContext) -> None:
        called.append("never")

    with pytest.raises(StartupCheckError):
        await run_startup_check(context, (failing, never))

    assert called == []
    assert "Startup check passed" not in records(logs, logging.INFO)


def test_the_steps_follow_the_design_order() -> None:
    assert (
        wait_for_cluster_health,
        ensure_cluster_settings,
        ensure_embedding_model,
        ensure_ingest_pipeline,
        ensure_search_pipeline,
        ensure_indices,
        ensure_summary_model,
    ) == checks.STEPS


def test_the_context_has_no_model_id_until_step_3_sets_it(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    assert StartupContext(short_timeout, fake_cluster("green").client).embedding_model_id is None


async def test_poll_until_returns_the_value_once_ready_logging_each_retry_at_the_given_level(
    logs: pytest.LogCaptureFixture,
) -> None:
    replies: list[int | NotReady] = [NotReady("RUNNING"), NotReady("RUNNING"), 42]

    async def check() -> int:
        reply = replies.pop(0)
        if isinstance(reply, NotReady):
            raise reply
        return reply

    value = await poll_until(
        check, subject="Register task", goal="complete", within=0.2, level=logging.INFO
    )

    assert value == 42
    first, second = records(logs, logging.INFO)
    assert "Register task" in first
    assert "attempt 1" in first
    assert "RUNNING" in first
    assert "attempt 2" in second
    assert records(logs, logging.WARNING) == []


OLD_VERSION_HASH = "c15f0d2e62d872be5b5bc6c84d2e0f4921541e29fefbef51d59cc10a8ae30e0f"
ONNX_HASH = "89b6737ca1745a89eafdf37cc7de2a3aae05aca9aac32ac50a3349add67206bb"
FOUND_ID = "minilm-1"


async def set_ml_node(cluster: FakeCluster, settings: Settings) -> None:
    await ensure_ml_node_setting(StartupContext(settings, cluster.client))


async def ensure_model(cluster: FakeCluster, settings: Settings) -> StartupContext:
    context = StartupContext(settings, cluster.client)
    await ensure_embedding_model(context)
    return context


async def test_the_ml_setting_is_set_when_missing(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}

    await set_ml_node(cluster, short_timeout)

    assert cluster.settings_writes == [{"persistent": {ML_NODE_SETTING: False}}]
    assert any(
        ML_NODE_SETTING in message and message.startswith("Set")
        for message in records(logs, logging.INFO)
    )


@pytest.mark.parametrize("scope", ["persistent", "transient"])
async def test_the_ml_setting_already_false_is_not_written(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    scope: str,
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}
    cluster.settings[scope][ML_NODE_SETTING] = "false"

    await set_ml_node(cluster, short_timeout)

    assert cluster.settings_writes == []
    assert any(
        ML_NODE_SETTING in message and "already false" in message
        for message in records(logs, logging.INFO)
    )


@pytest.mark.parametrize(
    "settings",
    [
        {"persistent": {ML_NODE_SETTING: "true"}, "transient": {}},
        {"persistent": {}, "transient": {ML_NODE_SETTING: "true"}},
        {"persistent": {ML_NODE_SETTING: "false"}, "transient": {ML_NODE_SETTING: "true"}},
    ],
    ids=["persistent", "transient", "transient-over-persistent"],
)
async def test_the_ml_setting_set_to_true_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, settings: dict[str, dict[str, str]]
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = settings

    with pytest.raises(StartupCheckError, match=re.escape(ML_NODE_SETTING)):
        await set_ml_node(cluster, short_timeout)

    assert cluster.settings_writes == []


async def test_an_opensearch_error_while_reading_the_setting_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    error = TransportError(500, "internal_server_error", {})
    cluster.errors["cluster.get_settings"] = error

    with pytest.raises(StartupCheckError, match=r"read the cluster settings.*500") as raised:
        await set_ml_node(cluster, short_timeout)

    assert raised.value.__cause__ is error


async def test_a_deployed_model_is_used_as_it_is(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")

    context = await ensure_model(cluster, short_timeout)

    assert cluster.ml.registered == []
    assert cluster.ml.deployed == []
    assert context.embedding_model_id == DEPLOYED_MODEL_ID
    assert any(DEPLOYED_MODEL_ID in message for message in records(logs, logging.INFO))


@pytest.mark.parametrize("state", ["REGISTERED", "UNDEPLOYED"])
async def test_a_registered_model_is_deployed_not_registered_again(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, state: str
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model(state)}
    cluster.ml.task_replies = {"DEPLOY_MODEL": ["RUNNING", "COMPLETED"]}

    context = await ensure_model(cluster, short_timeout)

    assert cluster.ml.registered == []
    assert cluster.ml.deployed == [FOUND_ID]
    assert cluster.ml.scripts["DEPLOY_MODEL"].calls == 2
    assert context.embedding_model_id == FOUND_ID


async def test_a_missing_model_is_registered_then_deployed(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {}
    cluster.ml.task_replies = {
        "REGISTER_MODEL": ["RUNNING", "COMPLETED"],
        "DEPLOY_MODEL": ["RUNNING", "COMPLETED"],
    }

    context = await ensure_model(cluster, short_timeout)

    assert cluster.ml.registered == [
        {"name": MODEL_NAME, "version": "1.0.2", "model_format": "TORCH_SCRIPT"}
    ]
    [model_id] = cluster.ml.models
    assert cluster.ml.deployed == [model_id]
    assert cluster.ml.scripts["REGISTER_MODEL"].calls == 2
    assert cluster.ml.scripts["DEPLOY_MODEL"].calls == 2
    assert cluster.ml.models[model_id]["model_state"] == "DEPLOYED"
    assert context.embedding_model_id == model_id
    info = [message.lower() for message in records(logs, logging.INFO)]
    assert any("registering" in message for message in info)
    assert any("deploying" in message and model_id in message for message in info)


async def test_a_model_that_is_deploying_is_waited_for_not_deployed_again(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("DEPLOYING")}
    cluster.ml.model_states = ["DEPLOYING", "DEPLOYING", "DEPLOYED"]

    context = await ensure_model(cluster, short_timeout)

    assert cluster.ml.registered == []
    assert cluster.ml.deployed == []
    assert context.embedding_model_id == FOUND_ID


async def test_a_model_that_is_registering_is_waited_for_then_deployed(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERING")}
    cluster.ml.model_states = ["REGISTERING", "REGISTERED", "DEPLOYED"]

    context = await ensure_model(cluster, short_timeout)

    assert cluster.ml.registered == []
    assert cluster.ml.deployed == [FOUND_ID]
    assert context.embedding_model_id == FOUND_ID


async def test_a_deployed_task_is_followed_by_a_wait_until_the_model_reads_deployed(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.model_states = ["DEPLOYING", "DEPLOYING", "DEPLOYED"]

    context = await ensure_model(cluster, short_timeout)

    assert cluster.ml.deployed == [FOUND_ID]
    assert cluster.ml.model_script is not None
    assert cluster.ml.model_script.calls == 3
    assert context.embedding_model_id == FOUND_ID
    assert records(logs, logging.INFO)[-1] == f"Embedding model {FOUND_ID} is deployed"


async def test_a_model_that_never_settles_after_its_deploy_task_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.model_states = ["DEPLOYING"]
    started = time.monotonic()

    with pytest.raises(StartupCheckError, match=rf"{FOUND_ID}.*0\.2 s"):
        await ensure_model(cluster, short_timeout)

    assert cluster.ml.deployed == [FOUND_ID]
    assert time.monotonic() - started < 1


async def test_a_model_left_in_another_state_after_its_deploy_task_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.model_states = ["DEPLOY_FAILED"]

    with pytest.raises(StartupCheckError, match=rf"{FOUND_ID} is DEPLOY_FAILED") as raised:
        await ensure_model(cluster, short_timeout)

    message = str(raised.value)
    redeploy = message.find(f"POST _plugins/_ml/models/{FOUND_ID}/_deploy")
    assert 0 <= redeploy < message.find(f"DELETE _plugins/_ml/models/{FOUND_ID}")


TASK_CASES = pytest.mark.parametrize(
    ("task_type", "models"),
    [("REGISTER_MODEL", {}), ("DEPLOY_MODEL", {FOUND_ID: model("REGISTERED")})],
    ids=["register", "deploy"],
)


@TASK_CASES
async def test_a_failed_task_stops_startup(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    task_type: str,
    models: dict[str, dict[str, str]],
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = dict(models)
    cluster.ml.task_replies = {task_type: [{"state": "FAILED", "error": "out of memory"}]}

    with pytest.raises(StartupCheckError) as raised:
        await ensure_model(cluster, short_timeout)

    message = str(raised.value)
    assert task_type in message
    assert "FAILED" in message
    assert "out of memory" in message
    if task_type == "REGISTER_MODEL":
        assert cluster.ml.deployed == []


@TASK_CASES
async def test_a_task_that_never_completes_stops_startup_after_the_timeout(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    task_type: str,
    models: dict[str, dict[str, str]],
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = dict(models)
    cluster.ml.task_replies = {task_type: ["RUNNING"]}
    started = time.monotonic()

    with pytest.raises(StartupCheckError, match=r"0\.2 s"):
        await ensure_model(cluster, short_timeout)

    assert time.monotonic() - started < 1


async def test_a_task_request_that_hangs_is_bounded_by_the_timeout(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.task_replies = {"DEPLOY_MODEL": [HANG]}
    started = time.monotonic()

    with pytest.raises(StartupCheckError, match=r"0\.2 s"):
        await ensure_model(cluster, short_timeout)

    assert time.monotonic() - started < 1


async def test_task_polling_retries_a_server_error(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.task_replies = {
        "DEPLOY_MODEL": [TransportError(503, "service_unavailable", {}), "COMPLETED"]
    }

    context = await ensure_model(cluster, short_timeout)

    assert cluster.ml.scripts["DEPLOY_MODEL"].calls == 2
    assert context.embedding_model_id == FOUND_ID


async def test_a_model_that_never_settles_stops_startup_after_the_timeout(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("DEPLOYING")}
    cluster.ml.model_states = ["DEPLOYING"]

    with pytest.raises(StartupCheckError, match=FOUND_ID):
        await ensure_model(cluster, short_timeout)

    assert cluster.ml.deployed == []


@pytest.mark.parametrize("state", ["DEPLOY_FAILED", "PARTIALLY_DEPLOYED"])
async def test_a_model_in_another_state_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, state: str
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model(state)}

    with pytest.raises(
        StartupCheckError, match=rf"{FOUND_ID}.*{state}|{state}.*{FOUND_ID}"
    ) as raised:
        await ensure_model(cluster, short_timeout)

    message = str(raised.value)
    redeploy = message.find(f"POST _plugins/_ml/models/{FOUND_ID}/_deploy")
    assert 0 <= redeploy < message.find(f"DELETE _plugins/_ml/models/{FOUND_ID}")
    assert cluster.ml.registered == []
    assert cluster.ml.deployed == []


@pytest.mark.parametrize(
    "found",
    [
        model("REGISTERED", content_hash=OLD_VERSION_HASH),
        model("REGISTERED", content_hash=ONNX_HASH, model_format="ONNX"),
    ],
    ids=["1.0.1-torchscript", "1.0.2-onnx"],
)
async def test_a_found_model_of_another_version_or_format_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, found: dict[str, str]
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: dict(found)}

    with pytest.raises(StartupCheckError) as raised:
        await ensure_model(cluster, short_timeout)

    message = str(raised.value)
    assert FOUND_ID in message
    assert found["model_content_hash_value"] in message
    assert CONTENT_HASH in message
    assert "EMBEDDING_MODEL_CONTENT_HASH" in message
    assert cluster.ml.deployed == []


async def test_a_newly_registered_model_with_another_hash_stops_startup_before_deploying(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {}
    cluster.ml.registered_hash = OLD_VERSION_HASH

    with pytest.raises(StartupCheckError, match=OLD_VERSION_HASH):
        await ensure_model(cluster, short_timeout)

    assert len(cluster.ml.registered) == 1
    assert cluster.ml.deployed == []


async def test_two_models_with_the_configured_name_stop_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {"minilm-1": model("DEPLOYED"), "minilm-2": model("REGISTERED")}

    with pytest.raises(StartupCheckError) as raised:
        await ensure_model(cluster, short_timeout)

    message = str(raised.value)
    assert "minilm-1" in message
    assert "minilm-2" in message
    undeploy = message.find("POST _plugins/_ml/models/<id>/_undeploy")
    delete = message.find("DELETE _plugins/_ml/models/<id>")
    assert 0 <= undeploy < delete < message.find("make clean")
    assert cluster.ml.registered == []
    assert cluster.ml.deployed == []


async def test_the_model_is_looked_up_by_exact_name_without_chunks(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")

    await ensure_model(cluster, short_timeout)

    [body] = cluster.ml.searches
    query = body["query"]["bool"]
    assert query["filter"] == [{"term": {"name.keyword": MODEL_NAME}}]
    assert query["must_not"] == [{"exists": {"field": "chunk_number"}}]


async def test_an_opensearch_error_while_registering_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {}
    error = RequestError(400, "illegal_argument_exception", {})
    cluster.errors["plugins.ml.register_model"] = error

    with pytest.raises(StartupCheckError, match=r"register.*400") as raised:
        await ensure_model(cluster, short_timeout)

    assert raised.value.__cause__ is error


PIPELINE_CASES = pytest.mark.parametrize(
    ("step", "pipeline", "kind"),
    [
        (ensure_ingest_pipeline, INGEST_PIPELINE, "ingest"),
        (ensure_search_pipeline, SEARCH_PIPELINE, "search_pipeline"),
    ],
    ids=["ingest", "search"],
)
OTHER_KIND = {"ingest": "search_pipeline", "search_pipeline": "ingest"}


def pipelines(cluster: FakeCluster, kind: str) -> FakePipelines:
    fake: FakePipelines = getattr(cluster, kind)
    return fake


async def run_pipeline_step(
    step: Step, cluster: FakeCluster, settings: Settings, model_id: str | None = DEPLOYED_MODEL_ID
) -> None:
    await step(StartupContext(settings, cluster.client, embedding_model_id=model_id))


def without_model_processor(pipeline: Pipeline) -> dict[str, Any]:
    body = pipeline.definition(DEPLOYED_MODEL_ID)
    body[pipeline.processors] = [
        entry for entry in body[pipeline.processors] if pipeline.processor not in entry
    ]
    return body


@PIPELINE_CASES
async def test_a_missing_pipeline_is_created_with_the_deployed_model_id(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    step: Step,
    pipeline: Pipeline,
    kind: str,
) -> None:
    cluster = fake_cluster("green")

    await run_pipeline_step(step, cluster, short_timeout)

    assert pipelines(cluster, kind).writes == [
        (pipeline.name, pipeline.definition(DEPLOYED_MODEL_ID))
    ]
    assert (
        f"Created {pipeline.kind} pipeline {pipeline.name} version 1 with model {DEPLOYED_MODEL_ID}"
        in records(logs, logging.INFO)
    )
    assert pipelines(cluster, OTHER_KIND[kind]).writes == []


@PIPELINE_CASES
async def test_a_pipeline_at_version_1_with_the_deployed_model_is_left_untouched(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    step: Step,
    pipeline: Pipeline,
    kind: str,
) -> None:
    cluster = fake_cluster("green")
    fake = pipelines(cluster, kind)
    fake.pipelines[pipeline.name] = pipeline.definition(DEPLOYED_MODEL_ID)

    await run_pipeline_step(step, cluster, short_timeout)

    assert fake.reads == [pipeline.name]
    assert fake.writes == []
    assert (
        f"Found {pipeline.kind} pipeline {pipeline.name} at version 1 with model "
        f"{DEPLOYED_MODEL_ID}" in records(logs, logging.INFO)
    )


@PIPELINE_CASES
@pytest.mark.parametrize("version", [2, None], ids=["version-2", "no-version"])
async def test_a_pipeline_at_another_version_stops_startup(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    step: Step,
    pipeline: Pipeline,
    kind: str,
    version: int | None,
) -> None:
    cluster = fake_cluster("green")
    fake = pipelines(cluster, kind)
    body = pipeline.definition(DEPLOYED_MODEL_ID)
    del body["version"]
    if version is not None:
        body["version"] = version
    fake.pipelines[pipeline.name] = body

    with pytest.raises(StartupCheckError) as raised:
        await run_pipeline_step(step, cluster, short_timeout)

    message = str(raised.value)
    assert pipeline.label in message
    assert ("version 2" if version else "no version") in message
    assert "expected 1" in message
    assert f"DELETE {pipeline.path}" in message
    assert fake.writes == []


@PIPELINE_CASES
@pytest.mark.parametrize("found_model", ["old-model", None], ids=["old-model", "no-model"])
async def test_a_pipeline_with_another_model_id_stops_startup(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    step: Step,
    pipeline: Pipeline,
    kind: str,
    found_model: str | None,
) -> None:
    cluster = fake_cluster("green")
    fake = pipelines(cluster, kind)
    fake.pipelines[pipeline.name] = (
        pipeline.definition(found_model) if found_model else without_model_processor(pipeline)
    )

    with pytest.raises(StartupCheckError) as raised:
        await run_pipeline_step(step, cluster, short_timeout)

    message = str(raised.value)
    assert pipeline.label in message
    assert (found_model or "none") in message
    assert DEPLOYED_MODEL_ID in message
    assert f"DELETE {pipeline.path}" in message
    assert fake.writes == []


@PIPELINE_CASES
async def test_a_pipeline_step_without_the_model_id_stops_startup(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    step: Step,
    pipeline: Pipeline,
    kind: str,
) -> None:
    cluster = fake_cluster("green")
    fake = pipelines(cluster, kind)

    with pytest.raises(StartupCheckError, match="step 3") as raised:
        await run_pipeline_step(step, cluster, short_timeout, model_id=None)

    assert pipeline.label in str(raised.value)
    assert fake.reads == []
    assert fake.writes == []


@PIPELINE_CASES
async def test_an_opensearch_error_while_reading_a_pipeline_stops_startup(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    step: Step,
    pipeline: Pipeline,
    kind: str,
) -> None:
    cluster = fake_cluster("green")
    error = TransportError(500, "internal_server_error", {})
    cluster.errors[pipelines(cluster, kind).get_method] = error

    with pytest.raises(StartupCheckError, match=rf"read the {pipeline.label}.*500") as raised:
        await run_pipeline_step(step, cluster, short_timeout)

    assert raised.value.__cause__ is error


async def test_an_opensearch_error_while_creating_a_pipeline_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    error = RequestError(400, "illegal_argument_exception", {})
    cluster.errors["ingest.put_pipeline"] = error

    with pytest.raises(StartupCheckError, match=r"create the ingest pipeline.*400") as raised:
        await run_pipeline_step(ensure_ingest_pipeline, cluster, short_timeout)

    assert raised.value.__cause__ is error


EXPECTED = "-client-emails*,-clients*,-documents*,+*"


async def set_auto_create(cluster: FakeCluster, settings: Settings) -> None:
    await ensure_auto_create_setting(StartupContext(settings, cluster.client))


async def test_the_auto_create_setting_is_set_when_missing(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}

    await set_auto_create(cluster, short_timeout)

    assert cluster.settings_writes == [{"persistent": {AUTO_CREATE_SETTING: EXPECTED}}]
    assert f"Set cluster setting {AUTO_CREATE_SETTING} to {EXPECTED}" in records(logs, logging.INFO)


@pytest.mark.parametrize("scope", ["persistent", "transient"])
async def test_the_auto_create_setting_already_expected_is_not_written(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    scope: str,
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}
    cluster.settings[scope][AUTO_CREATE_SETTING] = EXPECTED

    await set_auto_create(cluster, short_timeout)

    assert cluster.settings_writes == []
    assert f"Cluster setting {AUTO_CREATE_SETTING} is already {EXPECTED}" in records(
        logs, logging.INFO
    )


@pytest.mark.parametrize(
    ("scope", "old"),
    [
        ("persistent", "-client-emails*,+*"),
        ("transient", "-documents*,+*"),
        ("persistent", "+*"),
        ("persistent", "-client-emails*,-documents*,+*"),
        ("transient", "-documents*,-client-emails*,+*"),
    ],
    ids=[
        "persistent-older-list",
        "transient-older-list",
        "persistent-allow-all",
        "persistent-0018-list",
        "transient-reordered-subset",
    ],
)
async def test_an_older_app_list_is_rewritten_in_its_scope_and_logged(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    scope: str,
    old: str,
) -> None:
    cluster = fake_cluster("green")
    other = "transient" if scope == "persistent" else "persistent"
    cluster.settings = {scope: {AUTO_CREATE_SETTING: old}, other: {}}

    await set_auto_create(cluster, short_timeout)

    assert cluster.settings_writes == [{scope: {AUTO_CREATE_SETTING: EXPECTED}}]
    assert cluster.settings[scope] == {AUTO_CREATE_SETTING: EXPECTED}
    assert cluster.settings[other] == {}
    assert (
        f"Rewrote cluster setting {AUTO_CREATE_SETTING} ({scope}) from {old} to {EXPECTED}"
        in records(logs, logging.INFO)
    )


@pytest.mark.parametrize(
    ("scope", "found", "unknown"),
    [
        ("persistent", "-client-emails*,-clients*,-documents*,-notes*,+*", ["-notes*"]),
        ("transient", "-documents*,-notes*,-archive*,+*", ["-archive*", "-notes*"]),
    ],
    ids=["newer-build", "unknown-and-missing"],
)
async def test_an_app_list_with_entries_this_build_does_not_know_stops_startup(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    scope: str,
    found: str,
    unknown: list[str],
) -> None:
    cluster = fake_cluster("green")
    other = "transient" if scope == "persistent" else "persistent"
    cluster.settings = {scope: {AUTO_CREATE_SETTING: found}, other: {}}

    with pytest.raises(StartupCheckError) as raised:
        await set_auto_create(cluster, short_timeout)

    message = str(raised.value)
    assert AUTO_CREATE_SETTING in message
    assert found in message
    assert all(entry in message for entry in unknown)
    assert EXPECTED in message
    assert cluster.settings_writes == []
    assert cluster.settings[scope] == {AUTO_CREATE_SETTING: found}


@pytest.mark.parametrize(
    ("settings", "found"),
    [
        ({"persistent": {AUTO_CREATE_SETTING: "true"}, "transient": {}}, "true"),
        ({"persistent": {}, "transient": {AUTO_CREATE_SETTING: "false"}}, "false"),
        (
            {"persistent": {AUTO_CREATE_SETTING: "-documents*,+logs-*"}, "transient": {}},
            "-documents*,+logs-*",
        ),
        (
            {"persistent": {AUTO_CREATE_SETTING: "+*,-documents*"}, "transient": {}},
            "+*,-documents*",
        ),
        ({"persistent": {AUTO_CREATE_SETTING: "-documents*"}, "transient": {}}, "-documents*"),
        (
            {
                "persistent": {AUTO_CREATE_SETTING: EXPECTED},
                "transient": {AUTO_CREATE_SETTING: "true"},
            },
            "true",
        ),
    ],
    ids=[
        "persistent-true",
        "transient-false",
        "foreign-allow",
        "allow-first",
        "no-final-allow",
        "transient-over-persistent",
    ],
)
async def test_another_auto_create_setting_stops_startup(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    settings: dict[str, dict[str, str]],
    found: str,
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = settings

    with pytest.raises(StartupCheckError) as raised:
        await set_auto_create(cluster, short_timeout)

    message = str(raised.value)
    assert AUTO_CREATE_SETTING in message
    assert f"is {found};" in message
    assert EXPECTED in message
    assert cluster.settings_writes == []


async def test_the_cluster_settings_step_sets_both_settings_when_missing(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}

    await ensure_cluster_settings(StartupContext(short_timeout, cluster.client))

    assert cluster.settings_writes == [
        {"persistent": {ML_NODE_SETTING: False}},
        {"persistent": {AUTO_CREATE_SETTING: EXPECTED}},
    ]


@pytest.mark.parametrize("missing_ok", [False, True])
async def test_request_fails_on_a_404_unless_missing_ok(missing_ok: bool) -> None:
    call = answer(NotFoundError(404, "index_not_found_exception", {}))

    if missing_ok:
        assert await request("read it", call, missing_ok=True) is None
    else:
        with pytest.raises(StartupCheckError, match="HTTP 404"):
            await request("read it", call)


@pytest.mark.parametrize("exists_ok", [False, True])
async def test_request_fails_on_already_exists_unless_exists_ok(exists_ok: bool) -> None:
    call = answer(RequestError(400, "resource_already_exists_exception", {}))

    if exists_ok:
        assert await request("create it", call, exists_ok=True) is None
    else:
        with pytest.raises(StartupCheckError, match="HTTP 400"):
            await request("create it", call)


INDEX_CASES = pytest.mark.parametrize(
    "mapping", MAPPINGS, ids=[mapping.alias for mapping in MAPPINGS]
)
DOCUMENTS = IndexMapping("documents", 1)


def index_body(
    mapping: IndexMapping, schema_version: int | None = 1, *, with_alias: bool = True
) -> dict[str, Any]:
    body = mapping.definition()
    if not with_alias:
        body["aliases"] = {}
    if schema_version is None:
        del body["mappings"]["_meta"]
    else:
        body["mappings"]["_meta"]["schema_version"] = schema_version
    return body


async def run_indices_step(cluster: FakeCluster, settings: Settings) -> None:
    await ensure_indices(StartupContext(settings, cluster.client))


async def run_index_step(cluster: FakeCluster, settings: Settings, mapping: IndexMapping) -> None:
    await ensure_index(StartupContext(settings, cluster.client), mapping)


async def test_missing_indices_are_created_with_their_aliases(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")

    await run_indices_step(cluster, short_timeout)

    assert cluster.indices.created == [
        (mapping.index, mapping.definition()) for mapping in MAPPINGS
    ]
    info = records(logs, logging.INFO)
    for mapping in MAPPINGS:
        assert (
            f"Created index {mapping.index} with alias {mapping.alias} at schema version 1" in info
        )


async def test_indices_behind_their_aliases_at_the_expected_version_are_left_untouched(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    for mapping in MAPPINGS:
        cluster.indices.add(mapping.index, mapping.definition())

    await run_indices_step(cluster, short_timeout)

    assert cluster.indices.created == []
    assert cluster.indices.reads == ["client-emails", "clients", "documents"]
    info = records(logs, logging.INFO)
    for mapping in MAPPINGS:
        assert (
            f"Found index {mapping.index} behind alias {mapping.alias} at schema version 1" in info
        )


@INDEX_CASES
@pytest.mark.parametrize("state", ["other-version", "two-indices", "plain-index"])
async def test_an_alias_that_resolves_elsewhere_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, mapping: IndexMapping, state: str
) -> None:
    cluster = fake_cluster("green")
    alias = mapping.alias
    if state == "plain-index":
        found = [alias]
        cluster.indices.add(alias, index_body(mapping, with_alias=False))
    else:
        found = [f"{alias}-v2"] if state == "other-version" else [f"{alias}-v1", f"{alias}-v2"]
        for name in found:
            cluster.indices.add(name, index_body(mapping))

    with pytest.raises(StartupCheckError) as raised:
        await run_index_step(cluster, short_timeout, mapping)

    message = str(raised.value)
    assert alias in message
    assert all(name in message for name in found)
    assert f"{alias}-v1" in message
    assert "make clean" in message
    assert cluster.indices.created == []


@INDEX_CASES
@pytest.mark.parametrize("schema_version", [2, None], ids=["version-2", "no-version"])
async def test_an_index_at_another_schema_version_stops_startup(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    mapping: IndexMapping,
    schema_version: int | None,
) -> None:
    cluster = fake_cluster("green")
    cluster.indices.add(mapping.index, index_body(mapping, schema_version))

    with pytest.raises(StartupCheckError) as raised:
        await run_index_step(cluster, short_timeout, mapping)

    message = str(raised.value)
    assert f"{mapping.alias}-v1" in message
    assert ("schema version 2" if schema_version else "no schema version") in message
    assert "expected 1" in message
    assert "make clean" in message
    assert cluster.indices.created == []


async def test_an_index_created_by_a_racing_start_is_read_again_and_checked(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.indices.created_elsewhere[DOCUMENTS.index] = DOCUMENTS.definition()

    await run_index_step(cluster, short_timeout, DOCUMENTS)

    assert cluster.indices.created == []
    assert cluster.indices.reads == ["documents", "documents"]
    info = records(logs, logging.INFO)
    again = next(
        position
        for position, message in enumerate(info)
        if "already exists" in message and "reading it again" in message
    )
    assert info.index("Found index documents-v1 behind alias documents at schema version 1") > again


async def test_an_index_created_by_a_racing_start_at_another_version_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.indices.created_elsewhere[DOCUMENTS.index] = index_body(DOCUMENTS, 2)

    with pytest.raises(StartupCheckError, match=r"documents-v1.*schema version 2.*expected 1"):
        await run_index_step(cluster, short_timeout, DOCUMENTS)

    assert cluster.indices.created == []


async def test_an_index_that_exists_without_its_alias_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    cluster.indices.add(DOCUMENTS.index, index_body(DOCUMENTS, with_alias=False))

    with pytest.raises(StartupCheckError) as raised:
        await run_index_step(cluster, short_timeout, DOCUMENTS)

    message = str(raised.value)
    assert "documents-v1" in message
    assert "alias documents" in message
    assert "_aliases" in message
    assert len(cluster.indices.reads) == 2
    assert cluster.indices.created == []


async def test_an_opensearch_error_while_reading_an_alias_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    error = TransportError(500, "internal_server_error", {})
    cluster.errors["indices.get"] = error

    with pytest.raises(StartupCheckError, match=r"read the alias client-emails.*500") as raised:
        await run_indices_step(cluster, short_timeout)

    assert raised.value.__cause__ is error


async def test_an_opensearch_error_while_creating_an_index_stops_startup(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster("green")
    error = RequestError(400, "mapper_parsing_exception", {})
    cluster.errors["indices.create"] = error

    with pytest.raises(StartupCheckError, match=r"create index client-emails-v1.*400") as raised:
        await run_indices_step(cluster, short_timeout)

    assert raised.value.__cause__ is error
