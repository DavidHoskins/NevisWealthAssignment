import logging
import time
from collections.abc import Callable

import httpx
import pytest
from opensearchpy import ConnectionError as OpenSearchConnectionError
from opensearchpy import NotFoundError, TransportError

from app.bootstrap.context import StartupContext
from app.config import Settings
from app.services.health import check_dependencies
from tests.fakes import (
    DEPLOYED_MODEL_ID,
    HANG,
    FakeCluster,
    FakeClusterFactory,
    FakeOllama,
    Script,
    profile,
    tags,
)

UP = {"opensearch": "up", "ollama": "up"}
OPENSEARCH_DOWN = {"opensearch": "down", "ollama": "up"}
OLLAMA_DOWN = {"opensearch": "up", "ollama": "down"}
BOTH_DOWN = {"opensearch": "down", "ollama": "down"}
HEALTH_LOGGER = "app.services.health"

Change = Callable[[FakeCluster, FakeOllama, StartupContext], None]


@pytest.fixture
def settings(environment: None, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("HEALTH_CHECK_TIMEOUT_SECONDS", "0.2")
    return Settings()


@pytest.fixture
def cluster(fake_cluster: FakeClusterFactory) -> FakeCluster:
    return fake_cluster("green")


@pytest.fixture
def ollama(fake_ollama: FakeOllama) -> FakeOllama:
    return fake_ollama


@pytest.fixture
def context(settings: Settings, cluster: FakeCluster, ollama: FakeOllama) -> StartupContext:
    return StartupContext(settings, cluster.client, ollama.client, DEPLOYED_MODEL_ID)


def cluster_status(status: object) -> Change:
    def change(cluster: FakeCluster, ollama: FakeOllama, context: StartupContext) -> None:
        cluster.health_script = Script([status])

    return change


def failing(method: str, error: Exception) -> Change:
    def change(cluster: FakeCluster, ollama: FakeOllama, context: StartupContext) -> None:
        cluster.errors[method] = error

    return change


def live_state(reply: object) -> Change:
    def change(cluster: FakeCluster, ollama: FakeOllama, context: StartupContext) -> None:
        cluster.ml.profile_script = Script([reply])

    return change


def no_model_id(cluster: FakeCluster, ollama: FakeOllama, context: StartupContext) -> None:
    context.embedding_model_id = None


def tags_status(status: int) -> Change:
    def change(cluster: FakeCluster, ollama: FakeOllama, context: StartupContext) -> None:
        ollama.status = status

    return change


def tags_body(body: object) -> Change:
    def change(cluster: FakeCluster, ollama: FakeOllama, context: StartupContext) -> None:
        ollama.body = body

    return change


def ollama_error(error: object) -> Change:
    def change(cluster: FakeCluster, ollama: FakeOllama, context: StartupContext) -> None:
        ollama.error = error

    return change


def warnings(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [record for record in caplog.records if record.levelno >= logging.WARNING]


async def test_both_up(context: StartupContext, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        assert await check_dependencies(context) == UP

    assert warnings(caplog) == []


async def test_yellow_is_up(context: StartupContext, cluster: FakeCluster) -> None:
    cluster.health_script = Script(["yellow"])

    assert await check_dependencies(context) == UP


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(cluster_status("red"), id="red"),
        pytest.param(
            failing("cluster.health", OpenSearchConnectionError("N/A", "refused", None)),
            id="connection-error",
        ),
        pytest.param(
            failing("cluster.health", TransportError(500, "internal_server_error", {})),
            id="http-500",
        ),
        pytest.param(live_state({}), id="not-loaded"),
        pytest.param(live_state("DEPLOYING"), id="deploying"),
        pytest.param(live_state("DEPLOY_FAILED"), id="deploy-failed"),
        pytest.param(live_state(profile({"another-model": "DEPLOYED"})), id="another-model"),
        pytest.param(
            failing("plugins.ml.get_profile_models", NotFoundError(404, "not_found", {})),
            id="profile-error",
        ),
        pytest.param(no_model_id, id="no-model-id"),
    ],
)
async def test_opensearch_is_down_when(
    context: StartupContext, cluster: FakeCluster, ollama: FakeOllama, change: Change
) -> None:
    change(cluster, ollama, context)

    assert await check_dependencies(context) == OPENSEARCH_DOWN


async def test_one_node_with_the_model_deployed_is_up(
    context: StartupContext, cluster: FakeCluster
) -> None:
    cluster.ml.profile_script = Script(
        [profile({DEPLOYED_MODEL_ID: "DEPLOYING"}, {DEPLOYED_MODEL_ID: "DEPLOYED"})]
    )

    assert await check_dependencies(context) == UP


@pytest.mark.parametrize(
    "reply",
    [{}, {"nodes": {"node-1": {"models": {DEPLOYED_MODEL_ID: {"worker_nodes": ["node-1"]}}}}}],
    ids=["empty", "no-state"],
)
async def test_a_model_on_no_node_is_logged_as_not_loaded(
    context: StartupContext,
    cluster: FakeCluster,
    caplog: pytest.LogCaptureFixture,
    reply: dict[str, object],
) -> None:
    cluster.ml.profile_script = Script([reply])

    with caplog.at_level(logging.WARNING, logger=HEALTH_LOGGER):
        assert await check_dependencies(context) == OPENSEARCH_DOWN

    [record] = warnings(caplog)
    assert vars(record)["reason"] == "NotReady: embedding model not loaded on any node"


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(tags_status(500), id="http-500"),
        pytest.param(tags_body(tags("llama3.2:1b")), id="model-not-listed"),
        pytest.param(ollama_error(httpx.ConnectError("refused")), id="connect-error"),
        pytest.param(tags_body(b"not json"), id="not-json"),
    ],
)
async def test_ollama_is_down_when(
    context: StartupContext, cluster: FakeCluster, ollama: FakeOllama, change: Change
) -> None:
    change(cluster, ollama, context)

    assert await check_dependencies(context) == OLLAMA_DOWN


