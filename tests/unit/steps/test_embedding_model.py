import logging
import time

import pytest
from opensearchpy import RequestError, TransportError

from app.bootstrap.context import StartupContext
from app.bootstrap.runner import StartupCheckError
from app.bootstrap.steps.embedding_model import ensure_embedding_model
from tests.fakes import (
    CONTENT_HASH,
    DEPLOYED_MODEL_ID,
    HANG,
    MODEL_NAME,
    ContextFactory,
    FakeClusterFactory,
    Script,
    model,
)
from tests.logs import messages

pytestmark = pytest.mark.usefixtures("short_delays")

OLD_VERSION_HASH = "c15f0d2e62d872be5b5bc6c84d2e0f4921541e29fefbef51d59cc10a8ae30e0f"
ONNX_HASH = "89b6737ca1745a89eafdf37cc7de2a3aae05aca9aac32ac50a3349add67206bb"
FOUND_ID = "minilm-1"


async def ensure_model(context: StartupContext) -> StartupContext:
    await ensure_embedding_model(context)
    return context


async def test_a_deployed_model_is_used_as_it_is(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")

    context = await ensure_model(make_context(cluster))

    assert cluster.ml.registered == []
    assert cluster.ml.deployed == []
    assert context.embedding_model_id == DEPLOYED_MODEL_ID
    assert any(DEPLOYED_MODEL_ID in message for message in messages(logs, logging.INFO))


async def test_a_model_stored_as_deployed_is_waited_for_until_a_node_has_it_loaded(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.profile_script = Script([{}, "DEPLOYING", "DEPLOYED"])

    context = await ensure_model(make_context(cluster))

    assert cluster.ml.profile_script.calls == 3
    assert cluster.ml.deployed == []
    assert context.embedding_model_id == DEPLOYED_MODEL_ID
    assert messages(logs, logging.INFO)[-1] == f"Embedding model {DEPLOYED_MODEL_ID} is deployed"


async def test_a_model_stored_as_deployed_that_never_loads_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.profile_script = Script([{}])
    context = make_context(cluster)
    started = time.monotonic()

    with pytest.raises(
        StartupCheckError, match=rf"{DEPLOYED_MODEL_ID} did not load on a node within 0\.3 s"
    ) as raised:
        await ensure_model(context)

    assert time.monotonic() - started < 1
    assert f"POST _plugins/_ml/models/{DEPLOYED_MODEL_ID}/_deploy" in str(raised.value)
    assert cluster.ml.deployed == []
    assert context.embedding_model_id is None


async def test_a_model_deployed_by_the_step_is_also_checked_on_the_nodes(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.profile_script = Script([{}, "DEPLOYED"])

    context = await ensure_model(make_context(cluster))

    assert cluster.ml.deployed == [FOUND_ID]
    assert cluster.ml.profile_script.calls == 2
    assert context.embedding_model_id == FOUND_ID


@pytest.mark.parametrize("state", ["REGISTERED", "UNDEPLOYED"])
async def test_a_registered_model_is_deployed_not_registered_again(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, state: str
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model(state)}
    cluster.ml.task_scripts["DEPLOY_MODEL"] = Script(["RUNNING", "COMPLETED"])

    context = await ensure_model(make_context(cluster))

    assert cluster.ml.registered == []
    assert cluster.ml.deployed == [FOUND_ID]
    assert cluster.ml.task_scripts["DEPLOY_MODEL"].calls == 2
    assert context.embedding_model_id == FOUND_ID


async def test_a_missing_model_is_registered_then_deployed(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {}
    cluster.ml.task_scripts = {
        "REGISTER_MODEL": Script(["RUNNING", "COMPLETED"]),
        "DEPLOY_MODEL": Script(["RUNNING", "COMPLETED"]),
    }

    context = await ensure_model(make_context(cluster))

    assert cluster.ml.registered == [
        {"name": MODEL_NAME, "version": "1.0.2", "model_format": "TORCH_SCRIPT"}
    ]
    [model_id] = cluster.ml.models
    assert cluster.ml.deployed == [model_id]
    assert cluster.ml.task_scripts["REGISTER_MODEL"].calls == 2
    assert cluster.ml.task_scripts["DEPLOY_MODEL"].calls == 2
    assert cluster.ml.models[model_id]["model_state"] == "DEPLOYED"
    assert context.embedding_model_id == model_id
    info = [message.lower() for message in messages(logs, logging.INFO)]
    assert any("registering" in message for message in info)
    assert any("deploying" in message and model_id in message for message in info)


async def test_a_model_that_is_deploying_is_waited_for_not_deployed_again(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("DEPLOYING")}
    cluster.ml.model_script = Script(["DEPLOYING", "DEPLOYING", "DEPLOYED"])

    context = await ensure_model(make_context(cluster))

    assert cluster.ml.registered == []
    assert cluster.ml.deployed == []
    assert context.embedding_model_id == FOUND_ID


async def test_a_model_that_is_registering_is_waited_for_then_deployed(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERING")}
    cluster.ml.model_script = Script(["REGISTERING", "REGISTERED"], repeat_last=False)

    context = await ensure_model(make_context(cluster))

    assert cluster.ml.registered == []
    assert cluster.ml.deployed == [FOUND_ID]
    assert context.embedding_model_id == FOUND_ID


async def test_a_deployed_task_is_followed_by_a_wait_until_the_model_reads_deployed(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    script = Script(["DEPLOYING", "DEPLOYING"], repeat_last=False)
    cluster.ml.model_script = script

    context = await ensure_model(make_context(cluster))

    assert cluster.ml.deployed == [FOUND_ID]
    assert script.calls == 3
    assert context.embedding_model_id == FOUND_ID
    assert messages(logs, logging.INFO)[-1] == f"Embedding model {FOUND_ID} is deployed"


async def test_a_model_that_never_settles_after_its_deploy_task_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.model_script = Script(["DEPLOYING"])
    started = time.monotonic()

    with pytest.raises(StartupCheckError, match=rf"{FOUND_ID}.*0\.3 s"):
        await ensure_model(make_context(cluster))

    assert cluster.ml.deployed == [FOUND_ID]
    assert time.monotonic() - started < 1


async def test_a_model_left_in_another_state_after_its_deploy_task_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.model_script = Script(["DEPLOY_FAILED"])

    with pytest.raises(
        StartupCheckError, match=rf"{FOUND_ID} is DEPLOY_FAILED after its deploy task completed"
    ) as raised:
        await ensure_model(make_context(cluster))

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
    make_context: ContextFactory,
    task_type: str,
    models: dict[str, dict[str, str]],
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = dict(models)
    cluster.ml.task_scripts[task_type] = Script([{"state": "FAILED", "error": "out of memory"}])

    with pytest.raises(StartupCheckError) as raised:
        await ensure_model(make_context(cluster))

    message = str(raised.value)
    assert task_type in message
    assert "FAILED" in message
    assert "out of memory" in message
    if task_type == "REGISTER_MODEL":
        assert cluster.ml.deployed == []


@TASK_CASES
async def test_a_task_that_never_completes_stops_startup_after_the_timeout(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    task_type: str,
    models: dict[str, dict[str, str]],
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = dict(models)
    cluster.ml.task_scripts[task_type] = Script(["RUNNING"])
    started = time.monotonic()

    with pytest.raises(StartupCheckError, match=r"0\.3 s"):
        await ensure_model(make_context(cluster))

    assert time.monotonic() - started < 1


async def test_a_task_request_that_hangs_is_bounded_by_the_timeout(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.task_scripts["DEPLOY_MODEL"] = Script([HANG])
    started = time.monotonic()

    with pytest.raises(StartupCheckError, match=r"0\.3 s"):
        await ensure_model(make_context(cluster))

    assert time.monotonic() - started < 1


async def test_task_polling_retries_a_server_error(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("REGISTERED")}
    cluster.ml.task_scripts["DEPLOY_MODEL"] = Script(
        [TransportError(503, "service_unavailable", {}), "COMPLETED"]
    )

    context = await ensure_model(make_context(cluster))

    assert cluster.ml.task_scripts["DEPLOY_MODEL"].calls == 2
    assert context.embedding_model_id == FOUND_ID


async def test_a_model_that_never_settles_stops_startup_after_the_timeout(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model("DEPLOYING")}
    cluster.ml.model_script = Script(["DEPLOYING"])
    started = time.monotonic()

    with pytest.raises(
        StartupCheckError,
        match=rf"{FOUND_ID} did not finish registering or deploying within 0\.3 s",
    ):
        await ensure_model(make_context(cluster))

    assert time.monotonic() - started < 1
    assert cluster.ml.deployed == []


@pytest.mark.parametrize("state", ["DEPLOY_FAILED", "PARTIALLY_DEPLOYED"])
async def test_a_model_in_another_state_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, state: str
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: model(state)}

    with pytest.raises(
        StartupCheckError, match=rf"{FOUND_ID}.*{state}|{state}.*{FOUND_ID}"
    ) as raised:
        await ensure_model(make_context(cluster))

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
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, found: dict[str, str]
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {FOUND_ID: dict(found)}

    with pytest.raises(StartupCheckError) as raised:
        await ensure_model(make_context(cluster))

    message = str(raised.value)
    assert FOUND_ID in message
    assert found["model_content_hash_value"] in message
    assert CONTENT_HASH in message
    assert "EMBEDDING_MODEL_CONTENT_HASH" in message
    assert cluster.ml.deployed == []


async def test_a_newly_registered_model_with_another_hash_stops_startup_before_deploying(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {}
    cluster.ml.registered_hash = OLD_VERSION_HASH

    with pytest.raises(StartupCheckError, match=OLD_VERSION_HASH):
        await ensure_model(make_context(cluster))

    assert len(cluster.ml.registered) == 1
    assert cluster.ml.deployed == []


async def test_two_models_with_the_configured_name_stop_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {"minilm-1": model("DEPLOYED"), "minilm-2": model("REGISTERED")}

    with pytest.raises(StartupCheckError) as raised:
        await ensure_model(make_context(cluster))

    message = str(raised.value)
    assert "minilm-1" in message
    assert "minilm-2" in message
    undeploy = message.find("POST _plugins/_ml/models/<id>/_undeploy")
    delete = message.find("DELETE _plugins/_ml/models/<id>")
    assert 0 <= undeploy < delete < message.find("make clean")
    assert cluster.ml.registered == []
    assert cluster.ml.deployed == []


async def test_the_model_is_looked_up_by_exact_name_without_chunks(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")

    await ensure_model(make_context(cluster))

    [body] = cluster.ml.searches
    query = body["query"]["bool"]
    assert query["filter"] == [{"term": {"name.keyword": MODEL_NAME}}]
    assert query["must_not"] == [{"exists": {"field": "chunk_number"}}]


async def test_an_opensearch_error_while_registering_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.ml.models = {}
    error = RequestError(400, "illegal_argument_exception", {})
    cluster.errors["plugins.ml.register_model"] = error

    with pytest.raises(StartupCheckError, match=r"register.*400") as raised:
        await ensure_model(make_context(cluster))

    assert raised.value.__cause__ is error
