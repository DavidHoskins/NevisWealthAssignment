---
date: "2026-12-07T23:30:00+00:00"
type: plan
skill: create-plan
ticket: "0027"
status: complete
---

# 0027: Request IDs and the Request Log Line Implementation Plan

## Overview

Add a pure ASGI middleware, `RequestIdMiddleware` in `app/api/middleware.py`,
that:

- keeps an incoming `X-Request-ID` if it is 1-64 letters, digits, `-` or
  `_` (a UUID in its usual form is such a token), and otherwise generates a
  new UUID4;
- holds the ID in a `contextvars` variable, `REQUEST_ID`, for the length of
  the request;
- sets `X-Request-ID` on every response, errors and a `500` included;
- logs one line per request, `Request handled`, with `method`, `path` (no
  query string), `status` and `duration_ms` as context fields.

A small filter on the root handler copies `REQUEST_ID` into each record as
`request_id`, before the redaction filter, so 0025's formatter writes it
in place of `null`. uvicorn's access log is turned off in
`configure_logging`, the same way uvicorn's own `--no-access-log` does it,
so the query string is never logged.

The middleware is the outermost layer of the app, outside Starlette's
`ServerErrorMiddleware`. Added with `add_middleware`, it would sit inside
it, and a `500` would carry no header and log no status (Key Discoveries).

Under CLAUDE.md rule 3 (as amended for `/orchestrate`):

- **Phase 1 is tested first.** The agent writes the failing unit and
  component tests and runs them through `make` before any change under
  `app/`, and keeps the output. It also runs Phase 3's "before" commands.
- **Phase 2** is the code and the documentation, worked on until
  `make check` passes.
