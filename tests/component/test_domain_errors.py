from collections.abc import Callable
from typing import NoReturn

import httpx
import pytest
from fastapi import FastAPI
from opensearchpy import ConnectionError as OpenSearchConnectionError
from opensearchpy import RequestError, SerializationError

from app.api.errors import PROBLEM_JSON
from app.services.errors import (
    Conflict,
    DependencyError,
    DependencyFailed,
    DependencyTimeout,
    DependencyUnavailable,
    NotFound,
    WriteOutcomeUnknown,
)
from tests.component.conftest import Lines

pytestmark = pytest.mark.usefixtures("isolated_logging")

ERRORS: dict[str, Callable[[], Exception]] = {
    "not-found": lambda: NotFound("Client not found"),
    "conflict": lambda: Conflict("A client with this email already exists"),
    "unavailable": lambda: DependencyUnavailable("opensearch"),
    "outcome-unknown": lambda: WriteOutcomeUnknown("opensearch"),
    "timeout": lambda: DependencyTimeout("ollama"),
    "failed": lambda: DependencyFailed("ollama"),
    "base": lambda: DependencyError("opensearch"),
}
CAUSE = "Cannot connect to host opensearch.internal:9200 for jane.doe@neviswealth.com"
REASON = "model 'llama' not found for jane.doe@neviswealth.com"
CLIENT_ID = "6f1c2a9e-0b7d-4c55-9a1e-3d2f8b7c4e10"
MARKER = "DOCUMENT-TEXT-MARKER-4417"
UNAVAILABLE = (503, "Service Unavailable", "A dependency is unavailable")
COLLIDING = {
    "name": "Jane Doe",
    "message": "x",
    "request_id": "x",
    "event": "x",
    "dependency": "x",
    "status": 1,
    "email": "jane.doe@neviswealth.com",
}


def connection_error() -> OpenSearchConnectionError:
    return OpenSearchConnectionError("N/A", CAUSE, OSError("refused"))


PREVIEW = {"reason": "Preview of field value: SECRET"}
QUOTED = {"error": {**PREVIEW, "root_cause": [PREVIEW]}}
QUOTING: dict[str, tuple[RequestError, str]] = {
    "text": (
        RequestError(400, "mapper_parsing_exception", QUOTED),
        "RequestError: 400 mapper_parsing_exception",
    ),
    "long": (RequestError(400, "x" * 150, QUOTED), f"RequestError: 400 {'x' * 100}"),
    "object": (RequestError(400, QUOTED, QUOTED), "RequestError: 400 None"),
}


def unavailable() -> NoReturn:
    raise DependencyUnavailable("opensearch")


@pytest.fixture(autouse=True)
def routes(app: FastAPI) -> None:
    async def caused() -> None:
        try:
            raise connection_error()
        except OpenSearchConnectionError as error:
            raise DependencyUnavailable("opensearch") from error

    async def context() -> None:
        try:
            raise connection_error()
        except OpenSearchConnectionError:
            unavailable()

    async def chained() -> None:
        try:
            raise ValueError("handled")
        except ValueError:
            raise DependencyUnavailable("opensearch") from connection_error()

    async def reasoned() -> None:
        fields = {"client_id": CLIENT_ID, "email": "jane.doe@neviswealth.com"}
        raise DependencyFailed("ollama", reason=REASON, fields=fields)

    async def colliding() -> None:
        raise DependencyUnavailable("opensearch", fields=COLLIDING)

    async def quoting(kind: str) -> None:
        try:
            raise QUOTING[kind][0]
        except RequestError as error:
            raise DependencyUnavailable("opensearch") from error

    async def other() -> None:
        raise DependencyUnavailable("opensearch") from SerializationError(
            f"Unable to serialize {{'content': '{MARKER}'}}"
        )

    async def domain(name: str) -> None:
        raise ERRORS[name]()

    app.add_api_route("/test/domain/caused", caused)
    app.add_api_route("/test/domain/context", context)
    app.add_api_route("/test/domain/chained", chained)
    app.add_api_route("/test/domain/reasoned", reasoned)
    app.add_api_route("/test/domain/colliding", colliding)
    app.add_api_route("/test/domain/quoting/{kind}", quoting)
    app.add_api_route("/test/domain/other", other)
    app.add_api_route("/test/domain/{name}", domain)


def assert_problem(response: httpx.Response, status: int, title: str, detail: str) -> None:
    assert response.status_code == status
    assert response.headers["content-type"] == PROBLEM_JSON
    assert response.json() == {
        "type": "about:blank",
        "title": title,
        "status": status,
        "detail": detail,
    }
    assert response.headers["X-Request-ID"]


