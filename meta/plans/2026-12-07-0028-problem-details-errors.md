---
date: "2026-12-07T22:50:00+00:00"
type: plan
skill: create-plan
ticket: "0028"
status: complete
---

# 0028: Problem Details Errors Implementation Plan

## Overview

Add `app/api/errors.py`, whose handlers turn every error into an RFC 9457
`application/problem+json` body:

```json
{"type": "about:blank", "title": "Not Found", "status": 404, "detail": "Not Found"}
```

- **Malformed JSON** → `400`.
- **A body that isn't JSON** → `415`. A body isn't JSON when its
  `Content-Type` is missing or isn't `application/json` or
  `application/*+json`.
- **Validation failure** → `422`, with `errors: [{"loc", "msg"}]` and no
  `input` or `ctx`.
- **Every `HTTPException`**, the router's `404` and `405` (with `Allow`)
  included, keeps its status, detail and headers.
- **An unhandled exception** → `500`, with a generic detail.

The `500`'s exception is logged once, in full, with the request ID. It is
logged by 0027's `RequestIdMiddleware`, which no longer re-raises an
exception once a response has been sent. So uvicorn's `Exception in ASGI
application` line, which had a `null` `request_id`, is no longer written.
The OpenAPI schema documents the `400`, `415` and `422` problem responses.
The README and the design describe the format and the overridden codes.

Under CLAUDE.md rule 3, as amended for `/orchestrate`:

- **Phase 1 is tested first.** The agent writes the failing unit and
  component tests and runs them through `make`, then keeps the output. No
  file under `app/` changes before that run. The agent also runs Phase 3's
  "before" commands in this phase.
- **Phase 2** is the code and the documentation, worked on until
  `make check` passes.
- **Phase 3 is checked by commands.** Component tests can't show two
  things. The first is what the `runtime` image returns on the dev stack.
  The second is what uvicorn itself writes when the app raises. So both
  are checked by commands, before and after the change.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-07-0028-problem-details-errors.md`.

## Current State Analysis

- **`app/main.py`** (0027): `Api(FastAPI)` overrides
  `build_middleware_stack()` to wrap the whole built stack in
  `RequestIdMiddleware`. `create_app` builds `Api(lifespan=lifespan)` and
  installs no exception handlers. The app has no routes of its own, only
  `/openapi.json`, `/docs` and `/docs/oauth2-redirect`.
- **`app/api/middleware.py`** (0027): `RequestIdMiddleware` sets
  `REQUEST_ID` and the response header. In `finally` it logs `Request
  handled` and resets the variable. An exception from the inner app
  propagates. `ServerErrorMiddleware` sends the `500` and re-raises, so
  the exception reaches uvicorn after the variable has been reset.
- **Error bodies today** (probe, below): `404` and `405` are
  `application/json` `{"detail": "..."}`. A `500` is `text/plain`
  `Internal Server Error`. A body error is a `422`, except a body read
  error, which is FastAPI's own `400`. A non-JSON body
  echoes the raw body in `input`; malformed JSON is `json_invalid` and an
  empty body `missing`, and neither echoes anything.
- **Tests:**
  - `tests/component/test_request_id.py` holds the `output` and `logs`
    fixtures (configure logging, read the JSON lines). Its `500` test uses
    `ASGITransport(raise_app_exceptions=False)`, because the exception
    propagates.
  - `tests/unit/test_middleware.py` asserts that an error raised before any
    response propagates.
  - `tests/component/test_app.py::test_unknown_path_returns_404` checks
    only the status.
- **Docs:**
  - Design 5.3 and 5.4 state the codes and the format, and 7.2 the tests.
  - ADR-0001's "Later changes" already records `400` and `415`.
  - The README says nothing about errors yet.
  - Design 6.1 lists `app/api/errors.py` as "problem+json handlers;
    400/415 overrides".

### Key Discoveries

These were probed on 2026-12-07 in the `tools` container with FastAPI
0.165.0, Starlette 1.10.0, uvicorn 0.55.0, pydantic 2.14 and Python 3.12.
The scratch scripts were mounted from the session scratchpad (`s28/`).
Nothing in the repo was changed.

- **FastAPI 0.165 never returns `415`. A wrong `Content-Type` gives a
  `422` that echoes the body.** `fastapi/routing.py`
  (`get_request_handler`) parses the body as JSON only if `Content-Type`
  is `application/json` or `application/*+json`. Parameters such as
  `; charset=utf-8` are allowed. The default `strict_content_type=True`
  means a missing type is not parsed either. Any other body is passed on
  as raw bytes, so a model body fails with `model_attributes_type` at
  `loc ["body"]`. Results seen:
  - `text/plain`, a missing `Content-Type`, or form data, each with a
    valid JSON body → `422`, `"input": "<the raw body>"`
  - `application/merge-patch+json` with a valid body → `200`
  - an empty body → `422` `missing` at `["body"]`, with or without a type