- **Phase 3 is checked by commands.** That the real uvicorn process in the
  `runtime` image writes no access line and no query text, returns the
  header and writes the request line with the ID can't be tested
  in-process. So it is checked on the dev stack before and after the
  change.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-07-0027-request-ids-and-the-request-log-line.md`.

## Current State Analysis

- **`app/logging/setup.py`** (0025, 0026): `json_formatter()` writes
  `request_id` from `defaults={"request_id": None}`, and a context field
  named `request_id` replaces it
  (`test_logging.py::test_a_request_id_in_the_context_replaces_the_null`).
  `json_handler(redaction)` builds the stdout handler with the formatter and
  the one `RedactionFilter`. `configure_logging(level, redaction)` puts it
  alone on the root and sets all three uvicorn loggers, `uvicorn.access`
  included, to propagate at `NOTSET`.
- **`app/logging/redaction.py`** (0026): every attribute not in
  `RESERVED_ATTRS` is context. It is walked and its strings go through the
  patterns. A record that can't be redacted becomes the fixed line with no
  context, so its `request_id` falls back to the formatter's `null`.
- **`app/main.py`**: `create_app(settings, steps)` builds a plain
  `FastAPI(lifespan=...)`, sets `app.state.settings`, and adds no
  middleware and no routes. `app/api/` doesn't exist yet.
- **`Dockerfile`**: `CMD ["uvicorn", "app.asgi:app", "--host", "0.0.0.0",
  "--port", "8000"]`, so the access log is on. On the dev stack it writes
  `172.20.0.1:39032 - "GET /docs HTTP/1.1" 200` lines, query string
  included (0026 validation, command 2: an email in `?q=` was only masked
  by the pattern net, and a name would be written as is).
- **Tests:**
  - `tests/unit/conftest.py::isolated_logging` saves and restores every
    logger's handlers, level, `propagate` and `disabled`. Only unit tests
    can use it today.
  - `tests/component/conftest.py::client` wraps `create_app(settings)` in
    `httpx.ASGITransport` (lifespan not run). `test_app.py` covers
    `/openapi.json`, `/docs` and a `404`.
  - `tests/unit/test_logging.py::test_uvicorn_logs_through_the_same_handler`
    asserts that a `uvicorn.access` record is written. That changes here.
- **README** "Configuration" says the redaction filter "can't recognise a
  name in free text, such as a search on uvicorn's access line", which is
  out of date once the access log is off.
- **Design 6.5** already has the "Request ID" and "Request log line"
  bullets, without the validation rule's details, the fields, the logger,
  how the access log is turned off, or the middleware's place in the stack.

### Key Discoveries

Probed on 2026-12-07 in the `tools` container (FastAPI 0.165.0, Starlette
1.10.0, uvicorn 0.55.0), with a scratch script mounted from the session
scratchpad (`s27/probe.py`). Nothing in the repo was changed.

- **A middleware added with `add_middleware` misses the `500`.** FastAPI's
  `build_middleware_stack` puts `ServerErrorMiddleware`,
  `ExceptionTelemetryMiddleware` and `AppBodyLimitMiddleware` outside the
  user middleware. With the probe's pure ASGI middleware added that way, a
  route that raised gave a `500` with no `X-Request-ID`, and the middleware
  saw the exception with no status sent. `404` and `405` (built by
  `ExceptionMiddleware`, inside) did carry the header.
- **Wrapping the built stack makes it outermost.** A `FastAPI` subclass
  whose `build_middleware_stack()` returns the probe's middleware wrapped
  around `super().build_middleware_stack()` gave the header on `404`,
  `405` and `500`, and the middleware saw status `500` before the
  exception was re-raised (`ServerErrorMiddleware` sends the response, then
  re-raises). A `500` handler installed by 0028 runs inside
  `ServerErrorMiddleware`, so it will see `REQUEST_ID` set.
- **The ID reaches sync routes.** A `def` route, run in the threadpool,
  read the context variable set by the middleware.
- **uvicorn decides per connection whether to write access lines.** Its
  h11 and httptools protocols set `access_log =
  logging.getLogger("uvicorn.access").hasHandlers()` when a connection
  opens (after the app is imported), and log only if it is true.
  `--no-access-log` works by `Config.configure_logging` setting that
  logger's `handlers = []` and `propagate = False`. Doing the same in
  `configure_logging` turns the access log off for any launch, without
  changing the `Dockerfile`.
- **A handler filter may be a plain callable returning a new record**
  (Python 3.12 `Filterer.filter`), and later filters get that record. 0026
  relies on the same rule.

## Desired End State

- `app/logging/setup.py` has `REQUEST_ID: ContextVar[str | None]` (default
  `None`) and `add_request_id(record)`, which returns a copy of the record
  with `request_id` set from `REQUEST_ID`, unless the record already has a
  `request_id`. `json_handler(redaction)` adds it before the redaction
  filter. `configure_logging` leaves `uvicorn.access` with no handlers and
  `propagate = False`.
- `app/api/__init__.py` (empty) and `app/api/middleware.py` with
  `RequestIdMiddleware`.
- `app/main.py`: `create_app` builds an `Api(FastAPI)` whose middleware
  stack is wrapped in `RequestIdMiddleware`.
- Every HTTP response carries `X-Request-ID`. Every log line written while
  a request is handled has that ID as `request_id`, and lines outside a
  request have `null`. One `Request handled` line per request, from logger
  `app.api.middleware`.
- The README and design 6.5 describe the header, the request line and the
  access log being off.
- `make check` passes (coverage at least 90%; 100% today). On the dev
  stack, a `curl` with a query string leaves no query text in the api's
  logs, and the request line carries the returned ID.

## What We're NOT Doing

- **Problem+json bodies** for `404`, `405` and `500`: 0028. Until then the
  bodies are FastAPI's and Starlette's own. 0028 logs the `500`'s exception
  with the request ID; here uvicorn's `Exception in ASGI application` line
  is written after the middleware has finished, so its `request_id` is
  `null`.
- **Putting the request ID in the redaction filter's fixed line.** A record
  that can't be redacted still loses all context, `request_id` included
  (0026 review 2, accepted minor).
- **Exempting `request_id` from the pattern net.** A client-sent ID that
  looks like a phone or card number (`0441234567`) is written as
  `[REDACTED]` in the logs. The response header still carries it as sent.
- **Skipping or sampling the request line** for some paths, such as the
  compose health check's `/health` calls: 0030 can decide.
- **Logging the route template** (`/clients/{id}`) instead of the path, a
  client IP, user agent or response size.
- **Changing the `Dockerfile`'s `CMD`.** The access log is turned off in
  `configure_logging` instead, so it is off however uvicorn is started, and
  unit-tested.
- **WebSocket scopes.** The app has none; non-HTTP scopes (`lifespan`) pass
  through unchanged.
- **Integration tests.** The Phase 3 commands cover the real process.

## Implementation Approach

`app/logging/setup.py` gains:

```python
REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)


