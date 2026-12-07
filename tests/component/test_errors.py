from typing import Any

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr

from tests.component.conftest import Lines

pytestmark = pytest.mark.usefixtures("isolated_logging")

PROBLEM_JSON = "application/problem+json"
VALID_BODY = b'{"email": "jane.doe@neviswealth.com", "name": "Jane Roe"}'


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    name: str


@pytest.fixture(autouse=True)
def routes(app: FastAPI) -> None:
    async def body(payload: Payload) -> dict[str, str]:
        return {}

    async def query(n: int) -> dict[str, int]:
        return {"n": n}

    async def http_error() -> None:
        raise HTTPException(
            401, "Missing or invalid API key", headers={"WWW-Authenticate": "ApiKey"}
        )

    async def fail() -> None:
        raise RuntimeError("boom jane.doe@neviswealth.com")

    app.add_api_route("/test/body", body, methods=["POST"])
    app.add_api_route("/test/query", query)
    app.add_api_route("/test/http-error", http_error)
    app.add_api_route("/test/raise", fail)


def assert_problem(
    response: httpx.Response, status: int, title: str, detail: str
) -> list[dict[str, Any]]:
    assert response.status_code == status
    assert response.headers["content-type"] == PROBLEM_JSON
    body = response.json()
    errors: list[dict[str, Any]] = body.pop("errors") if status == 422 else []
    assert body == {"type": "about:blank", "title": title, "status": status, "detail": detail}
    assert response.headers["X-Request-ID"]
    return errors


def post_body(content: bytes, content_type: str | None = None) -> dict[str, Any]:
    headers = {} if content_type is None else {"Content-Type": content_type}
    return {"content": content, "headers": headers}


@pytest.mark.parametrize("content", [b'{"email": ', b"not json", b"\xff\xfe"])
async def test_malformed_json_returns_400(client: httpx.AsyncClient, content: bytes) -> None:
    response = await client.post("/test/body", **post_body(content, "application/json"))

    assert_problem(response, 400, "Bad Request", "The request body is not valid JSON")


@pytest.mark.parametrize(
    ("content", "content_type"),
    [
        (VALID_BODY, "text/plain"),
        (VALID_BODY, "application/x-www-form-urlencoded"),
        (VALID_BODY, "application/xml"),
        (VALID_BODY, None),
        (b"", None),
        (b'{"email": "jane.doe@', "text/plain"),
    ],
)
async def test_a_body_that_is_not_json_returns_415(
    client: httpx.AsyncClient, content: bytes, content_type: str | None
) -> None:
    response = await client.post("/test/body", **post_body(content, content_type))

    assert_problem(response, 415, "Unsupported Media Type", "Content-Type must be application/json")
    assert "jane.doe" not in response.text


@pytest.mark.parametrize(
    "content_type",
    ["application/json; charset=utf-8", "Application/JSON", "application/merge-patch+json"],
)
async def test_json_media_types_are_accepted(client: httpx.AsyncClient, content_type: str) -> None:
    response = await client.post("/test/body", **post_body(VALID_BODY, content_type))

    assert response.status_code == 200


async def test_a_validation_failure_returns_422_with_loc_and_msg_only(
    client: httpx.AsyncClient,
) -> None:
    response = await client.post(
        "/test/body", json={"email": "not-an-email", "name": 1, "emial": "x"}
    )

    errors = assert_problem(response, 422, "Unprocessable Content", "The request is not valid")
    assert all(set(error) == {"loc", "msg"} for error in errors)
    assert all(error["loc"] and error["msg"] for error in errors)
    assert [error["loc"] for error in errors] == [
        ["body", "email"],
        ["body", "name"],
        ["body", "emial"],
    ]


