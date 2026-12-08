---
date: "2026-12-08T05:53:53+00:00"
type: plan
skill: create-plan
ticket: "0037"
status: complete
---

# 0037: Domain Errors as Problem Details Implementation Plan

## Changes After Review

The rest of this plan describes the code as it is after both review rounds.
The "Review round 1 fixes" and "Review round 2 fixes" sections of
`meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md`
record the tests and commands.

Round 1 (`meta/reviews/prs/0037-domain-errors-as-problem-details-review-1.md`):

- `DependencyError` takes an optional `reason` and an optional `fields`
  mapping, for what has no exception to chain (0040, 0041). The handler
  logs both; neither reaches the body.
- A bare `DependencyError`, or a direct subclass, is `503` like
  `DependencyUnavailable`, through its own `ERROR_HANDLERS` entry.
- The no-HTTP test walks subpackages (`pkgutil.walk_packages`).
- The README row and design 5.3's row are split by dependency: OpenSearch
  `503`; Ollama `503` / `504` / `502`.
- Design 5.4 adds the reservation's `409`, a subclass for 0039's
  outcome-unknown write, the `__context__` fallback and `null`.
- A test raises `from` an exception other than the one being handled.

Round 2 (`meta/reviews/prs/0037-domain-errors-as-problem-details-review-2.md`):

- `fields` is logged as one object, `context`, instead of being spread
  into the line. A key such as `name` or `message` no longer turns the
  `503` into a `500`, and none can replace `request_id`, `event` or the
  handler's own keys. Each key is still redacted by its name.
- Design 5.4 and the README describe `context`, and say `reason` is free
  text with only the pattern scrubbing, so it never holds a document,
  summary or client value. The README scopes "logged once" to business
  endpoints.
- A test runs the import check on a temporary package whose subpackage
  imports `fastapi`, so the recursion is tested.
- The context and chained-cause tests check the body and the masked email.
- The `503` handler is bound once and used for both of its entries.

## Overview

Services need a way to say "not found", "conflict" and "a dependency let us
down" without knowing about HTTP. This ticket adds:

- **Five domain errors** in a new module, `app/services/errors.py`, with no
  FastAPI or Starlette imports:
  - `NotFound(detail)` → `404`
  - `Conflict(detail)` → `409`
  - `DependencyUnavailable(dependency)` → `503`
  - `DependencyTimeout(dependency)` → `504`
  - `DependencyFailed(dependency)` → `502`

  The three dependency errors share a base, `DependencyError`, which holds
  the dependency's name, an optional `reason` and optional log `fields`. A
  service raises one `from` the library's exception.
- **Their handlers in `ERROR_HANDLERS`** (`app/api/errors.py`), each building
  its body with `problem_response`:
  - `NotFound` and `Conflict` return the detail they were given, which is a
    constant string written by the service (`Client not found`, `A client
    with this email already exists`). They aren't logged beyond the request
    line: they are the caller's outcome, not a fault.
  - The dependency errors return a fixed, generic detail with no host, URL,
    status, dependency name or exception text. Each is logged once, at
    `ERROR`, as `Dependency error`, with `dependency`, `status`, `cause`
    (`Type: message` of the exception it was raised from), `reason` and
    `context` (the `fields`), through the redaction filter, with the
    request's `request_id`. A bare `DependencyError` is `503`.
- **Design 5.4** says how services signal errors, which error each
  dependency's failures become, and that details are constant strings.
  Design 1.3, 6.1, 6.2 and 6.5 and the README's Errors section follow.

No route raises these errors yet. The repositories (0039), the summariser
(0041) and the endpoints (0040, 0043) raise them and declare the statuses
in their `responses`.

Under CLAUDE.md rule 3, as amended for `/orchestrate`:

- **Phase 1 is tested first.** The agent records the baseline, writes the
  failing unit and component tests, runs them through `make`, and keeps the
  output. No file under `app/` changes in this phase.
- **Phase 2** is the code and the documentation, worked on until
  `make check` and `make test-integration` pass.