def add_request_id(record: logging.LogRecord) -> logging.LogRecord:
    if hasattr(record, "request_id"):
        return record
    tagged = copy.copy(record)
    vars(tagged)["request_id"] = REQUEST_ID.get()
    return tagged


def json_handler(redaction: logging.Filter) -> logging.Handler:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(json_formatter())
    handler.addFilter(add_request_id)
    handler.addFilter(redaction)
    return handler
```

and in `configure_logging`, `uvicorn` and `uvicorn.error` stay as they are,
while `uvicorn.access` gets `handlers = []` and `propagate = False` (its
level and `disabled` left alone). The formatter keeps
`defaults={"request_id": None}` for the fixed line of 0026's fail-closed
path, which drops all context.

`app/api/middleware.py` (new):

```python
import logging
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.logging.setup import REQUEST_ID

HEADER = "X-Request-ID"
VALID_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
logger = logging.getLogger(__name__)


def request_id(scope: Scope) -> str:
    incoming = Headers(scope=scope).get(HEADER)
    return incoming if incoming and VALID_ID.fullmatch(incoming) else str(uuid.uuid4())


class RequestIdMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        value = request_id(scope)
        token = REQUEST_ID.set(value)
        status = None
        start = time.perf_counter()

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)[HEADER] = value
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        finally:
            logger.info(
                "Request handled",
                extra={
                    "method": scope["method"],
                    "path": scope["path"],
                    "status": status,
                    "duration_ms": round((time.perf_counter() - start) * 1000, 2),
                },
            )
            REQUEST_ID.reset(token)
```

`app/main.py`:

```python
class Api(FastAPI):
    def build_middleware_stack(self) -> ASGIApp:
        return RequestIdMiddleware(super().build_middleware_stack())
