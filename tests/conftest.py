from pathlib import Path

import pytest

SUITES = ("unit", "component", "integration", "evaluation")
TESTS_DIR = Path(__file__).parent


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        suite = item.path.relative_to(TESTS_DIR).parts[0]
        if suite in SUITES:
            item.add_marker(suite)
