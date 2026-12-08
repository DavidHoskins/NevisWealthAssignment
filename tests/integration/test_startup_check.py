import logging

import pytest

from app.config import Settings
from app.main import create_app
from tests.logs import BOOTSTRAP


async def test_startup_check_passes_on_a_healthy_cluster(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)
    app = create_app(Settings())

    async with app.router.lifespan_context(app):
        assert (
            "app.bootstrap.runner",
            logging.INFO,
            "Startup check passed",
        ) in caplog.record_tuples