```

and `create_app` builds `Api(lifespan=lifespan)` in place of
`FastAPI(lifespan=lifespan)`. Its return type stays `FastAPI`.

Routine decisions in these sketches:

- **One pattern for both forms.** A UUID in its usual 36-character form is
  letters, digits and `-`, so `[A-Za-z0-9_-]{1,64}` accepts it. A UUID in
  braces or as a URN is replaced. A valid ID is kept as sent, case
  included. With several `X-Request-ID` headers, the first is used.
- **A rejected ID is never logged or echoed.** It is simply replaced.
- **The response header is set, not added,** so it replaces any
  `X-Request-ID` an inner layer set.
- **The request line** is logged at `INFO` for every status, in `finally`,
  so a request whose app raises is logged too. `status` is the one sent,
  or `null` if no response was started (the client went away). `path` is
  `scope["path"]`: decoded, without the query string or `root_path`. As a
  context string it goes through 0026's patterns, so an email in a path is
  masked. `duration_ms` is wall time from the middleware's start to the
  app's return, in ms, to two decimals.
- **Event text and field names:** `Request handled`, `method`, `path`,
  `status`, `duration_ms`. Context, not message text, per design 6.5.
- **The context variable is reset** after the request line, so nothing
  outside a request carries an ID.
- **`add_request_id` returns a copy,** like 0026's filter, so other
  handlers (caplog) get the caller's record. A record that already has
  `request_id` (passed in `extra`) keeps it.
- **`isolated_logging` moves** from `tests/unit/conftest.py` to
  `tests/conftest.py` (with `is_pytest_handler`), so component tests can
  configure logging too.

The sketches fix the behaviour. Names, wording and code may change if the
tests stay as planned.

## Phase 1: Failing tests (test first)

### Overview

Write the tests below. Then, before any change under `app/`
(`git status --porcelain app/` empty), run them through `make` and keep the
output. Also run Phase 3's "before" commands.

### Changes Required

#### 1. Test fixtures

**File**: `tests/conftest.py`, `tests/unit/conftest.py`
**Changes**: move `isolated_logging` and `is_pytest_handler` to
`tests/conftest.py`, unchanged. The unit tests using it keep working.

**File**: `tests/component/conftest.py`
**Changes**: an `app` fixture (`create_app(settings)`), and `client` built
on it, so a test can add routes to the app before calling it. The existing
component tests are unchanged.

#### 2. Component tests: `tests/component/test_request_id.py` (new)

`pytestmark = pytest.mark.usefixtures("isolated_logging")`. A fixture
`logs` calls `configure_logging("INFO", RedactionFilter(DEFAULT_REDACT_FIELDS,
None))`, points the handler at its own `io.StringIO` stream (fixture
`output`), and returns a function that parses that stream into JSON lines.
(The plan first read `capsys.readouterr().out`, as `test_logging.py` does;
that never saw the handler's output. See the validation, Deviations.) Test routes are added to the `app`
fixture: `/test/log` (logs `Inside` on `app.example`), as `async def` and
as `def`, and `/test/raise` (raises `RuntimeError("boom")`). A helper
`request_lines(lines)` picks the lines whose `logger` is
`app.api.middleware`.

- `test_a_valid_request_id_is_returned_and_logged` (AC1), parametrised over
  the ID (`3f2b8a9e-6c1d-4e5f-9a7b-1c2d3e4f5a6b`, `abc_DEF-123`, `"a" * 64`)
  and the route (`async`, `sync`). The response's `X-Request-ID` equals
  the ID. The `Inside` line and the one request line both have
  `request_id` equal to it. A line logged after the request has
  `request_id` `null`.
- `test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid` (AC2),
  parametrised: no header, `""`, `"a" * 65`, `"has space"`,
  `"jane.doe@neviswealth.com"`, `"a/b"`, `"a;b"`. The response's
  `X-Request-ID` parses as a version 4 UUID, both lines carry it, and the
  sent value (when not empty) appears in no line.
- `test_each_request_gets_its_own_id`: two requests without the header get
  different IDs.
- `test_the_first_of_several_headers_is_used`: headers
  `[("X-Request-ID", "first"), ("X-Request-ID", "second")]` give `first`.
- `test_the_request_line_has_method_path_status_and_duration_but_no_query`
  (AC3): `GET /no-such-path?q=secret` returns `404` with `X-Request-ID`.
  There is exactly one request line: `event` `Request handled`, `level`
  `INFO`, `method` `GET`, `path` `/no-such-path`, `status` `404`,
  `duration_ms` a number `>= 0`, `request_id` the header's value.
  `secret` appears nowhere in stdout or stderr.
- `test_error_responses_carry_the_id`, parametrised over
  `("GET", "/no-such-path", 404)` and `("POST", "/openapi.json", 405)`: the
  status, a header equal to the request line's `request_id`, and the
  line's `status`.
- `test_an_unhandled_error_still_gets_the_id_and_a_request_line`: through
  a client with `ASGITransport(app, raise_app_exceptions=False)`,
  `GET /test/raise` returns `500` with `X-Request-ID`, and the request line
  has `status` `500` and that ID. (The ticket's technical note; it fails if
  the middleware is added with `add_middleware`.)
- `test_the_path_goes_through_the_redaction_patterns`:
  `GET /no-such-path/jane.doe@neviswealth.com` gives a request line whose
  `path` is `/no-such-path/j***@neviswealth.com`, and `jane.doe` is in no
  line.

#### 3. Unit tests: `tests/unit/test_middleware.py` (new)

The middleware is called directly with a hand-built scope and a fake inner
app. `pytestmark = pytest.mark.usefixtures("isolated_logging")`.

- `test_other_scopes_pass_through`: a `lifespan` scope reaches the inner
  app with the same `scope`, `receive` and `send` objects, nothing is
  logged (caplog), and `REQUEST_ID.get()` inside the inner app is `None`.
- `test_a_request_with_no_response_is_logged_without_a_status`: an inner
  app that raises `RuntimeError` before sending anything. The error
  propagates, one `Request handled` record has `status` `None`, and
  `REQUEST_ID.get()` is `None` afterwards.
- `test_the_id_replaces_one_set_by_the_app`: an inner app that sends
  `X-Request-ID: inner`. The response start message has exactly one
  `x-request-id`, the middleware's.

#### 4. Unit tests: `tests/unit/test_logging.py`

- `test_the_request_id_in_the_context_variable_is_written`: with
  `REQUEST_ID.set("r-2")` (reset in `finally`), a line has `request_id`
  `r-2`. caplog's record has no `request_id` attribute (the filter
  copies).
- `test_a_request_id_in_extra_wins_over_the_context_variable`: with
  `REQUEST_ID` set to `r-2` and `extra={"request_id": "r-1"}`, the line has
  `r-1`.
- `test_uvicorn_logs_through_the_same_handler`: keeps the `uvicorn.error`
  line and drops the `uvicorn.access` one from its expected lines.
- `test_uvicorn_access_log_is_off` (new): after `dictConfig(LOGGING_CONFIG)`
  and `configure_logging("INFO", ...)`, `uvicorn.access` has no handlers,
  doesn't propagate, and `hasHandlers()` is `False` (uvicorn's own test),
  and an access record writes nothing to stdout or stderr.
- `test_the_json_handler_carries_the_redaction_filter`: also asserts the
  handler's filters are `[add_request_id, redaction_filter]`, in that
  order.

### Success Criteria

#### Automated Verification

- [x] `make lint` passes on the new tests, apart from ruff's I001 on the
      imports of the missing names (as in 0020, 0025 and 0026).
      `make typecheck` is expected to fail only on the names this ticket
      adds (`REQUEST_ID`, `add_request_id`, `app.api.middleware`).
- [x] `make test-unit` stops at collection on `test_logging.py`
      (`ImportError` on `REQUEST_ID`) and `test_middleware.py`
      (`ModuleNotFoundError: No module named 'app.api'`), exit 2.
- [x] With `--continue-on-collection-errors` (through
      `make test-unit TOOLS='docker compose run --rm -e
      PYTEST_ADDOPTS=--continue-on-collection-errors tools'`, as in 0025),
      the same two collection errors, and every other unit test passes.
