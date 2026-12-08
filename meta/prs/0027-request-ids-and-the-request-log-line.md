---
date: "2026-12-07T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0027"
pr_title: "Request IDs and the Request Log Line"
status: complete
---

# 0027: Request IDs and the Request Log Line

**Stacked branch.** `ticket/0027-request-ids-and-the-request-log-line` is
based on `base/after-0026`, not `master`, and merges into
`base/after-0026`. Ticket 0026 is unmerged pending the user (see
`meta/notes/unattended-run-log.md`).

## Summary

- **Every response carries `X-Request-ID`.** A client's ID is kept if it is
  1 to 64 letters, digits, `-` or `_` (a UUID qualifies; with several
  headers, the first); otherwise a new UUID4 is generated. A rejected value
  is never echoed or logged. `404`, `405` and `500` carry it too.
- **Every log line written during a request has the ID as `request_id`**;
  lines outside a request have `null`. A handler filter copies it from a
  context variable before redaction, so it goes through 0026's patterns
  like any context string.
- **uvicorn's access log is off,** because it wrote the query string. In
  its place, one `Request handled` line per request from
  `app.api.middleware`, at `INFO`, with `method`, `path` (no query string),
  `status` and `duration_ms`.
- **Deviations from the plan:** the component tests' `logs` fixture reads
  its own `StringIO` stream instead of `capsys` (the plan's version never
  saw the handler's output), and two 0026 tests that logged through
  `uvicorn.access` were moved to other loggers. Both are written up in the
  validation's "Deviations".

## Changes

### 1. The middleware

`app/api/__init__.py` (new, empty), `app/api/middleware.py` (new)

- **What:** `request_id(scope)` validates the incoming header with
  `fullmatch` against `[A-Za-z0-9_-]{1,64}` or generates a UUID4.
  `RequestIdMiddleware` is a pure ASGI middleware: for HTTP scopes it sets
  `REQUEST_ID`, sets `X-Request-ID` on the `http.response.start` message
  (replacing any set inside), records the status, and in `finally` logs
  `Request handled` and resets the variable. Other scopes (`lifespan`) pass
  through unchanged.
- **Why:** design 6.5. Pure ASGI rather than `BaseHTTPMiddleware`, so the
  context variable is set in the same task as the app call and reaches
  sync routes in the threadpool. Logging in `finally` covers a request
  whose app raises.
- **Effect:** one extra log line per request and a header on every
  response. The middleware logs chosen scalar fields, never the scope or
  headers (0026 review 3: a mapping walk would expand the scope,
  `query_string` included).

### 2. The app wraps the whole stack

`app/main.py`

- **What:** `Api(FastAPI)` overrides `build_middleware_stack()` to return
  `RequestIdMiddleware(super().build_middleware_stack())`; `create_app`
  builds `Api` in place of `FastAPI`. Its return type is unchanged.
- **Why:** the planning probe showed that in FastAPI 0.165 a middleware
  added with `add_middleware` sits inside `ServerErrorMiddleware`, so a
  `500` had no header and the middleware saw no status. Wrapping the built
  stack makes it outermost. 0028's `500` handler runs inside, with
  `REQUEST_ID` set.
- **Effect:** later middleware added with `add_middleware` sits inside the
  request-ID middleware and sees the ID.

### 3. The logging setup

`app/logging/setup.py`

- **What:** `REQUEST_ID: ContextVar[str | None]` (default `None`);
  `add_request_id(record)`, which returns a copy of the record with
  `request_id` from the variable unless the record already has one;
  `json_handler` adds it before the redaction filter. `configure_logging`
  gives `uvicorn.access` no handlers and `propagate = False`, which is what
  `--no-access-log` does; `UVICORN_LOGGERS` no longer lists it.
- **Why:** uvicorn decides per connection whether to write access lines
  from `uvicorn.access.hasHandlers()`. Turning it off here keeps it off
  however uvicorn is started, so the `Dockerfile`'s `CMD` is unchanged.
  The filter copies, as 0026's does, so other handlers (caplog) get the
  caller's record.
- **Effect:** no `uvicorn.access` line is ever written. Any code that
  wants the current request's ID reads `REQUEST_ID`. uvicorn's
  `Exception in ASGI application` line is written after the middleware has
  finished, so its `request_id` is `null` until 0028.

### 4. Tests

`tests/conftest.py`, `tests/unit/conftest.py`, `tests/component/conftest.py`,
`tests/component/test_request_id.py` (new), `tests/unit/test_middleware.py`
(new), `tests/unit/test_logging.py`, `tests/unit/test_redaction.py`

- **What:** `isolated_logging` and `is_pytest_handler` moved, unchanged,
  to `tests/conftest.py` so component tests can configure logging. The
  component `client` is built on a new `app` fixture so tests can add
  routes. `test_request_id.py` (27 tests) covers valid and invalid IDs on
  async and sync routes, one ID per request, the first of several headers,
  the request line's fields with `secret` in no output (AC3), `404`, `405`
  and `500`, and a path going through the redaction patterns.
  `test_middleware.py` (3 tests) covers non-HTTP scopes, a request with no
  response (status `null`, variable reset) and the header replacing one
  set inside. `test_logging.py` adds the context variable, `extra` winning,
  the access log being off (`hasHandlers()` false) and the filter order.
  Two 0026 tests logged through `uvicorn.access`, which no longer writes:
  one now uses `uvicorn`, the other (renamed
  `test_an_encoded_email_in_a_request_line_is_masked`) `app.example`.
- **Why:** test first (CLAUDE.md rule 3).
- **Effect:** 436 unit and component tests, coverage 100%.

### 5. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:** the README's "Configuration" describes the header, the
  validation rule, `request_id` on every line, the access log being off and
  the `Request handled` line. Design 6.5 gives the validation rule, the
  middleware's place outside `ServerErrorMiddleware`, the filter before
  redaction, the logger, event and fields, and how the access log is
  turned off; 6.1's `main.py` line mentions the middleware.
- **Why:** the docs match the code.
- **Effect:** none on code.

### 6. Closing documentation fixes (review round 1)

- **README:** a valid client ID that matches a redaction pattern comes back
  unchanged in the header but is logged as `[REDACTED]`; and the free-text
  caveat names a request path again (the logged `path` is client-chosen
  text, so a name in it is not redacted).
- **Validation:** the second red run's `$ make test-component ...` command
  line, which was missing, and a "Close-out" section with `make check`.
- **Plan:** the `logs` fixture's description matches the code (its own
  `StringIO`); `status: complete`.
