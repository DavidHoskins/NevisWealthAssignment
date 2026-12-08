import logging

import pytest

from app.bootstrap.steps.cluster import AUTO_CREATE_SETTING
from app.config import Settings
from app.main import create_app
from tests.logs import BOOTSTRAP, messages

CHANGES = ("Created", "Set cluster setting")
CLEARED = ("Created", f"Set cluster setting {AUTO_CREATE_SETTING} ")


async def start(caplog: pytest.LogCaptureFixture) -> list[str]:
    caplog.clear()
    app = create_app(Settings())
    async with app.router.lifespan_context(app):
        pass
    return messages(caplog)


async def test_startup_check_passes_on_a_healthy_cluster(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)
    app = create_app(Settings())

    async with app.router.lifespan_context(app):
        assert (
            "app.bootstrap.runner",
            logging.INFO,
            "Startup check passed",
        ) in caplog.record_tuples


@pytest.mark.usefixtures(
    "without_the_indices", "without_the_pipelines", "without_the_auto_create_setting"
)
async def test_startup_check_passes_on_an_empty_cluster_and_on_a_second_start(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)

    first = await start(caplog)
    second = await start(caplog)

    changes = [line for line in first if line.startswith(CLEARED)]
    assert "Startup check passed" in first
    assert [line.split(" ")[:3] for line in changes] == [
        ["Set", "cluster", "setting"],
        ["Created", "ingest", "pipeline"],
        ["Created", "search", "pipeline"],
        ["Created", "index", "client-emails-v1"],
        ["Created", "index", "clients-v1"],
        ["Created", "index", "documents-v1"],
    ]
    assert "Startup check passed" in second
    assert [line for line in second if line.startswith(CHANGES)] == []