- [x] `make test-component` fails every test in `test_request_id.py` (no
      header, no request line), and the three tests in `test_app.py` pass.
      Any new test that passes is written up in the validation and fixed
      before Phase 2. (Run with `--continue-on-collection-errors` too, since
      `-m component` also collects the unit files; see the validation,
      "Deviations".)

---

## Phase 2: Implementation and documentation

### Overview

Write the code until `make check` passes, then update the docs.

### Changes Required

#### 1. `app/logging/setup.py`

`REQUEST_ID`, `add_request_id`, the filter order in `json_handler`, and
`uvicorn.access` turned off in `configure_logging`, as in Implementation
Approach.

#### 2. `app/api/__init__.py` (new, empty) and `app/api/middleware.py` (new)

As in Implementation Approach.

#### 3. `app/main.py`

The `Api` subclass, and `create_app` building it.

#### 4. `README.md`

In "Configuration", after the logging paragraph:

- Every response carries `X-Request-ID`. A request's own ID is kept if it
  is 1 to 64 letters, digits, `-` or `_` (a UUID qualifies); otherwise a
  new UUID is generated. Every log line written while the request is
  handled has it as `request_id`; other lines have `null`.
- uvicorn's access log is off. One `Request handled` line per request
  gives `method`, `path` (never the query string), `status` and
  `duration_ms`.
- The redaction paragraph's "such as a search on uvicorn's access line"
  example is replaced, since that line is gone: "such as a name in a
  message".

#### 5. `meta/research/2026-12-01-search-api-architecture.md`

- 6.5, "Request ID": the validation rule (1-64 letters, digits, `-` or
  `_`; a UUID qualifies; first header if several), a rejected value
  replaced and never logged, the header set on every response including a
  `500` because the middleware wraps the whole stack, outside
  `ServerErrorMiddleware`, and `REQUEST_ID` copied into each record by a
  handler filter that runs before redaction (so the ID goes through the
  patterns like any context string).
