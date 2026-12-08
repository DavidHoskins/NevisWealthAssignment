import json
import logging
from collections.abc import Callable
from types import ModuleType

import pytest
from pydantic import ValidationError
from pythonjsonlogger.json import JsonFormatter

pytestmark = pytest.mark.usefixtures("environment", "isolated_logging")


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


def test_module_stops_without_api_keys(
    monkeypatch: pytest.MonkeyPatch, import_fresh: Callable[[str], ModuleType]
) -> None:
    monkeypatch.delenv("API_KEYS")

    with pytest.raises(ValidationError) as caught:
        import_fresh("app.asgi")

    assert "api_keys" in str(caught.value)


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


def test_module_redacts_with_the_configured_fields(
    monkeypatch: pytest.MonkeyPatch,
    import_fresh: Callable[[str], ModuleType],
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("LOG_REDACT_FIELDS", "q")

    import_fresh("app.asgi")
    logging.getLogger("app.example").info("Searched", extra={"q": "jane", "first_name": "Jane"})

    [line] = (json.loads(text) for text in capsys.readouterr().out.splitlines())
    assert (line["q"], line["first_name"]) == ("[REDACTED]", "Jane")


def test_module_stops_when_hash_has_no_key(
    monkeypatch: pytest.MonkeyPatch, import_fresh: Callable[[str], ModuleType]
) -> None:
    monkeypatch.setenv("LOG_REDACT_FIELDS", "email:hash")

    with pytest.raises(ValidationError):
        import_fresh("app.asgi")
