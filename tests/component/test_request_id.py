import io
import json
import logging
import uuid
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from app.config import DEFAULT_REDACT_FIELDS
from app.logging.redaction import RedactionFilter
from app.logging.setup import configure_logging

pytestmark = pytest.mark.usefixtures("isolated_logging")

Lines = Callable[[], list[dict[str, Any]]]
REQUEST_LOGGER = "app.api.middleware"
VALID_IDS = ["3f2b8a9e-6c1d-4e5f-9a7b-1c2d3e4f5a6b", "abc_DEF-123", "a" * 64]
INVALID_IDS = [None, "", "a" * 65, "has space", "jane.doe@neviswealth.com", "a/b", "a;b"]


@pytest.fixture
def output() -> io.StringIO:
    return io.StringIO()


@pytest.fixture
def logs(output: io.StringIO) -> Lines:
    configure_logging("INFO", RedactionFilter(DEFAULT_REDACT_FIELDS, None))
    [handler] = logging.getLogger().handlers
    assert isinstance(handler, logging.StreamHandler)
    handler.setStream(output)

    def read() -> list[dict[str, Any]]:
        return [json.loads(line) for line in output.getvalue().splitlines()]

    return read


@pytest.fixture(params=["async", "sync"])
def log_route(request: pytest.FixtureRequest, app: FastAPI) -> str:
    logger = logging.getLogger("app.example")

    async def log_async() -> dict[str, str]:
        logger.info("Inside")
        return {}

    def log_sync() -> dict[str, str]:
        logger.info("Inside")
        return {}

    app.add_api_route("/test/log", log_async if request.param == "async" else log_sync)
    return "/test/log"


@pytest.fixture
def raise_route(app: FastAPI) -> str:
    async def fail() -> None:
        raise RuntimeError("boom")

    app.add_api_route("/test/raise", fail)
    return "/test/raise"


def request_lines(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [line for line in lines if line["logger"] == REQUEST_LOGGER]


def headers_for(value: str | None) -> dict[str, str]:
    return {} if value is None else {"X-Request-ID": value}


@pytest.mark.parametrize("request_id", VALID_IDS)
async def test_a_valid_request_id_is_returned_and_logged(
    client: httpx.AsyncClient, logs: Lines, log_route: str, request_id: str
) -> None:
    response = await client.get(log_route, headers={"X-Request-ID": request_id})
    logging.getLogger("app.example").info("After")

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == request_id
    lines = logs()
    [inside] = [line for line in lines if line["event"] == "Inside"]
    [handled] = request_lines(lines)
    [after] = [line for line in lines if line["event"] == "After"]
    assert inside["request_id"] == request_id
    assert handled["request_id"] == request_id
    assert after["request_id"] is None


@pytest.mark.parametrize("sent", INVALID_IDS)
async def test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid(
    client: httpx.AsyncClient,
    logs: Lines,
    log_route: str,
    sent: str | None,
) -> None:
    response = await client.get(log_route, headers=headers_for(sent))

    returned = response.headers["X-Request-ID"]
    assert uuid.UUID(returned).version == 4
    assert str(uuid.UUID(returned)) == returned
    lines = logs()
    [inside] = [line for line in lines if line["event"] == "Inside"]
    [handled] = request_lines(lines)
    assert inside["request_id"] == returned
    assert handled["request_id"] == returned
    if sent:
        assert all(sent not in json.dumps(line) for line in lines)


async def test_each_request_gets_its_own_id(client: httpx.AsyncClient, logs: Lines) -> None:
    first = await client.get("/no-such-path")
    second = await client.get("/no-such-path")

    assert first.headers["X-Request-ID"] != second.headers["X-Request-ID"]
    assert [line["request_id"] for line in request_lines(logs())] == [
        first.headers["X-Request-ID"],
        second.headers["X-Request-ID"],
    ]


async def test_the_first_of_several_headers_is_used(client: httpx.AsyncClient, logs: Lines) -> None:
    response = await client.get(
        "/no-such-path", headers=[("X-Request-ID", "first"), ("X-Request-ID", "second")]
    )

    assert response.headers.get_list("X-Request-ID") == ["first"]
    [handled] = request_lines(logs())
    assert handled["request_id"] == "first"


async def test_the_request_line_has_method_path_status_and_duration_but_no_query(
    client: httpx.AsyncClient,
    logs: Lines,
    output: io.StringIO,
    capsys: pytest.CaptureFixture[str],
) -> None:
    response = await client.get("/no-such-path?q=secret")

    assert response.status_code == 404
    returned = response.headers["X-Request-ID"]
    [handled] = request_lines(logs())
    duration = handled.pop("duration_ms")
    handled.pop("timestamp")
    assert handled == {
        "level": "INFO",
        "logger": REQUEST_LOGGER,
        "event": "Request handled",
        "request_id": returned,
        "method": "GET",
        "path": "/no-such-path",
        "status": 404,
    }
    assert isinstance(duration, int | float)
    assert duration >= 0
    captured = capsys.readouterr()
    assert "secret" not in output.getvalue() + captured.out + captured.err


@pytest.mark.parametrize(
    ("method", "path", "status"),
    [("GET", "/no-such-path", 404), ("POST", "/openapi.json", 405)],
)
async def test_error_responses_carry_the_id(
    client: httpx.AsyncClient, logs: Lines, method: str, path: str, status: int
) -> None:
    response = await client.request(method, path)

    assert response.status_code == status
    [handled] = request_lines(logs())
    assert response.headers["X-Request-ID"] == handled["request_id"]
    assert handled["status"] == status


async def test_an_unhandled_error_still_gets_the_id_and_a_request_line(
    app: FastAPI, logs: Lines, raise_route: str
) -> None:
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(raise_route)

    assert response.status_code == 500
    [handled] = request_lines(logs())
    assert response.headers["X-Request-ID"] == handled["request_id"]
    assert handled["status"] == 500


async def test_the_path_goes_through_the_redaction_patterns(
    client: httpx.AsyncClient, logs: Lines
) -> None:
    await client.get("/no-such-path/jane.doe@neviswealth.com")

    lines = logs()
    [handled] = request_lines(lines)
    assert handled["path"] == "/no-such-path/j***@neviswealth.com"
    assert all("jane.doe" not in json.dumps(line) for line in lines)