- **No phase is configuration checked by commands.** Everything in this
  ticket is code with tests. The commands that are recorded are the
  baseline, the red run, the green run, the integration run and one `grep`
  (acceptance criterion 3, which the unit test also covers).

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md`.

**Recording rule.**

- Save each command's output, stdout and stderr merged, to its own new file
  under the session scratchpad (`$S/out/NN-<name>.txt`, with `NN` a running
  number). Never overwrite or append to an earlier file; a helper that
  refuses to write to an existing file does this (as `$S/lib.sh` did in
  0036). A rerun gets a new number.
- Paste a validation block only from one of these files, unchanged, or
  trimmed with a note saying where. Name each block's file in the
  validation, so a reviewer can compare the two.
- Record integration runs in full. Never shorten them with `tail`; if a
  long output must be shortened, filter it with `grep -v` and say so. 0036
  lost a failing run's cause to `tail -4`.

## Current State Analysis

- **`app/api/errors.py`** has `problem_response(status, detail, headers,
  **extensions)`, the one body builder; the `HTTPException`,
  `RequestValidationError` and `Exception` handlers; and `ERROR_HANDLERS`,
  typed `dict[int | type[Exception], Callable[[Request, Any],
  Coroutine[Any, Any, Response]]]`. It has no logger.
- **`app/main.py:57`** passes `ERROR_HANDLERS` to `Api(exception_handlers=...)`,
  so every router, the business routers included, gets them.
- **`app/services/`** holds `health.py` only. It imports `app.bootstrap`
  modules and no FastAPI or Starlette, directly or through its imports
  (probed, below).
- **`app/api/middleware.py`:** `RequestIdMiddleware` is the outermost layer.
  It sets `REQUEST_ID` for the request, logs `Unhandled error` only for an
  exception that escapes after a response started, and logs one
  `Request handled` line with the status.
- **Logging:** the redaction filter scrubs the message and every context
  string (emails masked as `j***@neviswealth.com`, URL user info redacted).
  Hosts aren't redacted, by design (6.5). `services/health.py` already
  formats a cause as `f"{type(error).__name__}: {error}"` for its
  `Dependency down` line.
- **Tests:** `tests/component/conftest.py` has the `app`, `client` and
  `logs` fixtures; `logs` configures the real JSON handler with redaction
  and returns the parsed lines. `tests/component/test_errors.py` adds test
  routes with `app.add_api_route` in an autouse fixture.
- **Counts on `base/after-0028` (probed):** unit 502, component 102,
  integration 43.

### Key Discoveries

- **Starlette finds a handler by walking `type(exc).__mro__`**
  (`starlette/_exception_handler.py`, `_lookup_exception_handler`, Starlette
  1.10.0, FastAPI 0.165.0). So a subclass a later ticket adds (say, an
  "outcome unknown" save timeout under `DependencyUnavailable`, which 0032
  suggests for 0039) gets its parent's handler with no new entry.
- **Handlers for classes other than `Exception` run in
  `ExceptionMiddleware`,** inside the routing stack, so the response goes
  back through `RequestIdMiddleware` normally: it gets `X-Request-ID`, the
  record gets `request_id`, and the request line logs the status. Only
  `Exception` goes to `ServerErrorMiddleware`.
- **opensearch-py's exception text holds the host** (probed in the `tools`
  image): `str(ConnectionError("N/A", "Cannot connect to host
  opensearch.internal:9200 for jane.doe@neviswealth.com",
  OSError("refused")))` is `ConnectionError(Cannot connect to host
  opensearch.internal:9200 for jane.doe@neviswealth.com) caused by:
  OSError(refused)`. `RequestError(400, "illegal_argument_exception",
  {...})` is `RequestError(400, 'illegal_argument_exception')`. This is why
  the body's detail is fixed and the text goes only to the log.
- **`app.services.health` pulls in no `fastapi` or `starlette` module**
  (probed: importing it leaves none in `sys.modules`), so the "no HTTP in
  services" test can cover every module in `app/services`, transitively.
- **Which error each dependency's failures become** is already fixed:
  - OpenSearch, every failure → `DependencyUnavailable` (`503`): a refused
    connection, a timeout, any status, its `400` "Model not ready yet"
    (`RequestError`) and its `500` in the restart window included (design
    1.3, 3.2; 0032). A timeout is "outcome unknown"; that is the service's
    concern (0040, 0043), not the handler's.
  - Ollama: unreachable → `DependencyUnavailable` (`503`); a timeout →
    `DependencyTimeout` (`504`); any error answer (`404`, `400`, `500`), or
    an unusable one → `DependencyFailed` (`502`) (3.3; 0033).

  So `DependencyTimeout` and `DependencyFailed` are Ollama's alone; design
  5.4 says so, so 0039 doesn't map an OpenSearch timeout to `504`.
- **The 0028 review** suggested domain exceptions in `ERROR_HANDLERS` and a
  sentence in design 5.4, and (on `app/api/errors.py:48`) that details be
  constant strings. Both go in 5.4.

## Desired End State

- `app/services/errors.py` defines the five errors and `DependencyError`,
  importing only from the standard library (`Mapping`, `Any`).
- `ERROR_HANDLERS` maps each to its status through `problem_response`.
- A route that raises any of them answers with its status, problem+json,
  and `X-Request-ID`. A dependency error's body never holds its cause's
  text; its one `ERROR` line holds the cause, redacted.
- A unit test fails if any module in `app/services` imports `fastapi` or
  `starlette`, even indirectly.
- Design 5.4 records how services signal errors; `make check` and
  `make test-integration` pass.

## What We're NOT Doing

- **No raising.** No repository, summariser, service or route raises the
  new errors yet: 0039 maps OpenSearch's exceptions, 0041 Ollama's, and
  0040 and 0043 add the routes and their `responses`.
- **No mapping helpers** from opensearch-py or httpx exceptions. Each
  caller knows its own cases (0032: a reservation's `ConflictError` is the
  `409`, a client's is a `503`).
- **No `Retry-After`** on the `503`. Not asked for; a `503` from a fault
  has no known retry time.
- **No traceback in the `Dependency error` line.** The ticket asks for the
  cause as `Type: message`; the request ID ties the line to the request.
- **No shared OpenAPI `responses` constants.** `document_problems` already
  rewrites any declared error response to problem+json (0030); the
  endpoint tickets declare theirs.
- **No change to `/health`,** which keeps its own `503` and its `WARNING`
  `Dependency down` lines.
- **No change to `HTTPException`'s handler.** It still sends its detail as
  given; services no longer need it, and 5.4 says details are constants.
- **No simplify, review or ticket-closing steps** in this plan. The
  orchestrator runs those.

## Implementation Approach

Two phases:

1. **Tests first.** Record the baseline. Write the unit and component tests
   and run them red through `make`.
2. **The code and the docs.** The errors module, the handlers, the design
   and the README, until `make check` and `make test-integration` pass.

### Sketches

`app/services/errors.py`:

```python
from collections.abc import Mapping
from typing import Any


