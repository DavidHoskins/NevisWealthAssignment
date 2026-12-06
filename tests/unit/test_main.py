from collections.abc import Callable
from types import ModuleType

import pytest

from app import main
from app.config import Settings


def test_create_app_returns_a_new_app_each_call(settings: Settings) -> None:
    assert main.create_app(settings) is not main.create_app(settings)


def test_create_app_keeps_the_settings_it_is_given(settings: Settings) -> None:
    assert main.create_app(settings).state.settings is settings


def test_importing_the_module_does_not_read_the_environment(
    monkeypatch: pytest.MonkeyPatch, import_fresh: Callable[[str], ModuleType]
) -> None:
    monkeypatch.setenv("OPENSEARCH_STARTUP_TIMEOUT_SECONDS", "0")

    assert not hasattr(import_fresh("app.main"), "app")