- **Malformed JSON** with `application/json` → `422`, `type`
  `json_invalid`, `loc ["body", <pos>]`. A UTF-16 byte-order mark with no
  content (`\xff\xfe`) gives the same: `json.loads` reads it as UTF-16 and
  finds an empty document. Invalid UTF-8 and other body read errors are
  not `JSONDecodeError`s, so they become FastAPI's own
  `HTTPException(400, "There was an error parsing the body")` (corrected
  in the close-out, review round 3).
- **A validation error echoes values.** `input` holds the submitted value
  (`"jane.doe@@neviswealth.com"`), and `ctx` repeats the reason. The
  `msg` of an email error names the rule, not the address. Eleven invalid
  emails were tried, and no `msg` held the local part or the domain
  (`The part after the @-sign is not valid. It should have a period.`,
  `... invalid characters before the @-sign: SPACE.`). An
  `extra_forbidden` error's `loc` holds the unknown key as the client sent
  it (`["body", "emial"]`).
- **`404` and `405` are Starlette `HTTPException`s** raised inside
  `ExceptionMiddleware`. `405` carries `headers={"Allow": "POST"}`. A
  handler registered for `starlette.exceptions.HTTPException` also catches
  FastAPI's subclass.
- **A handler registered for `Exception` becomes `ServerErrorMiddleware`'s
  handler** (`FastAPI.build_middleware_stack` moves the `500`/`Exception`
  key there). `ServerErrorMiddleware` calls it, sends its response if none
  has started, then always re-raises.