async def test_an_untagged_summary_model_matches_latest(
    context: StartupContext, ollama: FakeOllama, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SUMMARY_MODEL", "qwen2.5")
    context.settings = Settings()
    ollama.body = tags("qwen2.5:latest")

    assert await check_dependencies(context) == UP


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        pytest.param(cluster_status(HANG), OPENSEARCH_DOWN, id="cluster-health"),
        pytest.param(live_state(HANG), OPENSEARCH_DOWN, id="profile"),
        pytest.param(ollama_error(HANG), OLLAMA_DOWN, id="ollama-tags"),
    ],
)
async def test_a_hung_dependency_is_down_within_the_timeout(
    context: StartupContext,
    cluster: FakeCluster,
    ollama: FakeOllama,
    change: Change,
    expected: dict[str, str],
) -> None:
    change(cluster, ollama, context)
    start = time.monotonic()

    assert await check_dependencies(context) == expected
    assert time.monotonic() - start < 1


async def test_both_hung_take_one_timeout(
    context: StartupContext,
    cluster: FakeCluster,
    ollama: FakeOllama,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HEALTH_CHECK_TIMEOUT_SECONDS", "0.5")
    context.settings = Settings()
    cluster.health_script = Script([HANG])
    ollama.error = HANG
    start = time.monotonic()

    assert await check_dependencies(context) == BOTH_DOWN
    assert 0.5 <= time.monotonic() - start < 0.9


async def test_a_down_dependency_is_logged_with_its_reason(
    context: StartupContext,
    cluster: FakeCluster,
    ollama: FakeOllama,
    caplog: pytest.LogCaptureFixture,
) -> None:
    cluster.health_script = Script(["red"])

    with caplog.at_level(logging.WARNING, logger=HEALTH_LOGGER):
        await check_dependencies(context)

    [record] = warnings(caplog)
    assert record.name == HEALTH_LOGGER
    assert record.levelno == logging.WARNING
    assert record.getMessage() == "Dependency down"
    assert vars(record)["dependency"] == "opensearch"
    assert "red" in vars(record)["reason"]

    caplog.clear()
    cluster.health_script = Script(["green"])
    ollama.error = HANG

    with caplog.at_level(logging.WARNING, logger=HEALTH_LOGGER):
        await check_dependencies(context)

    [record] = warnings(caplog)
    assert vars(record)["dependency"] == "ollama"
    assert vars(record)["reason"] == "no answer within 0.2 s"
