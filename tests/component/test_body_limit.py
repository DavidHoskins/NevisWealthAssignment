from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

from app.api.errors import PROBLEM_JSON
from app.config import Settings
from app.main import create_app
from tests.component.conftest import Lines
from tests.conftest import TEST_API_KEYS as KEYS

pytestmark = pytest.mark.usefixtures("isolated_logging")

LIMIT = 4096
CONTENT_CAP = 100
JSON = {"Content-Type": "application/json"}
KEY = {"X-API-Key": KEYS[0]}
MODES = ["content-length", "chunked"]


class Payload(BaseModel):
    name: str


@pytest.fixture
def settings(environment: None, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("API_KEYS", ",".join(KEYS))
    monkeypatch.setenv("REQUEST_BODY_MAX_BYTES", str(LIMIT))
    monkeypatch.setenv("DOCUMENT_CONTENT_MAX_CHARS", str(CONTENT_CAP))
    return Settings()


@pytest.fixture
def ran() -> list[str]:
    return []


@pytest.fixture
def app(settings: Settings, ran: list[str]) -> FastAPI:
    router = APIRouter()

    @router.post("/test/business-body")
    async def business_body(payload: Payload) -> dict[str, str]:
        ran.append("body")
        return {}

    @router.get("/test/business")
    async def business() -> dict[str, str]:
        ran.append("business")
        return {}

    return create_app(settings, routers=(router,))


def body_of(size: int) -> bytes:
    body = b'{"name": "' + b"x" * (size - 12) + b'"}'
    assert len(body) == size
    return body


def malformed_body_of(size: int) -> bytes:
    body = b'{"name": ' + b" " * (size - 9)
    assert len(body) == size
    return body


async def chunks(body: bytes) -> AsyncIterator[bytes]:
    for start in range(0, len(body), 100):
        yield body[start : start + 100]


async def send(
    client: httpx.AsyncClient,
    method: str,
    path: str,
    body: bytes,
    mode: str,
    headers: dict[str, str],
) -> httpx.Response:
    content: bytes | AsyncIterator[bytes] = body if mode == "content-length" else chunks(body)
    response = await client.request(method, path, content=content, headers=headers)
    if mode == "chunked":
        assert "content-length" not in response.request.headers
        assert response.request.headers["transfer-encoding"] == "chunked"
    else:
        assert response.request.headers["content-length"] == str(len(body))
    return response


def assert_too_large(response: httpx.Response) -> None:
    assert response.status_code == 413
    assert response.headers["content-type"] == PROBLEM_JSON
    assert response.json() == {
        "type": "about:blank",
        "title": "Content Too Large",
        "status": 413,
        "detail": "Content Too Large",
    }
    assert response.headers["X-Request-ID"]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("key", [{}, KEY], ids=["no-key", "key"])
async def test_a_body_over_the_limit_returns_413_and_the_route_never_runs(
    client: httpx.AsyncClient, ran: list[str], mode: str, key: dict[str, str]
) -> None:
    response = await send(
        client, "POST", "/test/business-body", body_of(LIMIT + 1), mode, JSON | key
    )

    assert_too_large(response)
    assert ran == []


@pytest.mark.parametrize("mode", MODES)
async def test_a_body_at_the_limit_is_accepted(
    client: httpx.AsyncClient, ran: list[str], mode: str
) -> None:
    response = await send(client, "POST", "/test/business-body", body_of(LIMIT), mode, JSON | KEY)

    assert response.status_code == 200
    assert ran == ["body"]


@pytest.mark.parametrize("mode", MODES)
async def test_a_body_at_the_limit_without_a_key_still_gets_401(
    client: httpx.AsyncClient, ran: list[str], mode: str
) -> None:
    response = await send(client, "POST", "/test/business-body", body_of(LIMIT), mode, JSON)

    assert response.status_code == 401
    assert ran == []


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize(
    ("body", "content_type"),
    [(body_of(LIMIT + 1), "text/plain"), (malformed_body_of(LIMIT + 1), "application/json")],
    ids=["text-plain", "malformed-json"],
)
async def test_the_413_comes_before_415_and_400(
    client: httpx.AsyncClient, mode: str, body: bytes, content_type: str
) -> None:
    headers = {"Content-Type": content_type} | KEY

    response = await send(client, "POST", "/test/business-body", body, mode, headers)

    assert_too_large(response)


@pytest.mark.parametrize(
    ("method", "path", "headers"),
    [("GET", "/test/business", JSON | KEY), ("POST", "/no-such-path", JSON)],
    ids=["route-without-a-body", "unknown-path"],
)
async def test_a_declared_length_over_the_limit_is_refused_before_routing(
    client: httpx.AsyncClient, ran: list[str], method: str, path: str, headers: dict[str, str]
) -> None:
    response = await send(client, method, path, body_of(LIMIT + 1), "content-length", headers)

    assert_too_large(response)
    assert ran == []


@pytest.mark.parametrize("mode", MODES)
async def test_the_413_is_on_the_request_line(
    client: httpx.AsyncClient, logs: Lines, mode: str
) -> None:
    response = await send(client, "POST", "/test/business-body", body_of(LIMIT + 1), mode, JSON)

    [line] = [line for line in logs() if line["event"] == "Request handled"]
    assert line["status"] == 413
    assert line["request_id"] == response.headers["X-Request-ID"]


async def test_the_openapi_schema_documents_the_413_on_operations_with_a_body(
    client: httpx.AsyncClient,
) -> None:
    paths = (await client.get("/openapi.json")).json()["paths"]

    assert paths["/test/business-body"]["post"]["responses"]["413"]["content"] == {
        PROBLEM_JSON: {"schema": {"$ref": "#/components/schemas/Problem"}}
    }
    assert "413" not in paths["/test/business"]["get"]["responses"]
