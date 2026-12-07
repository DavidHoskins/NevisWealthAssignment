import importlib
import logging
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType

import pytest

from app.config import Settings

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
