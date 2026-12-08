import inspect
from collections.abc import Callable
from types import ModuleType

import httpx
import pytest
import respx
from fastapi import FastAPI
from opensearchpy import AsyncOpenSearch

from app import main
from app.bootstrap.context import StartupContext
from app.bootstrap.ollama import TAGS_PATH
from app.bootstrap.opensearch import build_opensearch
from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE
from app.bootstrap.runner import StartupCheckError, Step
from app.config import Settings
from tests.fakes import DEPLOYED_MODEL_ID, FakeCluster, FakeClusterFactory, tags

OpenSearchFactory = Callable[[Settings], AsyncOpenSearch]


@pytest.fixture
def cluster(fake_cluster: FakeClusterFactory) -> FakeCluster:
    return fake_cluster("green")


@pytest.fixture
def built_for() -> list[Settings]:
    return []


@pytest.fixture
def factory(cluster: FakeCluster, built_for: list[Settings]) -> OpenSearchFactory:
    def build(settings: Settings) -> AsyncOpenSearch:
        built_for.append(settings)
        return cluster.client

    return build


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


def test_create_app_builds_the_client_with_build_opensearch_by_default() -> None:
    parameter = inspect.signature(main.create_app).parameters["opensearch_factory"]

    assert parameter.default is build_opensearch


async def test_lifespan_runs_the_check_with_the_client_the_factory_builds(
    settings: Settings,
    cluster: FakeCluster,
    factory: OpenSearchFactory,
    built_for: list[Settings],
) -> None:
    seen: list[StartupContext] = []

    await start_and_stop(
        main.create_app(settings, steps=(recorder(seen),), opensearch_factory=factory)
    )

    assert built_for == [settings]
    [context] = seen
    assert context.settings is settings
    assert context.opensearch is cluster.client
    assert isinstance(context.ollama, httpx.AsyncClient)
    assert context.ollama.base_url == httpx.URL(settings.ollama_url)


async def test_lifespan_closes_the_client_on_shutdown(
    settings: Settings, cluster: FakeCluster, factory: OpenSearchFactory
) -> None:
    seen: list[StartupContext] = []
    app = main.create_app(settings, steps=(recorder(seen),), opensearch_factory=factory)

    async with app.router.lifespan_context(app):
        [context] = seen
        assert not cluster.closed
        assert not context.ollama.is_closed

    assert cluster.closed
    assert context.ollama.is_closed


async def test_lifespan_closes_the_client_when_the_check_fails(
    settings: Settings, cluster: FakeCluster, factory: OpenSearchFactory
) -> None:
    seen: list[StartupContext] = []
    app = main.create_app(settings, steps=(recorder(seen, fail=True),), opensearch_factory=factory)

    with pytest.raises(StartupCheckError):
        await start_and_stop(app)

    [context] = seen
    assert cluster.closed
    assert context.ollama.is_closed


async def test_lifespan_keeps_the_startup_context_on_the_app(
    settings: Settings, cluster: FakeCluster, factory: OpenSearchFactory
) -> None:
    seen: list[StartupContext] = []

    async def set_model_id(context: StartupContext) -> None:
        context.embedding_model_id = DEPLOYED_MODEL_ID

    app = main.create_app(
        settings, steps=(recorder(seen), set_model_id), opensearch_factory=factory
    )

    async with app.router.lifespan_context(app):
        [context] = seen
        assert app.state.startup is context
        assert context.settings is settings
        assert context.opensearch is cluster.client
        assert isinstance(context.ollama, httpx.AsyncClient)
        assert context.embedding_model_id == DEPLOYED_MODEL_ID


async def test_a_failed_check_keeps_no_startup_context(
    settings: Settings, factory: OpenSearchFactory
) -> None:
    app = main.create_app(settings, steps=(recorder([], fail=True),), opensearch_factory=factory)

    with pytest.raises(StartupCheckError):
        await start_and_stop(app)

    assert not hasattr(app.state, "startup")


async def test_create_app_runs_the_default_steps(
    settings: Settings, cluster: FakeCluster, factory: OpenSearchFactory
) -> None:
    with respx.mock(base_url=settings.ollama_url) as ollama:
        listed = ollama.get(TAGS_PATH).respond(json=tags(settings.summary_model))
        await start_and_stop(main.create_app(settings, opensearch_factory=factory))

        assert listed.call_count == 1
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
