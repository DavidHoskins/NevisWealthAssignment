import io
import json
import logging
from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.config import DEFAULT_REDACT_FIELDS, Settings
from app.logging.redaction import RedactionFilter
from app.logging.setup import configure_logging
from app.main import create_app

Lines = Callable[[], list[dict[str, Any]]]


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client


@pytest.fixture
def output() -> io.StringIO:
    return io.StringIO()


@pytest.fixture
def logs(isolated_logging: None, output: io.StringIO) -> Lines:
    configure_logging("INFO", RedactionFilter(DEFAULT_REDACT_FIELDS, None))
    [handler] = logging.getLogger().handlers
    assert isinstance(handler, logging.StreamHandler)
    handler.setStream(output)

    def read() -> list[dict[str, Any]]:
        return [json.loads(line) for line in output.getvalue().splitlines()]

    return read