- 6.5, "Request log line": logger `app.api.middleware`, event
  `Request handled`, fields `method`, `path`, `status` (`null` if no
  response was sent) and `duration_ms`, logged at `INFO`; the access log is
  turned off in `configure_logging` as uvicorn's `--no-access-log` does
  (no handlers, no propagation), so the `Dockerfile` is unchanged.
- 6.1: `main.py`'s comment adds "request-ID middleware around the whole
  stack".

### Success Criteria

#### Automated Verification

- [x] `make check` passes: lint, typecheck, unit and component tests,
      coverage at least 90% (expected 100%). (AC5)
- [x] `make test-integration` passes. Nothing there should change.

---

## Phase 3: Command checks (the running api)

### Overview

Show on the dev stack, through the `runtime` image and its unchanged `CMD`,
that uvicorn writes no access line, that no query text reaches the logs,
and that the header and the request line carry the same ID. Each block is
one WSL script from `/mnt/f/Nevis - Backend Home Assignment`, run with
`MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`, with `pipefail`.
`wait_api` and `json_check` are the 0025 helpers (0025 plan, Phase 3). JSON
is parsed in the `tools` container, not on the host. `grep -c` exits 1 when
it counts 0. `make logs` follows the logs (`-f`), so the scripts run the
same `docker compose logs` without `-f`, for the api only.

### Commands

Each is run **before** (in Phase 1, with no change under `app/`) and
**after** (Phase 2 done, after `make up` rebuilds the image). The WSL VM
stops after about 60 s idle, so each block starts with `make up` and
`wait_api`.

1. **A query string never reaches the logs (AC4):** `curl -s -D - -o
   /dev/null
   'http://127.0.0.1:8000/no-such-path?q=john.doe@neviswealth.com&name=Jane+Roe'`,
   then `docker compose logs --no-log-prefix api | grep -c 'Roe\|q=\|john'`
   and `| grep -c uvicorn.access`. Before: no `x-request-id` header; the
   access line holds `name=Jane+Roe` (the email masked by 0026), so both
   counts are at least 1. After: the `404` has an `x-request-id` header
   holding a UUID; both counts are 0; and `grep '"Request handled"'` shows
   one line with `"path": "/no-such-path"`, `"status": 404` and
   `request_id` equal to the header.
2. **A client's ID is kept:** `curl -s -D - -o /dev/null -H 'X-Request-ID:
   probe-0027' http://127.0.0.1:8000/docs`, then `docker compose logs
   --no-log-prefix api | grep -c '"request_id": "probe-0027"'`. Before: no
   header, count 0. After: `x-request-id: probe-0027`, count 1 (the request
   line).
3. **An invalid ID is replaced:** the same with `-H 'X-Request-ID: bad
   id!'`. After: the header holds a new UUID, and `grep -c 'bad id'` is 0.
4. **Every line is JSON, startup unchanged:** `docker compose logs
   --no-log-prefix api | json_check` exits 0, `grep -c 'Startup check
   passed'` is 1, and every line before the first request has
   `request_id` `null`. Before and after.

### Success Criteria

#### Automated Verification

- [x] Each command above is recorded, before and after, with its output and
      `(exit N)` in
      `meta/validations/2026-12-07-0027-request-ids-and-the-request-log-line.md`,
      with the results as stated. Any deviation is written up there and
      pointed to from this box. (No deviation in Phase 3; Phase 1 and 2
      deviations are under "Deviations" there.)

#### Manual Verification

- None: every check is a recorded command.

---

## Testing Strategy

### Unit Tests

- The context variable is written as `request_id`, an `extra` value wins,
  and other handlers keep the original record.
- The filter order on the handler: request ID, then redaction.
- uvicorn's access logger has no handlers and doesn't propagate, so uvicorn
  writes no access line.
- The middleware: non-HTTP scopes pass through; a request with no response
  is logged with a `null` status and the variable is reset; the header
  replaces one set inside.

### Component Tests

