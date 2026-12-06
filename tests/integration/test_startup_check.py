import logging

import pytest

from app.config import Settings
from app.main import create_app


async def test_startup_check_passes_on_a_healthy_cluster(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="app.bootstrap.checks")
    app = create_app(Settings())

    async with app.router.lifespan_context(app):
        assert (
            "app.bootstrap.checks",
            logging.INFO,
            "Startup check passed",
        ) in caplog.record_tuples
