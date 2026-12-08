import importlib
import logging
import sys
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path
from types import ModuleType

import pytest
from opensearchpy import AsyncOpenSearch

from app.config import Settings
from tests.fakes import FakeCluster, FakeClusterFactory, FakeOllama

TESTS_DIR = Path(__file__).parent
TEST_API_KEY = "test-key-7f3a"
TEST_API_KEYS = ("key-one-7f3a", "key-two-7f3a")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        item.add_marker(item.path.relative_to(TESTS_DIR).parts[0])


@pytest.fixture
def environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    monkeypatch.setenv("API_KEYS", TEST_API_KEY)


@pytest.fixture
def settings(environment: None) -> Settings:
    return Settings()


@pytest.fixture
def fake_cluster(monkeypatch: pytest.MonkeyPatch) -> FakeClusterFactory:
    def build(*replies: object) -> FakeCluster:
        client = AsyncOpenSearch(hosts=["http://opensearch.invalid:9200"])
        cluster = FakeCluster(client, replies)
        monkeypatch.setattr(client.cluster, "health", cluster.health)
        monkeypatch.setattr(client.cluster, "get_settings", cluster.get_settings)
        monkeypatch.setattr(client.cluster, "put_settings", cluster.put_settings)
        for method in (
            "search_models",
            "register_model",
            "deploy_model",
            "get_task",
            "get_model",
            "get_profile_models",
        ):
            monkeypatch.setattr(client.plugins.ml, method, getattr(cluster.ml, method))
        monkeypatch.setattr(client.ingest, "get_pipeline", cluster.ingest.get)
        monkeypatch.setattr(client.ingest, "put_pipeline", cluster.ingest.put)
        monkeypatch.setattr(client.search_pipeline, "get", cluster.search_pipeline.get)
        monkeypatch.setattr(client.search_pipeline, "put", cluster.search_pipeline.put)
        monkeypatch.setattr(client.indices, "get", cluster.indices.get)
        monkeypatch.setattr(client.indices, "create", cluster.indices.create)
        monkeypatch.setattr(client, "close", cluster.close)
        return cluster

    return build


@pytest.fixture
async def fake_ollama() -> AsyncIterator[FakeOllama]:
    fake = FakeOllama(Settings.model_fields["summary_model"].default)
    async with fake.client:
        yield fake


@pytest.fixture
def import_fresh(monkeypatch: pytest.MonkeyPatch) -> Callable[[str], ModuleType]:
    def load(name: str) -> ModuleType:
        package, _, module = name.rpartition(".")
        monkeypatch.setattr(sys.modules[package], module, None, raising=False)
        monkeypatch.setitem(sys.modules, name, None)
        del sys.modules[name]
        return importlib.import_module(name)

    return load


@pytest.fixture
def isolated_logging() -> Iterator[None]:
    root = logging.getLogger()
    root_handlers, root_level = list(root.handlers), root.level
    saved = {
        name: (list(logger.handlers), logger.level, logger.propagate, logger.disabled)
        for name, logger in logging.root.manager.loggerDict.items()
        if isinstance(logger, logging.Logger)
    }
    yield
    root.handlers = [
        *(handler for handler in root_handlers if not is_pytest_handler(handler)),
        *(handler for handler in root.handlers if is_pytest_handler(handler)),
    ]
    root.setLevel(root_level)
    for name, logger in logging.root.manager.loggerDict.items():
        if not isinstance(logger, logging.Logger):
            continue
        handlers, level, propagate, disabled = saved.get(name, ([], logging.NOTSET, True, False))
        logger.handlers = handlers
        logger.setLevel(level)
        logger.propagate = propagate
        logger.disabled = disabled


def is_pytest_handler(handler: logging.Handler) -> bool:
    return type(handler).__module__ == "_pytest.logging"