- A valid ID kept, an invalid or missing one replaced by a UUID4, on async
  and sync routes; one ID per request; the first of several headers.
- The request line's fields, with no query text anywhere.
- `404`, `405` and `500` carry the header and the line's status.
- A path goes through the redaction patterns.

### Integration Tests

- None new. `make test-integration` is run once.

### Acceptance criteria → tests

| Acceptance criterion | Tests and checks |
|---|---|
| AC1: a valid `X-Request-ID` is returned and on the request's lines (component) | `test_request_id.py::test_a_valid_request_id_is_returned_and_logged`, `::test_the_first_of_several_headers_is_used`; Phase 3 command 2 |
| AC2: a missing or invalid one gets a new UUID (component) | `test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid`, `::test_each_request_gets_its_own_id`; Phase 3 command 3 |
| AC3: `GET /no-such-path?q=secret` logs the path and `404`, and `secret` nowhere (component) | `test_request_id.py::test_the_request_line_has_method_path_status_and_duration_but_no_query` |
| AC4: after `make up`, a `curl` with a query string leaves no query text in the logs | Phase 3 command 1; `test_logging.py::test_uvicorn_access_log_is_off` |
| AC5: `make check` passes | Phase 2 success criteria |
| Requirement: the ID is on every response, errors included | `test_request_id.py::test_error_responses_carry_the_id`, `::test_an_unhandled_error_still_gets_the_id_and_a_request_line`; `test_middleware.py::test_the_id_replaces_one_set_by_the_app` |
| Requirement: held in `contextvars`, written by the formatter as `request_id` | `test_logging.py::test_the_request_id_in_the_context_variable_is_written`, `::test_a_request_id_in_extra_wins_over_the_context_variable`, `::test_the_json_handler_carries_the_redaction_filter` |
| Requirement: the access log is off; one line per request | `test_logging.py::test_uvicorn_access_log_is_off`; `test_middleware.py::test_a_request_with_no_response_is_logged_without_a_status`; Phase 3 command 1 |
| Tests written first | Phase 1 red runs in the validation file |

## Performance Considerations

- Per request: one header lookup, one regex match or `uuid4()`, a header
  set and one extra log line. Per log record: one shallow copy and a
  context variable read. Negligible next to the JSON serialisation and
  redaction already there.

## Migration Notes

- No settings change. Existing `.env` files keep working.
- Log output changes: uvicorn's access lines are gone, replaced by
  `Request handled` lines, and lines written during a request carry an ID.
  Nothing reads the old access line.
- Rollback: revert the commit. There is no state.

## References

- Ticket: `meta/tickets/0027-request-ids-and-the-request-log-line.md`
- Epic: `meta/tickets/0024-step-2-api-foundations.md`
- Next: `meta/tickets/0028-problem-details-errors.md` (the `500` handler
  that logs with the request ID)
- Design: `meta/research/2026-12-01-search-api-architecture.md` (6.1, 6.5,
  7.2, 8.3)
- Decisions: `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`
- 0025: `meta/plans/2026-12-07-0025-json-logging.md` (Phase 3 helpers),
  `meta/prs/0025-json-logging.md`
- 0026: `meta/plans/2026-12-07-0026-log-redaction.md`,
  `meta/prs/0026-log-redaction.md`,
  `meta/reviews/prs/0026-log-redaction-review-3.md` (a mapping walk expands
  a Starlette `Request`: the middleware logs chosen scope fields, never the
  scope or a `Request`), `meta/notes/unattended-run-log.md`
- Code: `app/logging/setup.py`, `app/logging/redaction.py`, `app/main.py`,
  `app/asgi.py`, `Dockerfile`, `tests/unit/conftest.py`
  (`isolated_logging`), `tests/component/conftest.py`,
  `tests/unit/test_logging.py`; FastAPI 0.165 `FastAPI.build_middleware_stack`;
  uvicorn 0.55 `protocols/http/h11_impl.py` and `httptools_impl.py`
  (`access_log = ...hasHandlers()`), `config.py` (`--no-access-log`);
  CPython 3.12 `logging.Filterer.filter`