- **Under real uvicorn the re-raise gives an extra line.** With uvicorn
  and 0025-0027's logging, a raising route logged `"logger":
  "uvicorn.error", "event": "Exception in ASGI application\n",
  "request_id": null` with the traceback in `exception`. The exception
  text went through the redaction patterns (`boom j***@neviswealth.com`).
- **A prototype of this plan works under uvicorn.** The handlers below,
  plus a middleware that logs `Unhandled error` and does not re-raise once
  a response has started, gave the results listed below. Every line was
  JSON.
  - `400`, `415` (text/plain, no type, empty body with no type), `422`
    (`loc` and `msg` only), `404`, and `405` with `allow: POST`, all
    `application/problem+json`.
  - `500` `{"type": "about:blank", "title": "Internal Server Error",
    "status": 500, "detail": "An unexpected error occurred"}` with
    `x-request-id`.
  - One `ERROR` line `Unhandled error` from `app.api.middleware`, whose
    `request_id` matched the header and whose `exception` held the
    traceback.
  - No `Exception in ASGI application` line.
- **Handler typing under `mypy --strict`.** Passing a handler typed
  `(Request, HTTPException)` to `add_exception_handler` fails
  (`arg-type`), because Starlette's type wants `(Request, Exception)`.
  `FastAPI(exception_handlers=...)` types the exception as `Any`, so a
  `dict[int | type[Exception], Callable[[Request, Any], Coroutine[Any,
  Any, Response]]]` of precisely typed handlers passes strict mypy. The
  constructor merges it over FastAPI's defaults.
- **Python 3.12's `HTTPStatus(422).phrase` is `Unprocessable Entity`.**
  RFC 9110, and design 5.3, call it `Unprocessable Content`. `415` is
  `Unsupported Media Type`.
- **`app.max_body_size` is `None`**, so FastAPI's body-limit middleware
  sends no `413`.
- **The OpenAPI schema** gives every route that has parameters or a body
  a `422` response with `application/json` and
  `#/components/schemas/HTTPValidationError`, which refers to
  `ValidationError`. A route with no parameters gets no `422`. No `400` or
  `415` is documented. pydantic's `models_json_schema(...,
  ref_template="#/components/schemas/{model}")` gives `Problem`,
  `ValidationProblem` and `FieldError` as component schemas.

## Desired End State

- **`app/api/errors.py`** has:
  - `PROBLEM_JSON`
  - the models `Problem`, `FieldError` and `ValidationProblem` (used for
    the OpenAPI schema)
  - `problem_response(status, detail, headers=None, **extensions)`, the
    one helper every problem body is built with (0029's `401`, 0030's
    `503`, step 3's `404`/`409`/`502`/`503`/`504`)
  - three handlers, and `ERROR_HANDLERS`, which maps
    `HTTPException`, `RequestValidationError` and `Exception` to them
  - `document_problems(schema)`, which rewrites the generated OpenAPI
    schema
- **`app/main.py`**: `create_app` passes `ERROR_HANDLERS` to `Api`. `Api`
  overrides `openapi()` to run `document_problems` once, on the generated
  schema.
- **`app/api/middleware.py`**: an exception that reaches the middleware
  after a response has started is logged at `ERROR` as `Unhandled error`,
  with the traceback and the request ID, and is not re-raised. An
  exception raised before any response still propagates, as before.
- **Every error body** is problem+json with the four members, plus
  `errors` on a `422`. No body holds a submitted value, exception text or
  a traceback.
- **The OpenAPI schema**:
  - A route with a JSON body documents `400`, `415` and `422`.
  - A route with only parameters documents `422`.
  - All three are `application/problem+json`, with `Problem` or
    `ValidationProblem`.
  - `HTTPValidationError` and `ValidationError` are gone.
- **The README** has an "Errors" section. **Design** 5.3, 5.4 and 6.5
  record the rules chosen here.
- **Checks pass:** `make check` (coverage at least 90%; 100% today). On
  the dev stack, `GET /no-such-path?q=…` returns a problem+json `404` with
  `X-Request-ID`. Under real uvicorn, a raising route writes one `Unhandled
  error` line with the ID and no `Exception in ASGI application` line.

## What We're NOT Doing

- **No app routes.** The test routes live in the tests (ticket drafting
  note).
- **No `409` or `502`/`503`/`504`.** Later tickets raise them, through
  `problem_response` or an `HTTPException` (ticket technical note).
- **No `401`.** That is 0029. One point for 0029: FastAPI reads and
  decodes the body before it resolves dependencies. So malformed JSON sent
  without a key gets `400`, not `401`. A non-JSON body without a key gets
  `401`, because the body is only validated after the dependencies run.
  0029 decides whether that order matters.
- **`type` stays `about:blank`.** There are no per-error type URIs and no
  `instance` member.
- **`msg` is not scrubbed and `loc` is not rewritten.** pydantic's
  messages name the rule, not the value (Key Discoveries). Step 3's own
  validators must keep it that way: a `ValueError` text must not hold the
  value. An unknown key is echoed in `loc` as the client sent it, so a
  typo like `emial` can be found. That is the caller's own key, sent back
  to the caller.
- **No `413` handling.** `max_body_size` is unset, so FastAPI sends no
  `413` (Key Discoveries).
- **`application/*+json` is not refused.** FastAPI parses it as JSON, so
  it is accepted. Refusing it would need a check before validation, for a
  media type no client of this API sends.
- **`/docs` and `/openapi.json`** are not changed, beyond the rewritten
  error responses.
- **No change to how 0026 redacts exception text.** The `500`'s traceback
  goes through the patterns like any other.
- **No integration tests.** Phase 3 covers the real process.

## Implementation Approach

`app/api/errors.py` (new):

```python
from collections.abc import Callable, Coroutine, Mapping
from http import HTTPStatus
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from pydantic.json_schema import models_json_schema
from starlette.exceptions import HTTPException

PROBLEM_JSON = "application/problem+json"
TITLES = {422: "Unprocessable Content"}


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


ERROR_HANDLERS: dict[
    int | type[Exception], Callable[[Request, Any], Coroutine[Any, Any, Response]]
] = {
    HTTPException: http_error,
    RequestValidationError: validation_error,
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
            if "422" in responses:
                responses["422"] = documented("Validation Error", "ValidationProblem")
            if "requestBody" in operation:
                responses["400"] = documented("Malformed JSON", "Problem")
                responses["415"] = documented("Content-Type isn't application/json", "Problem")
    return schema


def documented(description: str, model: str) -> dict[str, Any]:
    return {
        "description": description,
        "content": {PROBLEM_JSON: {"schema": {"$ref": f"#/components/schemas/{model}"}}},
    }
```

`app/main.py`:

```python
class Api(FastAPI):
    def build_middleware_stack(self) -> ASGIApp:
        return RequestIdMiddleware(super().build_middleware_stack())

    def openapi(self) -> dict[str, Any]:
        if self.openapi_schema is None:
            self.openapi_schema = document_problems(super().openapi())
        return self.openapi_schema
```

`create_app` builds `Api(lifespan=lifespan, exception_handlers=ERROR_HANDLERS)`.

`app/api/middleware.py`: in `RequestIdMiddleware.__call__`, the `try`
around the inner app gains:

```python
        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            if status is None:
                raise
            logger.exception("Unhandled error")
        finally:
            ...
```

Routine decisions in these sketches:

- **A body that isn't JSON is detected in the validation handler,** not
  by a check that runs first. A route with a JSON body that FastAPI didn't
  parse always fails validation at `loc ["body", ...]` (raw bytes, or
  `missing`). So `415` is returned when the request has a body error and
  its `Content-Type` isn't JSON by FastAPI's own rule. This needs nothing
  on each route, and step 3's routers (`APIRouter`, `include_router`) are
  covered without a custom route class. A query or path error on a `GET`
  with no `Content-Type` stays `422`. `415` is checked before `400` and
  `422`.
- **A missing `Content-Type` is `415`,** an empty body included. The
  route wants JSON, and the request didn't say it sent JSON. With
  `application/json` and an empty body, the result is `422`, `missing` at
  `["body"]`.
- **The `400` and `415` bodies carry no `errors`.** The JSON decode
  position is not returned.
- **Texts.** The titles are `HTTPStatus` phrases, except `422`, which is
  `Unprocessable Content` (RFC 9110, design 5.3). The details are:
  - `400`: `The request body is not valid JSON`
  - `415`: `Content-Type must be application/json`
  - `422`: `The request is not valid`
  - `500`: `An unexpected error occurred`
  - `HTTPException`: its own detail (`Not Found`, `Method Not Allowed`)
- **`HTTPException` detail and headers pass through.** `str(exc.detail)`,
  so the body's `detail` is always a string. `exc.headers` covers `405`'s
  `Allow` and, later, `401`'s `WWW-Authenticate`.
- **The middleware logs the `500`, not the handler,** and stops the
  re-raise once a response has started:
  - It is the layer the exception leaves the app from, and `REQUEST_ID`
    is still set there.
  - It is the one place that both logs the exception and stops the
    duplicate. A handler that logged would still leave uvicorn's
    `null`-ID line.
  - If nothing was sent (`status` is `None`, for example a handler that
    raised), the exception still propagates, so the server sends its own
    `500` and logs it.
  - An exception after a `200` started (a failed stream) is logged the
    same way. uvicorn then writes `ASGI callable returned without
    completing response` and closes the connection.
  - Event `Unhandled error`, logger `app.api.middleware`, level `ERROR`,
    traceback in `exception`. It is logged before `Request handled`.
- **The handlers are passed to the constructor** (`ERROR_HANDLERS`), not
  through `add_exception_handler`, so they type-check strictly (Key
  Discoveries).
- **The OpenAPI rewrite runs once,** in `Api.openapi()`, on FastAPI's
  cached schema. Every route is covered, those from included routers too.
  `type` is not required in the serialization schema, because it has a
  default. It is always present in bodies.
- **The `output` and `logs` fixtures move** from `test_request_id.py` to
  `tests/component/conftest.py`, with the `Lines` alias. `logs` requests
  `isolated_logging` itself. `test_request_id.py` imports `Lines` and is
  otherwise unchanged. (In the end its `request_lines` helper also changed;
  see the validation record's Phase 2 deviation. Review round 1 moved its
  `500` test to the shared `client` fixture; see "Review round 1 fixes".)

The sketches fix the behaviour. Names, wording and code may change if the
tests stay as planned.

## Phase 1: Failing tests (test first)

### Overview

Write the tests below. Then run them through `make` and keep the output,
before any change under `app/` (`git status --porcelain app/` empty).
Also run Phase 3's "before" commands.

### Changes Required

#### 1. Fixtures: `tests/component/conftest.py`, `tests/component/test_request_id.py`

Move the `output` and `logs` fixtures and `Lines` from `test_request_id.py`
to the component `conftest.py`. `logs` depends on `isolated_logging`.
`test_request_id.py` imports `Lines` from the conftest and keeps its tests
unchanged.

#### 2. Component tests: `tests/component/test_errors.py` (new)

The test routes are added to the `app` fixture:

- **`POST /test/body`** takes `Payload(extra="forbid")` with `email:
  EmailStr` and `name: str`, and returns `{}`.
- **`GET /test/query`** takes `n: int`.
- **`GET /test/http-error`** raises `HTTPException(401, "Missing or
  invalid API key", headers={"WWW-Authenticate": "ApiKey"})`.
- **`GET /test/raise`** raises `RuntimeError("boom
  jane.doe@neviswealth.com")`.

The helper `assert_problem(response, status, title, detail)` checks four
things:

- the status
- `content-type` is `application/problem+json`
- the body equals `{"type": "about:blank", "title", "status", "detail"}`,
  with no other member
- the response has an `X-Request-ID`

The tests:

- `test_malformed_json_returns_400`, parametrised over the bodies
  `b'{"email": '`, `b"not json"` and `b"\xff\xfe"`, sent with
  `application/json`. `400`, `Bad Request`, `The request body is not valid
  JSON`.
- `test_a_body_that_is_not_json_returns_415`, parametrised:
  - `text/plain`, `application/x-www-form-urlencoded` and
    `application/xml`, each with a valid JSON body
  - no `Content-Type` with a valid JSON body
  - no `Content-Type` and an empty body
  - `text/plain` with malformed JSON (`415` wins over `400`)

  Each gives `415`, `Unsupported Media Type`, `Content-Type must be
  application/json`, and the response text doesn't contain the body.
- `test_json_media_types_are_accepted`, parametrised over
  `application/json; charset=utf-8`, `Application/JSON` and
  `application/merge-patch+json`, with a valid body. `200`. This guards
  today's behaviour, so it already passes in Phase 1.
- `test_a_validation_failure_returns_422_with_loc_and_msg_only`, with
  body `{"email": "not-an-email", "name": 1, "emial": "x"}`:
  - `422`, `Unprocessable Content`, `The request is not valid`
  - every item of `errors` has exactly the keys `loc` and `msg`, both
    filled in
  - the `loc`s are `["body", "email"]`, `["body", "name"]` and
    `["body", "emial"]`
- `test_an_empty_json_body_returns_422`: `application/json` with an empty
  body gives `422` with one error at `["body"]`.
- `test_a_422_never_echoes_submitted_values` (AC2), parametrised:
  - `{"email": "jane.doe@neviswealth.com", "name": ["Jane Roe"]}`: the
    email is valid, the name is not
  - `{"email": "jane.doe@neviswealth", "name": "Jane Roe"}`: the email is
    invalid
  - `{"email": "j@x.io", "name": "Jane Roe", "note": "jane.doe@neviswealth.com"}`:
    the address is in an unknown field

  Each gives `422`, and the response text contains neither `jane.doe` nor
  `Jane Roe`.
- `test_a_query_validation_failure_returns_422`: `GET /test/query?n=abc`,
  with no `Content-Type`, gives `422` with `loc` `["query", "n"]`, not
  `415`.
- `test_an_unknown_path_returns_404`: `GET
  /no-such-path?q=john.doe@neviswealth.com` gives `404`, `Not Found`,
  `Not Found`, and `john` is not in the text.
- `test_a_wrong_method_returns_405_with_allow`: `DELETE /test/body` gives
  `405`, `Method Not Allowed`, and `Allow: POST`.
- `test_an_http_exception_keeps_its_status_detail_and_headers`: `GET
  /test/http-error` gives `401`, `Unauthorized`, `Missing or invalid API
  key`, and `WWW-Authenticate: ApiKey`.
- `test_an_unhandled_error_returns_a_generic_500` (AC3), through the
  default `client` fixture, so the exception must not propagate:
  - `500`, `Internal Server Error`, `An unexpected error occurred`
  - the text contains neither `boom`, `RuntimeError`, `Traceback` nor
    `jane`
- `test_an_unhandled_error_is_logged_once_with_the_request_id` (AC3),
  with `logs`. There is exactly one line with `level` `ERROR`. It has:
  - `logger` `app.api.middleware`
  - `event` `Unhandled error`
  - `request_id` equal to the response header
  - an `exception` holding `Traceback`, `RuntimeError: boom` and
    `j***@neviswealth.com`, but not `jane.doe`

  The request line after it has `status` `500`.
- `test_the_openapi_schema_documents_the_problem_responses` (requirement):
  - From `/openapi.json`, `POST /test/body` has `400`, `415` and `422`, and
    `GET /test/query` has `422` and no `400` or `415`.
  - Each of these has only `application/problem+json` content. The `422`s
    refer to `#/components/schemas/ValidationProblem` and the others to
    `#/components/schemas/Problem`.
  - `components.schemas` has `Problem`, `ValidationProblem` and
    `FieldError`, and not `HTTPValidationError` or `ValidationError`.
  - `FieldError` has exactly the properties `loc` and `msg`.
  - A second `/openapi.json` gives the same document, so the rewrite is
    not applied twice.

#### 3. Component test: `tests/component/test_app.py`

`test_unknown_path_returns_404` also asserts `content-type`
`application/problem+json`.

#### 4. Unit tests: `tests/unit/test_errors.py` (new)

- `test_problem_response_builds_the_body_and_media_type`:
  `problem_response(409, "A client with this email already exists")` gives
  status `409`, media type `application/problem+json`, and body
  `{"type": "about:blank", "title": "Conflict", "status": 409, "detail":
  ...}`.
- `test_problem_response_passes_headers_and_extension_members`, with
  `headers={"Retry-After": "5"}` and `dependencies={"ollama": "down"}`.
  Both are present.
- `test_the_422_title_follows_rfc_9110`: the title is `Unprocessable
  Content`.
- `test_is_json`, parametrised. It is true for `application/json`,
  `application/json; charset=utf-8`, `APPLICATION/JSON` and
  `application/merge-patch+json`. It is false for `None`, `""`,
  `text/plain`, `text/json`, `application/jsonp` and
  `application/x-www-form-urlencoded`.

#### 5. Unit tests: `tests/unit/test_middleware.py`

- `test_an_error_after_the_response_started_is_logged_and_not_raised`. The
  inner app sends a `500` start and body, then raises
  `RuntimeError("boom")`. The middleware returns without raising, and
  `caplog` has these records, in order:
  1. one `ERROR` `Unhandled error` from `app.api.middleware`, whose
     `exc_info` holds the `RuntimeError`
  2. `Request handled`, with `status` `500`

  `REQUEST_ID.get()` is `None` afterwards.
- `test_a_request_with_no_response_is_logged_without_a_status` (existing)
  also asserts that no `Unhandled error` record was logged. The error is
  left to the server.

### Success Criteria

#### Automated Verification

- [x] `make lint` passes on the new tests, apart from ruff's `I001` on the
      import of the missing `app.api.errors` (as in 0020 and 0025-0027).
- [x] `make typecheck` fails only on the missing `app.api.errors`.
- [x] `make test-unit` stops at collection on `tests/unit/test_errors.py`
      (`ModuleNotFoundError: No module named 'app.api.errors'`), exit 2.
- [x] With `--continue-on-collection-errors` (through `make test-unit
      TOOLS='docker compose run --rm -e
      PYTEST_ADDOPTS=--continue-on-collection-errors tools'`, as in 0025):
      the same collection error;
      `test_an_error_after_the_response_started_is_logged_and_not_raised`
      fails; every other unit test passes.
- [x] `make test-component`, run the same way (`-m component` also
      collects the unit files):
  - every test in `test_errors.py` fails, except the three
    `test_json_media_types_are_accepted` cases, which guard today's
    behaviour
  - `test_app.py::test_unknown_path_returns_404` fails
  - every test in `test_request_id.py` passes, which shows the fixture
    move kept them working

  Any other test that passes is written up in the validation and fixed
  before Phase 2.

---

## Phase 2: Implementation and documentation

### Overview

Write the code until `make check` passes, then update the docs.

### Changes Required

#### 1. `app/api/errors.py` (new)

As in Implementation Approach.

#### 2. `app/main.py`

`Api.openapi()`, and `create_app` passing `exception_handlers=ERROR_HANDLERS`.

#### 3. `app/api/middleware.py`

`except Exception`: re-raise if `status is None`, else
`logger.exception("Unhandled error")`.

#### 4. `README.md`

A new section, "Errors", after "Configuration":

- Every error is `application/problem+json` (RFC 9457) with `type`
  (`about:blank`), `title`, `status` and `detail`, and an example.
- The status codes that differ from FastAPI's defaults, as a table:
  - malformed JSON → `400`
  - a body whose `Content-Type` is missing or isn't `application/json`
    (or `application/*+json`) → `415`
  - valid JSON that fails validation → `422` with `errors: [{"loc",
    "msg"}]`
  - an unknown path → `404`; a wrong method → `405` with `Allow`
  - an unexpected error → `500` with a generic detail
- Error bodies never echo submitted values, exception text or stack
  traces. A `422`'s `loc` names the field, and an unknown field by the
  name it was sent with.
- A `500` is logged once, as `Unhandled error`, with its traceback in
  `exception` and the request's `request_id`. Its `X-Request-ID` header
  finds the line.
- `/docs` shows the `400`, `415` and `422` responses.

The "Configuration" paragraph on request IDs is unchanged.

#### 5. `meta/research/2026-12-01-search-api-architecture.md`

- **5.3:** the `415` row reads: "`Content-Type` missing or not JSON
  (`application/json`, or `application/*+json`, which FastAPI also parses)".
  After the table, one line: FastAPI 0.165 itself returns `422` for both: a
  `json_invalid` error for malformed JSON, and, for a body that isn't JSON,
  a model error that echoes the raw body in `input` (or `missing`, echoing
  nothing, for an empty body). The handlers in `app/api/errors.py` map them
  to `400` and `415`, and `415` takes precedence. (FastAPI's own
  `HTTPException(400)` for body read errors is already a `400`.)
- **5.4:**
  - `title` is the RFC 9110 status phrase.
  - The `errors` items hold only `loc` and `msg`, never `input` or `ctx`.
    `loc` holds field names, an unknown field's as sent.
  - Every body is built by one helper, `problem_response`, which later
    errors use (`401`, `409`, `502`/`503`/`504`, the `/health` `503` with
    its `dependencies` member).
  - The OpenAPI schema documents `400`/`415`/`422` as `Problem` and
    `ValidationProblem`.
- **6.5, "Request ID":** add the following. An unhandled exception is
  logged by the middleware, at `ERROR` as `Unhandled error`, with its
  traceback and the request ID. Once the `500` has been sent, it isn't
  re-raised, so uvicorn writes no `Exception in ASGI application` line.
  If no response was sent, it propagates to the server.
- **6.1:** `errors.py`'s comment reads "problem+json handlers and helper;
  400/415 overrides; OpenAPI error responses".

### Success Criteria

#### Automated Verification

- [x] `make check` passes: lint, typecheck, unit and component tests, and
      coverage at least 90% (expected 100%). (AC4)
- [x] `make test-integration` passes. Nothing there should change.

---

## Phase 3: Command checks (the running api and uvicorn)

### Overview

Show two things:

- the `runtime` image on the dev stack returns problem+json `404` and
  `405` with `X-Request-ID`
- under real uvicorn, an unhandled exception is logged once, with its
  request ID, and uvicorn's own line is gone

Each block is one WSL script, run with `MSYS_NO_PATHCONV=1 wsl -d Ubuntu
-- bash <script>` from `/mnt/f/Nevis - Backend Home Assignment`, with
`pipefail`. The scripts live in the session scratchpad. `wait_api` and
`json_check` are the 0025 helpers (0025 plan, Phase 3). JSON is parsed in
the `tools` container, not on the host. The WSL VM stops after about 60 s
idle, so commands 1 and 2 start with `make up` and `wait_api`.

### Commands

Each is run **before** (in Phase 1, with no change under `app/`) and
**after** (Phase 2 done; `make up` rebuilds the image).

1. **A `404` on the dev stack (the epic's AC):** `curl -s -D -
   'http://127.0.0.1:8000/no-such-path?q=john.doe@neviswealth.com'`.
   - Before: `content-type: application/json`, body `{"detail":"Not
     Found"}`.
   - After: `content-type: application/problem+json`, an `x-request-id`
     header holding a UUID, and body `{"type":"about:blank","title":"Not
     Found","status":404,"detail":"Not Found"}`.
   - Both before and after: `docker compose logs --no-log-prefix api |
     grep -c john` prints 0, and the `Request handled` line has the
     header's `request_id`.
2. **A `405`:** `curl -s -D - -X POST http://127.0.0.1:8000/openapi.json`.
   - Before: `allow:` holding `GET`, `{"detail":"Method Not Allowed"}`.
   - After: the same `allow`, a problem+json body with `status` `405`,
     and `x-request-id`.
   - `docker compose logs --no-log-prefix api | json_check` exits 0,
     before and after.
3. **An unhandled exception under real uvicorn.** This runs in the `tools`
   container, so it doesn't need the dev stack. `docker compose run --rm
   -T -e PYTHONPATH=/app tools python -` runs a script from a heredoc,
   written out in full in the validation file. The script:
   - starts `uvicorn.Server` in a thread, on `127.0.0.1:8765` with
     `lifespan="off"`
   - serves `create_app(Settings())` with one added route, `GET
     /test/raise`, which raises `RuntimeError("boom
     jane.doe@neviswealth.com")`
   - sets up logging after uvicorn's `Config`, as `app/asgi.py` does:
     `configure_logging("INFO", RedactionFilter(DEFAULT_REDACT_FIELDS,
     None))`
   - calls the route with `httpx`, and prints the status, headers and
     body to stderr
   - stops the server

   The container's stdout (the JSON lines) is kept and grepped:
   - Before: `500` `text/plain` `Internal Server Error`. `grep -c
     'Exception in ASGI application'` is 1, on a line with `"request_id":
     null`. `grep -c 'Unhandled error'` is 0.
   - After: `500` `application/problem+json` with the generic detail and
     an `x-request-id`. `grep -c 'Exception in ASGI application'` is 0.
     `grep -c '"event": "Unhandled error"'` is 1, on a line whose
     `request_id` equals the header. That line's `exception` holds
     `RuntimeError: boom j***@neviswealth.com`. `grep -c jane.doe` is 0.
   - Every stdout line passes `json_check`.

### Success Criteria

#### Automated Verification

- [x] Each command above is recorded, before and after, with its output
      and `(exit N)`, in
      `meta/validations/2026-12-07-0028-problem-details-errors.md`, and
      gives the results stated. Any deviation is written up there and
      pointed to from this box.

#### Manual Verification

- None: every check is a recorded command.

---

## Testing Strategy

### Unit Tests

- `problem_response`: the body, the media type, headers, extension
  members, and the `422` title.
- `is_json`: the JSON media types FastAPI parses, and lookalikes that
  aren't JSON.
- The middleware: an error after a response is logged with its traceback
  and not raised. An error before any response is raised and not logged
  as `Unhandled error`.

### Component Tests

- Every case in the ticket, through test routes: `400`, `415` (in each of
  its forms, and before `400`), `422` with only `loc` and `msg`, a query
  `422`, `404`, `405` with `Allow`, an `HTTPException`'s own headers, and
  `500`.
- No submitted value, exception text or traceback in any body. The `500`
  logged once, with its ID and the redacted traceback.
- The OpenAPI error responses and components.

### Integration Tests

- None new. `make test-integration` is run once.

### Acceptance criteria → tests

| Acceptance criterion | Tests and checks |
|---|---|
| AC1: each case returns its status with a problem+json body (component, through a test route with a JSON body model) | `test_errors.py::test_malformed_json_returns_400`, `::test_a_body_that_is_not_json_returns_415`, `::test_a_validation_failure_returns_422_with_loc_and_msg_only`, `::test_an_empty_json_body_returns_422`, `::test_a_query_validation_failure_returns_422`, `::test_an_unknown_path_returns_404`, `::test_a_wrong_method_returns_405_with_allow`, `::test_an_unhandled_error_returns_a_generic_500`; `test_app.py::test_unknown_path_returns_404`; Phase 3 commands 1 and 2 |
| AC2: a `422` for a body holding an email doesn't contain it (component) | `test_errors.py::test_a_422_never_echoes_submitted_values` |
| AC3: a `500` body holds no exception text; the log line has it, with the request ID (component) | `test_errors.py::test_an_unhandled_error_returns_a_generic_500`, `::test_an_unhandled_error_is_logged_once_with_the_request_id`; `test_middleware.py::test_an_error_after_the_response_started_is_logged_and_not_raised`; Phase 3 command 3 |
| AC4: `make check` passes | Phase 2 success criteria |
| Requirement: `HTTPException` headers kept; one helper for later errors | `test_errors.py::test_an_http_exception_keeps_its_status_detail_and_headers`; `tests/unit/test_errors.py` |
| Requirement: the overridden codes are in the OpenAPI schema and the README | `test_errors.py::test_the_openapi_schema_documents_the_problem_responses`; Phase 2 README change |
| 0027 follow-up: the `500` still carries `X-Request-ID`, and uvicorn's `null`-ID line is gone | `assert_problem` in every `test_errors.py` case; `test_request_id.py::test_an_unhandled_error_still_gets_the_id_and_a_request_line` (moved to the shared `client` fixture in review round 1); Phase 3 command 3 |
| Tests written first | Phase 1 red runs in the validation file |

## Performance Considerations

- On errors only: one small JSON body, and on a validation error a scan of
  the error list. A successful request is unchanged. The OpenAPI rewrite
  runs once per process.

## Migration Notes

- No settings change. Existing `.env` files keep working.
- Error bodies change from FastAPI's `{"detail": ...}` to problem+json,
  and some `422`s become `400` or `415`. Nothing in the repo reads them.
- Logs: a `500` now gives one `Unhandled error` line with the request ID.
  uvicorn's `Exception in ASGI application` line is gone for it.
- Rollback: revert the commit. There is no state.

## References

- Ticket: `meta/tickets/0028-problem-details-errors.md`
- Epic: `meta/tickets/0024-step-2-api-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (principle
  6, 1.3, 5.3, 5.4, 5.5, 6.1, 6.5, 7.2)
- Decisions: `meta/decisions/ADR-0001-python-fastapi-stack.md` (later
  changes: `400`/`415`), `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- 0027: `meta/plans/2026-12-07-0027-request-ids-and-the-request-log-line.md`,
  `meta/prs/0027-request-ids-and-the-request-log-line.md` (the `500` handler
  runs with `REQUEST_ID` set; uvicorn's line has a `null` ID until 0028)
- 0025, 0026: `meta/prs/0025-json-logging.md`, `meta/prs/0026-log-redaction.md`,
  `meta/plans/2026-12-07-0025-json-logging.md` (Phase 3 helpers),
  `meta/notes/unattended-run-log.md`
- Code: `app/main.py`, `app/api/middleware.py`, `app/logging/setup.py`,
  `tests/component/conftest.py`, `tests/component/test_request_id.py`,
  `tests/component/test_app.py`, `tests/unit/test_middleware.py`.
- Library code: FastAPI 0.165 `fastapi/routing.py` (`get_request_handler`:
  body parsing, `json_invalid`, `strict_content_type`),
  `FastAPI.build_middleware_stack`, `FastAPI.__init__`
  (`exception_handlers`); Starlette 1.10 `middleware/errors.py`
  (`ServerErrorMiddleware` re-raises); uvicorn 0.55
  `protocols/http/*_impl.py` (`run_asgi`: `Exception in ASGI
  application`)