class NotFound(Exception):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class Conflict(Exception):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class DependencyError(Exception):
    def __init__(
        self,
        dependency: str,
        reason: str | None = None,
        fields: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(dependency)
        self.dependency = dependency
        self.reason = reason
        self.fields = dict(fields or {})


class DependencyUnavailable(DependencyError):
    pass


class DependencyTimeout(DependencyError):
    pass


class DependencyFailed(DependencyError):
    pass
```

`app/api/errors.py` (additions):

```python
import logging

from app.services.errors import (
    Conflict,
    DependencyError,
    DependencyFailed,
    DependencyTimeout,
    DependencyUnavailable,
    NotFound,
)

Handler = Callable[[Request, Any], Coroutine[Any, Any, Response]]
logger = logging.getLogger(__name__)


def refusal(status: int) -> Handler:
    async def handle(request: Request, exc: NotFound | Conflict) -> Response:
        return problem_response(status, exc.detail)

    return handle


def dependency_error(status: int, detail: str) -> Handler:
    async def handle(request: Request, exc: DependencyError) -> Response:
        cause = exc.__cause__ or exc.__context__
        logger.error(
            "Dependency error",
            extra={
                "dependency": exc.dependency,
                "status": status,
                "cause": None if cause is None else f"{type(cause).__name__}: {cause}",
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
```

### Routine decisions

- **Module and names as the ticket gives them,** plus `DependencyError`,
  the base the dependency handler is typed on. `NotFound` and `Conflict`
  get no shared base: nothing would use it.
- **The HTTP status lives in `app/api/errors.py`, not on the error
  classes,** so services carry no HTTP knowledge at all (0028 review).
- **Handler factories** (`refusal`, `dependency_error`), one entry per
  class in `ERROR_HANDLERS`, relying on Starlette's MRO lookup for future
  subclasses. A table keyed on `type(exc)` was the alternative; it misses
  subclasses.
- **The generic details:** `503` `A dependency is unavailable`, `504` `A
  dependency timed out`, `502` `A dependency failed`. They don't name the
  dependency: the ticket rules out internal details, and the log has it.
  `/health`'s own `503` keeps `A dependency is down`.
- **The cause** is `exc.__cause__`, or `exc.__context__` when a service
  forgot `from`, so a cause raised inside an `except` is never lost; `null`
  when there is none. Formatted as `Type: message` like `/health`'s
  `reason`, so the redaction filter scrubs it as a string.
- **The log line:** logger `app.api.errors`, event `Dependency error`,
  context `dependency`, `status`, `cause`, `reason`, and the error's
  `fields` nested under `context`. `NotFound` and `Conflict` aren't
  logged: the request line already records the `404` or `409`.
- **Tests in new files** (`tests/unit/test_domain_errors.py`,
  `tests/component/test_domain_errors.py`), so the red run's collection
  error doesn't take 0028's tests in `test_errors.py` down with it.
- **The no-HTTP test is transitive and covers every module in
  `app/services`:** a subprocess imports each (found with `pkgutil`) and
  lists any `fastapi` or `starlette` module in `sys.modules`. A direct-import
  scan of the source was the alternative; it misses an import through
  `app.api`. The test also asserts that `errors` and `health` were found,
  so an empty discovery can't pass.
- **One integration run** after Phase 2: `ERROR_HANDLERS` reaches every
  app `create_app` builds, the integration lifespan test included.
- **README:** one row in the Errors table and one sentence on the log line.
  The endpoint tickets add their own `404`/`409` rows.

## Phase 1: Baseline and the tests (tests first)

### Overview

Record the baseline, then write the tests and run them red through `make`.
No file under `app/` changes in this phase.

### Changes Required

#### 1. Baseline (validation, "Before")

- `git status --porcelain` is empty apart from this plan, and the branch is
  `ticket/0037-domain-errors-as-problem-details`.
- The counts: `docker compose run --rm -T tools pytest -m <suite>
  --collect-only -q | tail -1` for `unit`, `component` and `integration`
  gives 502, 102 and 43. (Here `tail -1` is part of a collection count, not
  a test run.)
- `make check` passes.
- `grep -rnE "^\s*(from|import) (fastapi|starlette)" app/services` finds
  nothing (exit 1).

#### 2. `tests/unit/test_domain_errors.py` (new)

- `test_not_found_and_conflict_keep_their_detail`, parametrised over
  `NotFound` and `Conflict`: `error.detail` and `str(error)` are the detail.
- `test_dependency_errors_keep_the_dependency`, parametrised over the three
  dependency errors: each is a `DependencyError`, and `error.dependency` and
  `str(error)` are the name.
- `test_the_services_import_nothing_from_fastapi_or_starlette`: runs
  `sys.executable -c` with a script that imports every module of
  `app.services`, subpackages included (`pkgutil.walk_packages`), and
  prints the names found and any `sys.modules` entry whose top-level
  package is `fastapi` or `starlette`. Asserts exit 0,
  `app.services.errors` and `app.services.health` among the qualified
  names, and no such module. Both import tests share one helper,
  `imports_of`.
  `test_the_import_check_finds_fastapi_in_a_subpackage` runs the same
  script on a temporary package whose `sub.leaf` imports `fastapi`, and
  expects it found.

The review rounds add further unit and component tests (Changes After
Review; the validation lists them).

#### 3. `tests/component/test_domain_errors.py` (new)

An autouse fixture adds test routes to the component `app`, as
`test_errors.py` does:

- `/test/domain/{name}` raises a fresh error from a table:
  `not-found` → `NotFound("Client not found")`, `conflict` →
  `Conflict("A client with this email already exists")`, `unavailable` →
  `DependencyUnavailable("opensearch")`, `timeout` →
  `DependencyTimeout("ollama")`, `failed` → `DependencyFailed("ollama")`,
  `base` → `DependencyError("opensearch")` (review round 1).
- `/test/domain/caused` raises `opensearchpy.ConnectionError("N/A",
  "Cannot connect to host opensearch.internal:9200 for
  jane.doe@neviswealth.com", OSError("refused"))` and, in its `except`,
  `DependencyUnavailable("opensearch") from error`.
- `/test/domain/context` does the same without `from`.

Tests:

- `test_each_domain_error_becomes_its_problem`, parametrised over the six
  names (with `logs`; `base` raises a bare `DependencyError`, `503` like
  `unavailable`): status; `content-type` is
  `application/problem+json`; the whole body equals `{"type":
  "about:blank", "title": ..., "status": ..., "detail": ...}` with
  `Not Found`/`Client not found`, `Conflict`/`A client with this email
  already exists`, `Service Unavailable`/`A dependency is unavailable`,
  `Gateway Timeout`/`A dependency timed out`, `Bad Gateway`/`A dependency
  failed`; `X-Request-ID` is set. The `ERROR` lines: none for
  `not-found` and `conflict`; exactly one for each dependency error, logger
  `app.api.errors`, event `Dependency error`, its `dependency` and
  `status`, `cause` `null`, and `request_id` equal to the response's
  `X-Request-ID`. No `Unhandled error` line in any case.
- `test_a_dependency_error_keeps_its_cause_out_of_the_body` (`caused`):
  `503` with the generic body; the response text holds none of
  `opensearch`, `9200`, `jane`, `neviswealth`, `ConnectionError`,
  `refused`. The one `ERROR` line's `cause` starts with `ConnectionError:`,
  holds `opensearch.internal:9200` and `j***@neviswealth.com`, and not
  `jane.doe`. The `Request handled` line comes after it, with status `503`.
- `test_a_cause_raised_without_from_is_still_logged` (`context`): the
  `ERROR` line's `cause` holds `opensearch.internal:9200`.

### Success Criteria

#### Automated Verification

- [x] `git status --porcelain app/` is empty at the end of the phase.
- [x] **Red run** (validation, Phase 1):
  - `make test-unit` exits 2: both new files fail to collect
    (`ModuleNotFoundError: No module named 'app.services.errors'`). Show
    the rest with `docker compose run --rm -T tools pytest -m unit
    --continue-on-collection-errors`: every other unit test passes.
  - `make test-component` exits 2 for the same reason; the same
    `--continue-on-collection-errors` run shows every other component test
    passing.
  - `make lint` passes.
  - `make typecheck` fails only on the missing `app.services.errors`
    module in the two new test files.

---

## Phase 2: The code and the docs

### Overview

Make Phase 1's tests pass, then bring the design and the README up to date.

### Changes Required

#### 1. Code

- **New `app/services/errors.py`**, as sketched.
- **`app/api/errors.py`:** the import, `Handler`, `logger`, `refusal`,
  `dependency_error`, `dependency_unavailable` and the six new
  `ERROR_HANDLERS` entries, as sketched. `ERROR_HANDLERS`' type uses `Handler`. Nothing else changes.

#### 2. Design (`meta/research/2026-12-01-search-api-architecture.md`)

- **5.4:** a new paragraph after "Every body is built by one helper ...":
  services signal errors by raising the domain errors in
  `app/services/errors.py`, never `HTTPException`; the module imports
  nothing from FastAPI or Starlette (a unit test checks, transitively).
  Handlers in `ERROR_HANDLERS` map `NotFound` → `404` and `Conflict` →
  `409` with the detail they carry, and `DependencyUnavailable` → `503`,
  `DependencyTimeout` → `504`, `DependencyFailed` → `502` with a fixed,
  generic detail (the three strings); any other `DependencyError` is `503`.
  Details are constant strings, never values from the request or exception
  text (0028 review). A dependency error is raised `from` the library's
  exception and logged once by its handler at `ERROR` as `Dependency
  error`, with `dependency`, `status`, `cause` (`Type: message`; the
  `__context__` fallback; `null`), `reason` and `context`, through
  redaction. `reason` is free text with only the pattern scrubbing, so it
  never holds a document, summary or client value; `fields` go under
  `context`, each key redacted by its name. Which error a failure becomes:
  every OpenSearch failure, a timeout and its `400`/`500` answers included,
  is `DependencyUnavailable` (1.3, 0032), except the reservation's `409`
  (3.1, 5.6); Ollama's are the three of 3.3 (0033). A subclass may take
  its own path and keep its status (0039). A route declares the statuses it can return in
  `responses`, which `document_problems` documents as problem+json.
- **1.3:** "The error is logged with context" gains "(5.4)".
- **6.1:** `services/errors.py  # the domain errors and nothing else; no
  FastAPI imports (5.4)`; `api/errors.py`'s comment gains "the domain
  error handlers".
- **6.2:** the Services bullet gains: "They signal failures by raising the
  domain errors (5.4), never `HTTPException`."
- **6.5:** after the `Unhandled error` sentences: "A dependency error is
  logged once by its handler, at `ERROR` as `Dependency error` (5.4); its
  response isn't an unhandled error, so no traceback is logged."

#### 3. README (Errors section)

- Two table rows before "An unexpected error", split by dependency:
  "OpenSearch fails during a request on a business endpoint (unreachable,
  a timeout or an error) | `503`, with a generic detail" and "Ollama fails
  during a request on a business endpoint | `503` unreachable, `504` timed
  out, `502` an error, with a generic detail". Design 5.3's row is split
  the same way.
- After the `Unhandled error` paragraph: "A dependency failure during a
  request on a business endpoint is logged once, at `ERROR` as `Dependency
  error`, with the dependency, the status, the cause, the request's
  `request_id`, any `reason` the error carries, and its extra fields as one
  `context` object", with the redaction of each and the `reason` rule.

### Success Criteria

#### Automated Verification

- [x] `make check` passes, coverage at least 90% (expected 100%).
- [x] `make test-integration` passes (43), recorded in full.
- [x] Counts: unit 508 (502 + 2 + 3 + 1), component 110 (102 + 5 + 1 + 1),
      integration 43. If the implementation splits or merges cases, the
      validation states the new counts and why. (Phase 2 gave component
      109; after the review rounds, unit 510 and component 113.)
- [x] `grep -rnE "^\s*(from|import) (fastapi|starlette)" app/services`
      finds nothing (exit 1), recorded (acceptance criterion 3).
- [x] `grep -n "Dependency error" README.md
      meta/research/2026-12-01-search-api-architecture.md` lists the
      README sentence and design 5.4 and 6.5.
- [x] `git status --porcelain` shows only this ticket's files: the plan,
      the validation, `app/services/errors.py`, `app/api/errors.py`, the
      two test files, the design and the README.

#### Manual Verification

- [x] None. No route raises the errors yet; 0040 and 0043 check them end
      to end.

---

## Testing Strategy

### Unit Tests

- Each error keeps what it was given; the dependency errors share
  `DependencyError`.
- No module in `app/services` pulls in `fastapi` or `starlette`, even
  through another import.

### Component Tests

- Each error answers with its status, RFC 9110 title, detail and
  `X-Request-ID`, as problem+json.
- Dependency errors log exactly one `ERROR` line with the request ID;
  `404`/`409` log none; nothing logs `Unhandled error`.
- A cause holding a host and an email stays out of the body; the log line
  holds the host and the masked email, not the address.
- A cause raised without `from` is still logged.

### Integration Tests

- Unchanged. They run to show the new handlers don't affect the lifespan.

### Manual Testing Steps

- None (see Phase 2).

## Performance Considerations

- None. The handlers run only on an error; one log line per dependency
  error.

## Migration Notes

- None. No setting, mapping or contract change for existing endpoints.

## References

- Ticket: `meta/tickets/0037-domain-errors-as-problem-details.md`
- Epic: `meta/tickets/0031-step-3-write-flows.md` (Drafting Notes: services
  raise domain errors)
- Review: `meta/reviews/prs/0028-problem-details-errors-review-1.md`
  (General Findings, Architecture; the `app/api/errors.py:48` comment)
- Spikes: `meta/notes/2026-12-08-0032-opensearch-write-path-behaviour.md`
  (Outcomes table; "What the follow-up tickets take from this"),
  `meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md` (error
  table)
- Run log: `meta/notes/unattended-run-log.md` (0035 and 0036 process
  notes: per-run output files, no `tail` on integration runs)
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.3, 3.1,
  3.2, 3.3, 5.3, 5.4, 6.1, 6.2, 6.5)
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`,
  `meta/decisions/ADR-0001-python-fastapi-stack.md`
- Code: `app/api/errors.py:70-76`, `app/main.py:55-59`,
  `app/services/health.py:38-49`, `tests/component/conftest.py`,
  `tests/component/test_errors.py:23-42`
- Library: `starlette/_exception_handler.py` (`_lookup_exception_handler`),
  in the `tools` image