- **Ticket:** `done`, all criteria ticked; AC4 notes that `make logs` was
  checked with `docker compose logs` without `-f`.

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`;
`meta/validations/2026-12-07-0027-request-ids-and-the-request-log-line.md`
records each with its exit code.

**Red runs (Phase 1).** With no change under `app/`: `make lint` failed
only on ruff's `I001` for the import of the missing `app.api.middleware`;
`make typecheck` only on `REQUEST_ID`, `add_request_id` and
`app.api.middleware`; `make test-unit` stopped at collection on
`test_logging.py` and `test_middleware.py`, exit 2. With
`--continue-on-collection-errors`, the other 384 unit tests passed, all 27
tests in `test_request_id.py` failed and the 3 in `test_app.py` passed.
After the `logs` fixture was fixed, the component red run was repeated
with the production changes stashed: the same 27 failures.

**Green runs.**

| When | Result |
|---|---|
| Phase 2 | `make check`: 436 passed, 100%, exit 0; `make test-integration`: 41 passed, exit 0 |
| After simplify | `make check`: 436 passed, 100%, exit 0 |
| Close-out | `make check`: 436 passed, 100%, exit 0 |

**Command checks on the dev stack (Phase 3),** before and after:

1. `curl '/no-such-path?q=john.doe@neviswealth.com&name=Jane+Roe'`. Before:
   no header, and the `uvicorn.access` line held `name=Jane+Roe`. After:
   the `404` has `x-request-id` (a UUID), no line holds `Roe`, `q=` or
   `john`, no `uvicorn.access` line, and one `Request handled` line with
   `/no-such-path`, `404` and the header's ID. (AC4)
2. `X-Request-ID: probe-0027`: after, returned as sent and on exactly one
   line, the request line.
3. `X-Request-ID: bad id!`: after, replaced by a new UUID, and `bad id` in
   no line.
4. Every line is JSON, `Startup check passed` once, and every line before
   the first request has `request_id` `null`. Before and after.

## Review

One round, over the architecture, code-quality, test-coverage,
correctness, security, documentation and standards lenses.

### Round 1: COMMENT, no critical or major, 6 minor, 10 suggestions

`meta/reviews/prs/0027-request-ids-and-the-request-log-line-review-1.md`

Fixed in the closing change (documentation only):

- **README: a pattern-matching ID is redacted in the logs** (minor): now
  stated.
- **README: the free-text caveat no longer named the path** (minor):
  restored.
- **Validation: the second red run had no command line** (minor): added.
- **Plan: the `logs` fixture still read `capsys`** (suggestion): fixed.

Left as comments:

- **`MutableHeaders(scope=message)` needs `headers`** (minor): optional in
  ASGI, but every Starlette and FastAPI response sets it, so it isn't
  reachable today.
- **`status` is recorded before the start message is sent** (minor): if
  the client went away, the request line still logs the status the app
  started, where design 6.5 says `null`. Open; see the run log.
- **Isolation of the ID tested only sequentially** (minor): a context
  variable set and reset in one task is per-request by construction; a
  concurrent test can come with the first real route.
- **Suggestions:** rename `Api` or `RequestIdMiddleware`, an
  `ACCESS_LOGGER` constant, `REQUEST_ID` in its own module, server-only IDs
  for audit-grade correlation, tighter `duration_ms`, replaced-header and
  1-character tests, and the renamed 0026 test's "request line". Naming
  and test tightening with no change in behaviour; `Api` and the
  middleware's name match design 6.1 and 6.5.

## Commits on the branch

Base: `base/after-0026`.

| Commit | Message |
|---|---|
| `dcebc0c` | Add approved plan for ticket 0027 |
| `0943f74` | Add request IDs and one request log line without the query (ticket 0027) |
| `7b86fd8` | Document request IDs and the request line, tick 0027 plan |
| `b191da9` | Simplify request ID component test (ticket 0027) |
| `ae30aab` | Add round 1 review of ticket 0027 |

The closing commit adds this document and the run log entry, makes the
round 1 documentation fixes, records `make check` in the validation, and
closes the ticket and the plan.
