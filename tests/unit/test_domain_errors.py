import json
import subprocess
import sys
from pathlib import Path

import pytest

from app.services.errors import (
    Conflict,
    DependencyError,
    DependencyFailed,
    DependencyTimeout,
    DependencyUnavailable,
    NotFound,
)

ROOT = Path(__file__).parents[2]
IMPORT_SERVICES = """
import importlib, json, pkgutil, sys
import app.services
names = [module.name for module in pkgutil.iter_modules(app.services.__path__)]
for name in names:
    importlib.import_module(f"app.services.{name}")
http = sorted(m for m in sys.modules if m.split(".")[0] in {"fastapi", "starlette"})
print(json.dumps({"names": names, "http": http}))
"""


@pytest.mark.parametrize("error_type", [NotFound, Conflict])
def test_not_found_and_conflict_keep_their_detail(error_type: type[NotFound | Conflict]) -> None:
    error = error_type("Client not found")

    assert error.detail == str(error) == "Client not found"


@pytest.mark.parametrize("error_type", [DependencyUnavailable, DependencyTimeout, DependencyFailed])
def test_dependency_errors_keep_the_dependency(error_type: type[DependencyError]) -> None:
    error = error_type("ollama")

    assert isinstance(error, DependencyError)
    assert error.dependency == str(error) == "ollama"


def test_the_services_import_nothing_from_fastapi_or_starlette() -> None:
    result = subprocess.run(
        [sys.executable, "-c", IMPORT_SERVICES], cwd=ROOT, capture_output=True, text=True
    )

    assert result.returncode == 0, result.stderr
    found = json.loads(result.stdout)
    assert {"errors", "health"} <= set(found["names"])
    assert found["http"] == []