@pytest.mark.parametrize(
    ("name", "status", "title", "detail", "dependency"),
    [
        ("not-found", 404, "Not Found", "Client not found", None),
        ("conflict", 409, "Conflict", "A client with this email already exists", None),
        ("unavailable", *UNAVAILABLE, "opensearch"),
        ("outcome-unknown", *UNAVAILABLE, "opensearch"),
        ("timeout", 504, "Gateway Timeout", "A dependency timed out", "ollama"),
        ("failed", 502, "Bad Gateway", "A dependency failed", "ollama"),
        ("base", *UNAVAILABLE, "opensearch"),
    ],
)
async def test_each_domain_error_becomes_its_problem(
    client: httpx.AsyncClient,
    logs: Lines,
    name: str,
    status: int,
    title: str,
    detail: str,
    dependency: str | None,
) -> None:
    response = await client.get(f"/test/domain/{name}")

    assert_problem(response, status, title, detail)
    lines = logs()
    errors = [line for line in lines if line["level"] == "ERROR"]
    assert not [line for line in lines if line["event"] == "Unhandled error"]
    if dependency is None:
        assert errors == []
        return
    [error] = errors
    assert error["logger"] == "app.api.errors"
    assert error["event"] == "Dependency error"
    assert error["dependency"] == dependency
    assert error["status"] == status
    assert error["cause"] is None
    assert error["request_id"] == response.headers["X-Request-ID"]


async def test_a_dependency_error_keeps_its_cause_out_of_the_body(
    client: httpx.AsyncClient, logs: Lines
) -> None:
    response = await client.get("/test/domain/caused")

    assert_problem(response, *UNAVAILABLE)
    for text in ("opensearch", "9200", "jane", "neviswealth", "ConnectionError", "refused"):
        assert text not in response.text
    lines = logs()
    [error] = [line for line in lines if line["level"] == "ERROR"]
    assert error["event"] == "Dependency error"
    assert error["cause"].startswith("ConnectionError:")
    assert "opensearch.internal:9200" in error["cause"]
    assert "j***@neviswealth.com" in error["cause"]
    assert "jane.doe" not in error["cause"]
    [handled] = [line for line in lines if line["event"] == "Request handled"]
    assert lines.index(handled) > lines.index(error)
    assert handled["status"] == 503


async def test_a_cause_raised_without_from_is_still_logged(
    client: httpx.AsyncClient, logs: Lines
) -> None:
    response = await client.get("/test/domain/context")

    assert_problem(response, *UNAVAILABLE)
    [error] = [line for line in logs() if line["level"] == "ERROR"]
    assert "opensearch.internal:9200" in error["cause"]
    assert "j***@neviswealth.com" in error["cause"]
    assert "jane.doe" not in error["cause"]


async def test_the_logged_cause_is_the_one_raised_from_not_the_one_handled(
    client: httpx.AsyncClient, logs: Lines
) -> None:
    response = await client.get("/test/domain/chained")

    assert_problem(response, *UNAVAILABLE)
    [error] = [line for line in logs() if line["level"] == "ERROR"]
    assert error["cause"].startswith("ConnectionError:")
    assert "handled" not in error["cause"]
    assert "j***@neviswealth.com" in error["cause"]
    assert "jane.doe" not in error["cause"]


async def test_a_reason_and_log_fields_are_logged_redacted_and_kept_out_of_the_body(
    client: httpx.AsyncClient, logs: Lines
) -> None:
    response = await client.get("/test/domain/reasoned")

    assert_problem(response, 502, "Bad Gateway", "A dependency failed")
    for text in ("llama", "not found", "jane", "neviswealth", CLIENT_ID):
        assert text not in response.text
    [error] = [line for line in logs() if line["level"] == "ERROR"]
    assert error["event"] == "Dependency error"
    assert error["reason"] == "model 'llama' not found for j***@neviswealth.com"
    assert error["context"] == {"client_id": CLIENT_ID, "email": "j***@neviswealth.com"}
    assert "client_id" not in error
    assert "email" not in error
    assert error["cause"] is None


async def test_log_fields_cannot_replace_the_line_s_own_keys(
    client: httpx.AsyncClient, logs: Lines
) -> None:
    response = await client.get("/test/domain/colliding")

    assert_problem(response, *UNAVAILABLE)
    lines = logs()
    assert not [line for line in lines if line["event"] == "Unhandled error"]
    [error] = [line for line in lines if line["level"] == "ERROR"]
    assert error["event"] == "Dependency error"
    assert error["request_id"] == response.headers["X-Request-ID"]
    assert error["dependency"] == "opensearch"
    assert error["status"] == 503
    assert error["context"] == {**COLLIDING, "email": "j***@neviswealth.com"}


@pytest.mark.parametrize("kind", QUOTING)
async def test_an_opensearch_cause_is_logged_without_its_reason_text(
    client: httpx.AsyncClient, logs: Lines, kind: str
) -> None:
    response = await client.get(f"/test/domain/quoting/{kind}")

    assert_problem(response, *UNAVAILABLE)
    lines = logs()
    assert not [line for line in lines if "SECRET" in str(line)]
    [error] = [line for line in lines if line["level"] == "ERROR"]
    assert error["cause"] == QUOTING[kind][1]


async def test_any_other_cause_is_logged_by_its_type_name_alone(
    client: httpx.AsyncClient, logs: Lines
) -> None:
    response = await client.get("/test/domain/other")

    assert_problem(response, *UNAVAILABLE)
    lines = logs()
    assert not [line for line in lines if MARKER in str(line)]
    [error] = [line for line in lines if line["level"] == "ERROR"]
    assert error["cause"] == "SerializationError"
