import logging
from collections.abc import Callable, Coroutine, Mapping
from http import HTTPStatus
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from opensearchpy import TransportError
from pydantic import BaseModel
from pydantic.json_schema import models_json_schema
from starlette.exceptions import HTTPException

from app.services.errors import (
    Conflict,
    DependencyError,
    DependencyFailed,
    DependencyTimeout,
    DependencyUnavailable,
    NotFound,
)

PROBLEM_JSON = "application/problem+json"
TITLES = {413: "Content Too Large", 422: "Unprocessable Content"}
Handler = Callable[[Request, Any], Coroutine[Any, Any, Response]]
logger = logging.getLogger(__name__)


class Problem(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: str


class FieldError(BaseModel):
    loc: list[str | int]
    msg: str


class ValidationProblem(Problem):
    errors: list[FieldError]


def problem_response(
    status: int, detail: str, headers: Mapping[str, str] | None = None, **extensions: Any
) -> JSONResponse:
    title = TITLES.get(status, HTTPStatus(status).phrase)
    body = Problem(title=title, status=status, detail=detail).model_dump() | extensions
    return JSONResponse(body, status_code=status, headers=headers, media_type=PROBLEM_JSON)


def is_json(content_type: str | None) -> bool:
    media_type = (content_type or "").split(";")[0].strip().lower()
    return media_type == "application/json" or (
        media_type.startswith("application/") and media_type.endswith("+json")
    )


async def http_error(request: Request, exc: HTTPException) -> Response:
    return problem_response(exc.status_code, str(exc.detail), exc.headers)


async def validation_error(request: Request, exc: RequestValidationError) -> Response:
    errors = exc.errors()
    if any(error["loc"][:1] == ("body",) for error in errors) and not is_json(
        request.headers.get("content-type")
    ):
        return problem_response(415, "Content-Type must be application/json")
    if any(error["type"] == "json_invalid" for error in errors):
        return problem_response(400, "The request body is not valid JSON")
    return problem_response(
        422,
        "The request is not valid",
        errors=[{"loc": list(error["loc"]), "msg": error["msg"]} for error in errors],
    )


async def server_error(request: Request, exc: Exception) -> Response:
    return problem_response(500, "An unexpected error occurred")


def refusal(status: int) -> Handler:
    async def handle(request: Request, exc: NotFound | Conflict) -> Response:
        return problem_response(status, exc.detail)

    return handle


def describe(cause: BaseException) -> str:
    if isinstance(cause, TransportError):
        error = cause.error[:100] if isinstance(cause.error, str) else None
        return f"{type(cause).__name__}: {cause.status_code} {error}"
    return f"{type(cause).__name__}: {cause}"


def dependency_error(status: int, detail: str) -> Handler:
    async def handle(request: Request, exc: DependencyError) -> Response:
        cause = exc.__cause__ or exc.__context__
        logger.error(
            "Dependency error",
            extra={
                "dependency": exc.dependency,
                "status": status,
                "cause": None if cause is None else describe(cause),
                "reason": exc.reason,
                "context": exc.fields,
            },
        )
        return problem_response(status, detail)

    return handle


dependency_unavailable = dependency_error(503, "A dependency is unavailable")

ERROR_HANDLERS: dict[int | type[Exception], Handler] = {
    HTTPException: http_error,
    RequestValidationError: validation_error,
    NotFound: refusal(404),
    Conflict: refusal(409),
    DependencyUnavailable: dependency_unavailable,
    DependencyTimeout: dependency_error(504, "A dependency timed out"),
    DependencyFailed: dependency_error(502, "A dependency failed"),
    DependencyError: dependency_unavailable,
    Exception: server_error,
}


def document_problems(schema: dict[str, Any]) -> dict[str, Any]:
    _, definitions = models_json_schema(
        [(Problem, "serialization"), (ValidationProblem, "serialization")],
        ref_template="#/components/schemas/{model}",
    )
    schemas = schema.setdefault("components", {}).setdefault("schemas", {})
    schemas.pop("HTTPValidationError", None)
    schemas.pop("ValidationError", None)
    schemas.update(definitions["$defs"])
    for path in schema.get("paths", {}).values():
        for operation in path.values():
            responses = operation["responses"]
            for code, response in responses.items():
                content = response.get("content", {})
                if code.isdigit() and int(code) >= 400 and "application/json" in content:
                    content[PROBLEM_JSON] = content.pop("application/json")
            if "422" in responses:
                responses["422"] = documented("Validation Error", "ValidationProblem")
            if "requestBody" in operation:
                responses["400"] = documented("Malformed JSON", "Problem")
                responses["413"] = documented("Body larger than REQUEST_BODY_MAX_BYTES", "Problem")
                responses["415"] = documented("Content-Type isn't application/json", "Problem")
            if "security" in operation:
                responses["401"] = documented("Missing or invalid API key", "Problem")
    return schema


def documented(description: str, model: str) -> dict[str, Any]:
    return {
        "description": description,
        "content": {PROBLEM_JSON: {"schema": {"$ref": f"#/components/schemas/{model}"}}},
    }
