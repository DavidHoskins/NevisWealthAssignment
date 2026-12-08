import logging

import pytest

BOOTSTRAP = "app.bootstrap"


def records(
    caplog: pytest.LogCaptureFixture, level: int | None = None, logger: str = BOOTSTRAP
) -> list[logging.LogRecord]:
    return [
        record
        for record in caplog.records
        if (record.name == logger or record.name.startswith(f"{logger}."))
        and (level is None or record.levelno == level)
    ]


def messages(
    caplog: pytest.LogCaptureFixture, level: int | None = None, logger: str = BOOTSTRAP
) -> list[str]:
    return [record.getMessage() for record in records(caplog, level, logger)]
