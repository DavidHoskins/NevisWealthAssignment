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
    WriteOutcomeUnknown,
)

ROOT = Path(__file__).parents[2]
IMPORT_PACKAGE = """
import importlib, json, pkgutil, sys
package = importlib.import_module(sys.argv[1])
names = [m.name for m in pkgutil.walk_packages(package.__path__, f"{package.__name__}.")]
for name in names:
    importlib.import_module(name)
http = sorted(m for m in sys.modules if m.split(".")[0] in {"fastapi", "starlette"})
print(json.dumps({"names": names, "http": http}))
"""


def imports_of(package: str, cwd: Path) -> dict[str, list[str]]:
    result = subprocess.run(
        [sys.executable, "-c", IMPORT_PACKAGE, package], cwd=cwd, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    found: dict[str, list[str]] = json.loads(result.stdout)
    return found


@pytest.mark.parametrize("error_type", [NotFound, Conflict])
def test_not_found_and_conflict_keep_their_detail(error_type: type[NotFound | Conflict]) -> None:
    error = error_type("Client not found")

    assert error.detail == str(error) == "Client not found"


@pytest.mark.parametrize("error_type", [DependencyUnavailable, DependencyTimeout, DependencyFailed])
def test_dependency_errors_keep_the_dependency(error_type: type[DependencyError]) -> None:
    error = error_type("ollama")

    assert isinstance(error, DependencyError)
    assert error.dependency == str(error) == "ollama"
    assert error.reason is None
    assert error.fields == {}


def test_a_dependency_error_carries_a_reason_and_log_fields() -> None:
    error = DependencyFailed("ollama", reason="model not found", fields={"client_id": "c1"})

    assert str(error) == "ollama"
    assert error.reason == "model not found"
    assert error.fields == {"client_id": "c1"}


def test_a_write_outcome_unknown_is_unavailable() -> None:
    error = WriteOutcomeUnknown("opensearch")

    assert isinstance(error, DependencyUnavailable)
    assert isinstance(error, DependencyError)
    assert error.dependency == "opensearch"


@pytest.mark.parametrize(
    ("package", "modules"),
    [
        ("app.services", {"app.services.errors", "app.services.health"}),
        ("app.repositories", {"app.repositories.emails", "app.repositories.clients"}),
    ],
)
def test_the_package_imports_nothing_from_fastapi_or_starlette(
    package: str, modules: set[str]
) -> None:
    found = imports_of(package, ROOT)

    assert modules <= set(found["names"])
    assert found["http"] == []


def test_the_import_check_finds_fastapi_in_a_subpackage(tmp_path: Path) -> None:
    leaf = tmp_path / "layered" / "sub" / "leaf.py"
    leaf.parent.mkdir(parents=True)
    (tmp_path / "layered" / "__init__.py").touch()
    (leaf.parent / "__init__.py").touch()
    leaf.write_text("import fastapi\n")

    found = imports_of("layered", tmp_path)

    assert "layered.sub.leaf" in found["names"]
    assert "fastapi" in found["http"]
