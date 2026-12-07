import io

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

BUSINESS = ["/test/business", "/test/business-query", "/test/business-body"]


class Payload(BaseModel):
    name: str


@pytest.fixture
def settings(environment: None, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("API_KEYS", ",".join(KEYS))
    return Settings()


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    router = APIRouter()

    @router.get("/test/business")
    async def business() -> dict[str, str]:
        return {}

    @router.get("/test/business-query")
    async def business_query(n: int) -> dict[str, int]:
        return {"n": n}

    @router.post("/test/business-body")
    async def business_body(payload: Payload) -> dict[str, str]:
        return {}

    app = create_app(settings, routers=(router,))

    @app.get("/test/open")
    async def open_route() -> dict[str, str]:
        return {}

    return app


def assert_unauthorized(response: httpx.Response) -> None:
    assert response.status_code == 401
    assert response.headers["content-type"] == PROBLEM_JSON
    assert response.json() == {
        "type": "about:blank",
        "title": "Unauthorized",
        "status": 401,
        "detail": "Missing or invalid API key",
    }
    assert response.headers["WWW-Authenticate"] == "ApiKey"
    assert response.headers["X-Request-ID"]


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-API-Key": ""},
        {"X-API-Key": "wrong-key"},
        {"X-API-Key": f"{KEYS[0]}x"},
        {"X-API-Key": KEYS[0][:-1]},
        {"X-API-Key": KEYS[0].upper()},
    ],
    ids=["missing", "empty", "wrong", "longer", "shorter", "upper-cased"],
)
async def test_a_missing_empty_or_wrong_key_returns_401(
    client: httpx.AsyncClient, headers: dict[str, str]
) -> None:
    response = await client.get("/test/business", headers=headers)

    assert_unauthorized(response)


@pytest.mark.parametrize(
    "headers",
    [{"X-API-Key": KEYS[0]}, {"X-API-Key": KEYS[1]}, {"x-api-key": KEYS[0]}],
    ids=["first", "second", "lower-case-name"],
)
async def test_either_configured_key_returns_200(
    client: httpx.AsyncClient, headers: dict[str, str]
) -> None:
    response = await client.get("/test/business", headers=headers)

    assert response.status_code == 200


async def test_the_key_is_read_only_from_x_api_key(client: httpx.AsyncClient) -> None:
    in_authorization = await client.get(
        "/test/business", headers={"Authorization": f"ApiKey {KEYS[0]}"}
    )
    in_query = await client.get("/test/business", params={"api_key": KEYS[0]})

    assert_unauthorized(in_authorization)
    assert_unauthorized(in_query)


async def test_a_non_ascii_key_returns_401(client: httpx.AsyncClient) -> None:
    response = await client.get("/test/business", headers={b"X-API-Key": b"k\xe9y"})

    assert_unauthorized(response)


@pytest.mark.parametrize("path", ["/docs", "/openapi.json", "/test/open"])
async def test_open_routes_need_no_key(client: httpx.AsyncClient, path: str) -> None:
    response = await client.get(path)

    assert response.status_code == 200


async def test_without_a_key_validation_waits_for_the_key(client: httpx.AsyncClient) -> None:
    invalid_query = await client.get("/test/business-query", params={"n": "abc"})
    valid_body = await client.post("/test/business-body", json={"name": "x"})
    text_body = await client.post(
        "/test/business-body", content=b"name", headers={"Content-Type": "text/plain"}
    )

    for response in (invalid_query, valid_body, text_body):
        assert_unauthorized(response)


async def test_malformed_json_without_a_key_returns_400(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/test/business-body", content=b'{"name": ', headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "The request body is not valid JSON"


async def test_the_openapi_schema_declares_the_api_key_scheme(client: httpx.AsyncClient) -> None:
    document = (await client.get("/openapi.json")).json()

    assert document["components"]["securitySchemes"] == {
        "ApiKey": {"type": "apiKey", "in": "header", "name": "X-API-Key"}
    }
    paths = document["paths"]
    operations = [operation for path in BUSINESS for operation in paths[path].values()]
    assert len(operations) == 3
    for operation in operations:
        assert operation["security"] == [{"ApiKey": []}]
        assert operation["responses"]["401"]["content"] == {
            PROBLEM_JSON: {"schema": {"$ref": "#/components/schemas/Problem"}}
        }
    open_operation = paths["/test/open"]["get"]
    assert "security" not in open_operation
    assert "401" not in open_operation["responses"]


async def test_the_key_never_appears_in_log_output(
    client: httpx.AsyncClient, logs: Lines, output: io.StringIO
) -> None:
    await client.get("/test/business", headers={"X-API-Key": KEYS[0]})
    await client.get("/test/business", headers={"X-API-Key": "wrong-key-7f3a"})
    await client.get("/test/business", params={"api_key": KEYS[0]})

    text = output.getvalue()
    for secret in (*KEYS, "wrong-key-7f3a"):
        assert secret not in text
    handled = [line for line in logs() if line["event"] == "Request handled"]
    assert [line["status"] for line in handled] == [200, 401, 401]
