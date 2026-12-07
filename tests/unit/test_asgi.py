import logging
from collections.abc import Callable
from types import ModuleType

import pytest
from pydantic import ValidationError
from pythonjsonlogger.json import JsonFormatter

pytestmark = pytest.mark.usefixtures("empty_environment", "isolated_logging")


def test_module_builds_the_app_from_the_environment(
    monkeypatch: pytest.MonkeyPatch, import_fresh: Callable[[str], ModuleType]
) -> None:
    monkeypatch.setenv("OPENSEARCH_URL", "https://search.example:9200")

    asgi = import_fresh("app.asgi")

    assert asgi.app.state.settings.opensearch_url == "https://search.example:9200"


def test_module_stops_on_an_invalid_value(
    monkeypatch: pytest.MonkeyPatch, import_fresh: Callable[[str], ModuleType]
) -> None:
    monkeypatch.setenv("OPENSEARCH_STARTUP_TIMEOUT_SECONDS", "0")

    with pytest.raises(ValidationError):
        import_fresh("app.asgi")


def test_module_configures_json_logging_at_the_configured_level(
    monkeypatch: pytest.MonkeyPatch, import_fresh: Callable[[str], ModuleType]
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "WARNING")

    import_fresh("app.asgi")

    root = logging.getLogger()
    assert root.level == logging.WARNING
    [handler] = root.handlers
    assert isinstance(handler.formatter, JsonFormatter)


def test_module_stops_on_an_invalid_log_level(
    monkeypatch: pytest.MonkeyPatch, import_fresh: Callable[[str], ModuleType]
) -> None:
    monkeypatch.setenv("LOG_LEVEL", "VERBOSE")

    with pytest.raises(ValidationError):
        import_fresh("app.asgi")
