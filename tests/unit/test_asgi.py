from collections.abc import Callable
from types import ModuleType

import pytest
from pydantic import ValidationError

pytestmark = pytest.mark.usefixtures("empty_environment")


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
