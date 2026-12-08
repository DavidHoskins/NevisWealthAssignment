import logging

import pytest

BOOTSTRAP = "app.bootstrap"


def records(caplog: pytest.LogCaptureFixture, level: int | None = None) -> list[logging.LogRecord]:
    return [
        record
        for record in caplog.records
        if (record.name == BOOTSTRAP or record.name.startswith(f"{BOOTSTRAP}."))
        and (level is None or record.levelno == level)
    ]


def messages(caplog: pytest.LogCaptureFixture, level: int | None = None) -> list[str]:
    return [record.getMessage() for record in records(caplog, level)]
