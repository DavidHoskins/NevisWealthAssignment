from collections.abc import Callable
from types import ModuleType

import httpx
import pytest
import respx
from fastapi import FastAPI
from opensearchpy import AsyncOpenSearch

from app import main
from app.bootstrap.checks import StartupCheckError, StartupContext, Step
from app.bootstrap.ollama import TAGS_PATH
from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE
from app.config import Settings
from tests.unit.fakes import DEPLOYED_MODEL_ID, FakeCluster, FakeClusterFactory


@pytest.fixture
def client_arguments() -> list[dict[str, object]]:
    return []


@pytest.fixture
async def cluster(
    monkeypatch: pytest.MonkeyPatch,
    fake_cluster: FakeClusterFactory,
    client_arguments: list[dict[str, object]],
) -> FakeCluster:
    cluster = fake_cluster("green")

    def build(**arguments: object) -> AsyncOpenSearch:
        client_arguments.append(arguments)
        return cluster.client

    monkeypatch.setattr(main, "AsyncOpenSearch", build)
    return cluster


async def start_and_stop(app: FastAPI) -> None:
    async with app.router.lifespan_context(app):
        pass


def recorder(seen: list[StartupContext], *, fail: bool = False) -> Step:
    async def record(context: StartupContext) -> None:
        seen.append(context)
        if fail:
            raise StartupCheckError("OpenSearch is down")

    return record


def test_create_app_returns_a_new_app_each_call(settings: Settings) -> None:
    assert main.create_app(settings) is not main.create_app(settings)


def test_create_app_keeps_the_settings_it_is_given(settings: Settings) -> None:
    assert main.create_app(settings).state.settings is settings


def test_importing_the_module_does_not_read_the_environment(
    monkeypatch: pytest.MonkeyPatch, import_fresh: Callable[[str], ModuleType]
) -> None:
    monkeypatch.setenv("OPENSEARCH_STARTUP_TIMEOUT_SECONDS", "0")

    assert not hasattr(import_fresh("app.main"), "app")


async def test_lifespan_runs_the_check_with_a_client_for_the_configured_url(
    settings: Settings, cluster: FakeCluster, client_arguments: list[dict[str, object]]
) -> None:
    seen: list[StartupContext] = []

    await start_and_stop(main.create_app(settings, steps=(recorder(seen),)))

    assert client_arguments == [{"hosts": [settings.opensearch_url]}]
    [context] = seen
    assert context.settings is settings
    assert context.opensearch is cluster.client
    assert isinstance(context.ollama, httpx.AsyncClient)
    assert context.ollama.base_url == httpx.URL(settings.ollama_url)


async def test_lifespan_closes_the_client_on_shutdown(
    settings: Settings, cluster: FakeCluster
) -> None:
    seen: list[StartupContext] = []
    app = main.create_app(settings, steps=(recorder(seen),))

    async with app.router.lifespan_context(app):
        [context] = seen
        assert context.ollama is not None
        assert not cluster.closed
        assert not context.ollama.is_closed

    assert cluster.closed
    assert context.ollama.is_closed


async def test_lifespan_closes_the_client_when_the_check_fails(
    settings: Settings, cluster: FakeCluster
) -> None:
    seen: list[StartupContext] = []

    with pytest.raises(StartupCheckError):
        await start_and_stop(main.create_app(settings, steps=(recorder(seen, fail=True),)))

    [context] = seen
    assert cluster.closed
    assert context.ollama is not None
    assert context.ollama.is_closed


async def test_lifespan_keeps_the_startup_context_on_the_app(
    settings: Settings, cluster: FakeCluster
) -> None:
    seen: list[StartupContext] = []

    async def set_model_id(context: StartupContext) -> None:
        context.embedding_model_id = DEPLOYED_MODEL_ID

    app = main.create_app(settings, steps=(recorder(seen), set_model_id))

    async with app.router.lifespan_context(app):
        [context] = seen
        assert app.state.startup is context
        assert context.settings is settings
        assert context.opensearch is cluster.client
        assert isinstance(context.ollama, httpx.AsyncClient)
        assert context.embedding_model_id == DEPLOYED_MODEL_ID


async def test_a_failed_check_keeps_no_startup_context(
    settings: Settings, cluster: FakeCluster
) -> None:
    app = main.create_app(settings, steps=(recorder([], fail=True),))

    with pytest.raises(StartupCheckError):
        await start_and_stop(app)

    assert not hasattr(app.state, "startup")


async def test_create_app_runs_the_default_steps(settings: Settings, cluster: FakeCluster) -> None:
    with respx.mock(base_url=settings.ollama_url) as ollama:
        tags = ollama.get(TAGS_PATH).respond(
            json={"models": [{"name": settings.summary_model, "model": settings.summary_model}]}
        )
        await start_and_stop(main.create_app(settings))

        assert tags.call_count == 1
    assert cluster.calls == 1
    assert cluster.settings_writes == [
        {"persistent": {"action.auto_create_index": "-client-emails*,-clients*,-documents*,+*"}}
    ]
    assert cluster.ml.registered == []
    assert cluster.ml.deployed == []
    assert cluster.ingest.writes == [
        (INGEST_PIPELINE.name, INGEST_PIPELINE.definition(DEPLOYED_MODEL_ID))
    ]
    assert cluster.search_pipeline.writes == [
        (SEARCH_PIPELINE.name, SEARCH_PIPELINE.definition(DEPLOYED_MODEL_ID))
    ]
    assert [(name, body["aliases"]) for name, body in cluster.indices.created] == [
        ("client-emails-v1", {"client-emails": {}}),
        ("clients-v1", {"clients": {}}),
        ("documents-v1", {"documents": {}}),
    ]