async def test_an_empty_json_body_returns_422(client: httpx.AsyncClient) -> None:
    response = await client.post("/test/body", **post_body(b"", "application/json"))

    errors = assert_problem(response, 422, "Unprocessable Content", "The request is not valid")
    assert [error["loc"] for error in errors] == [["body"]]


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "jane.doe@neviswealth.com", "name": ["Jane Roe"]},
        {"email": "jane.doe@neviswealth", "name": "Jane Roe"},
        {"email": "j@x.io", "name": "Jane Roe", "note": "jane.doe@neviswealth.com"},
    ],
)
async def test_a_422_never_echoes_submitted_values(
    client: httpx.AsyncClient, payload: dict[str, Any]
) -> None:
    response = await client.post("/test/body", json=payload)

    assert_problem(response, 422, "Unprocessable Content", "The request is not valid")
    assert "jane.doe" not in response.text
    assert "Jane Roe" not in response.text


async def test_a_query_validation_failure_returns_422(client: httpx.AsyncClient) -> None:
    response = await client.get("/test/query?n=abc")

    errors = assert_problem(response, 422, "Unprocessable Content", "The request is not valid")
    assert [error["loc"] for error in errors] == [["query", "n"]]


async def test_an_unknown_path_returns_404(client: httpx.AsyncClient) -> None:
    response = await client.get("/no-such-path?q=john.doe@neviswealth.com")

    assert_problem(response, 404, "Not Found", "Not Found")
    assert "john" not in response.text


async def test_a_wrong_method_returns_405_with_allow(client: httpx.AsyncClient) -> None:
    response = await client.delete("/test/body")

    assert_problem(response, 405, "Method Not Allowed", "Method Not Allowed")
    assert response.headers["Allow"] == "POST"


async def test_an_http_exception_keeps_its_status_detail_and_headers(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/test/http-error")

    assert_problem(response, 401, "Unauthorized", "Missing or invalid API key")
    assert response.headers["WWW-Authenticate"] == "ApiKey"


async def test_an_unhandled_error_returns_a_generic_500(client: httpx.AsyncClient) -> None:
    response = await client.get("/test/raise")

    assert_problem(response, 500, "Internal Server Error", "An unexpected error occurred")
    for text in ("boom", "RuntimeError", "Traceback", "jane"):
        assert text not in response.text


async def test_an_unhandled_error_is_logged_once_with_the_request_id(
    client: httpx.AsyncClient, logs: Lines
) -> None:
    response = await client.get("/test/raise")

    lines = logs()
    [error] = [line for line in lines if line["level"] == "ERROR"]
    assert error["logger"] == "app.api.middleware"
    assert error["event"] == "Unhandled error"
    assert error["request_id"] == response.headers["X-Request-ID"]
    assert "Traceback" in error["exception"]
    assert "RuntimeError: boom" in error["exception"]
    assert "j***@neviswealth.com" in error["exception"]
    assert "jane.doe" not in error["exception"]
    [handled] = [line for line in lines if line["event"] == "Request handled"]
    assert lines.index(handled) > lines.index(error)
    assert handled["status"] == 500


async def test_the_openapi_schema_documents_the_problem_responses(
    client: httpx.AsyncClient,
) -> None:
    document = (await client.get("/openapi.json")).json()

    body_responses = document["paths"]["/test/body"]["post"]["responses"]
    query_responses = document["paths"]["/test/query"]["get"]["responses"]
    assert {"400", "415", "422"} <= set(body_responses)
    assert "422" in query_responses
    assert not {"400", "415"} & set(query_responses)
    expected = [
        (body_responses["400"], "Problem"),
        (body_responses["415"], "Problem"),
        (body_responses["422"], "ValidationProblem"),
        (query_responses["422"], "ValidationProblem"),
    ]
    for response, model in expected:
        assert list(response["content"]) == [PROBLEM_JSON]
        assert response["content"][PROBLEM_JSON]["schema"] == {
            "$ref": f"#/components/schemas/{model}"
        }
    schemas = document["components"]["schemas"]
    assert {"Problem", "ValidationProblem", "FieldError"} <= set(schemas)
    assert not {"HTTPValidationError", "ValidationError"} & set(schemas)
    assert set(schemas["FieldError"]["properties"]) == {"loc", "msg"}
    assert (await client.get("/openapi.json")).json() == document
