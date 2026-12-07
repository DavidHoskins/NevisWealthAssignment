---
date: "2026-12-07T21:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0025"
pr_title: "JSON Logging"
status: complete
---

# 0025: JSON Logging

## Summary

- **Every api log line is now one JSON line on stdout**, ours, uvicorn's
  and the libraries', with `timestamp` (UTC, ISO 8601), `level`, `logger`,
  `event`, `request_id` (`null` until 0027) and the record's context
  fields as top-level keys. A record logged with an exception carries its
  traceback in `exception`.
- **`LOG_LEVEL`** (default `INFO`) is a validated setting: `DEBUG`, `INFO`,
  `WARNING`, `ERROR` or `CRITICAL`, any case. Anything else stops startup
  with an error naming `log_level`.
- **The loggers that write request bodies are capped** at `WARNING`, or at
  `LOG_LEVEL` if higher: `opensearch`, `opensearchpy.trace`, `httpx`,
  `httpcore`. Capping `opensearch` is a fix of fact: it is the
  opensearch-py logger that writes bodies (at `DEBUG`) and each request's
  URL (at `INFO`); `opensearchpy.trace` doesn't propagate to the root.
  Design 6.5 now says so.
- **0015 follow-ups (findings 6–8):** the startup check's tests pin exact
  messages, and the retry reason no longer repeats the exception's name.
- **Deviations from the plan:** a `DEBUG` start writes no `DEBUG` line,
  because nothing logs at `DEBUG` yet (the levels were shown by a probe);
  and a failed startup's traceback lands in `event`, not `exception`,
  because uvicorn logs Starlette's formatted traceback as the message. The
  same holds for a failed shutdown. The README and design 6.5 say so.

## Changes

### 1. The logging setup

`app/logging/__init__.py` (new, empty), `app/logging/setup.py` (new)

- **What:** `json_formatter()` builds python-json-logger's `JsonFormatter`
  with renamed fields (`level`, `logger`, `event`, `exception`),
  `timestamp=True`, `defaults={"request_id": None}`, and `color_message`
  reserved so uvicorn's ANSI copy of its message is dropped.
  `configure_logging(level)` puts one stdout handler with that formatter
  on the root at `level`; clears uvicorn's three loggers' handlers and sets
  them to propagate at `NOTSET`; and sets each body logger to
  `max(WARNING, level)`.
- **Why:** design 6.5 wants structured JSON lines so that redaction (0026)
  can work by key and request IDs (0027) can be attached. One root handler
  is the single place both will plug in. A child logger's level is the only
  filter its propagated records meet, hence `NOTSET` for uvicorn and
  `max(...)` for the capped loggers.
- **Effect:** all output goes through one handler; uvicorn's lines move
  from stderr to stdout (`docker compose logs` shows both). The library's
  own options are used; there is no custom formatter. Calling it twice
  leaves one handler.

### 2. The entry point

`app/asgi.py`

- **What:** `basicConfig` is gone. The module builds `Settings()`, calls
  `configure_logging(settings.log_level)`, then `create_app(settings)`.
- **Why:** uvicorn applies its own logging config before it imports the
  app, so a setup run at import overrides it, and the `Dockerfile`'s `CMD`
  stays unchanged (no `--log-config`). `create_app` runs in every unit and
  component test, so it stays free of process-wide side effects.
- **Effect:** a settings error happens before logging is set up, so it is
  pydantic's plain-text error, as before; the README says so.

### 3. `LOG_LEVEL`

`app/config.py`, `.env.example`

- **What:** `LogLevel` (a `Literal` of the five standard names, trimmed and
  upper-cased by a `BeforeValidator`) and `log_level: LogLevel = "INFO"`;
  `LOG_LEVEL=INFO` in `.env.example`.
- **Why:** ADR-0008: an invalid value stops startup and names the variable.
  `NOTSET`, `WARN`, `FATAL` and numbers are rejected.
- **Effect:** existing `.env` files keep working (the setting is optional).

### 4. The startup check's retry reason

`app/bootstrap/checks.py`

- **What:** `poll_until`'s reason is `str(error)` instead of
  `f"{type(error).__name__}: {error}"`.
- **Why:** opensearch-py's `TransportError.__str__` already starts with the
  class name, so the reason read `ConnectionError: ConnectionError(...)`
  (0015 finding 8).
- **Effect:** retry warnings and the timeout message read
  `last: ConnectionError(...)`. No integration test depended on the old
  text.

### 5. Tests

`tests/unit/conftest.py`, `tests/unit/test_logging.py` (new),
`tests/unit/test_config.py`, `tests/unit/test_asgi.py`,
`tests/unit/test_checks.py`

- **What:** an `isolated_logging` fixture saves and restores the root's and
  every logger's handlers, level, propagate and disabled flags.
  `test_logging.py` (15 tests) covers the line's fields, context as
  top-level keys, the `request_id` seam, the `exception` field, the level,
  the body-logger cap at both edges (with each logger's effective level),
  uvicorn's real `LOGGING_CONFIG` routed through the one handler with no
  `color_message` and nothing on stderr, and idempotence. `test_config.py`
  covers `LOG_LEVEL`'s accepted, normalised and rejected values;
  `test_asgi.py` the wiring at the entry point; `test_checks.py` pins the
  ready-status line, the timeout message and the retry reason (0015
  findings 6–8).
- **Why:** test first (CLAUDE.md rule 3).
- **Effect:** 252 unit and component tests, coverage 100%. Any later test
  that configures logging should use `isolated_logging`.

### 6. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`,
`meta/tickets/0026-log-redaction.md`

- **What:** the README's "Configuration" says how logs look, what
  `LOG_LEVEL` does, where tracebacks go (including the startup and
  shutdown case), why the body loggers stay at `WARNING`, and that a
  settings error is plain text. Design 6.1 gives `asgi.py`'s real order;
  6.5 the capped list with `opensearch` and the reason, UTC timestamps,
  the traceback rule and its startup/shutdown exception, and where the
  setup runs; 6.7 the `LOG_LEVEL` row. Ticket 0026 gains a requirement and
  a criterion: `Settings` uses `hide_input_in_errors=True`, since a
  settings error never reaches the log filter.
- **Why:** the docs match the code; 0026 builds on 6.5.
- **Effect:** none on code.

### 7. Ticket, plan and validation

- **Ticket** 0025: the capped list includes `opensearch`; the exception
  requirement notes the startup/shutdown case; `done`, all criteria ticked,
  AC2 with a note on the real-process `DEBUG` check.
- **Plan** `meta/plans/2026-12-07-0025-json-logging.md`: the Overview's
  traceback sentence matches the README; the Phase 3 box points to the
  deviations of commands 3 and 4; `complete`.
- **Validation** `meta/validations/2026-12-07-0025-json-logging.md`: every
  command and its output, and a final section for the second simplify
  pass with `make check` on HEAD.

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`; the
validation file records each with its exit code.

**Red run (Phase 1).** With no change under `app/` or to `.env.example`:
`make lint` failed only on ruff's `I001` for the import of the missing
`app.logging.setup` (after an `E501` in the new fixture was fixed);
`make typecheck` only on `log_level` and `app.logging.setup`; `make
test-unit` stopped at collection on `test_logging.py`, exit 2. With
`--continue-on-collection-errors`, exactly the 17 planned tests failed and
217 passed.

**Green runs.**

| When | Result |
|---|---|
| Phase 2 | `make check`: 252 passed, 100%, exit 0; `make test-integration`: 41 passed, exit 0 |
| After the first simplify | `make check`: 252 passed, 100%, exit 0 |
| Round 1 fixes | `make check`: 252 passed, 100%, exit 0 |
| HEAD (`c548dee`) | `make check`: 252 passed, 100%, exit 0 |

**Command checks on the dev stack (Phase 3).**

1. Before: all 36 api lines plain text.
2. After: all 17 api lines JSON; `Startup check passed`
   (`app.bootstrap.checks`), `Started server process` (`uvicorn.error`) and
   the `GET /docs` access line (`uvicorn.access`) present; no
   `color_message`. (AC4)
3. `LOG_LEVEL=DEBUG`: all lines JSON, no body-logger line below `WARNING`,
   no body line. **Deviation:** no `DEBUG` line, since nothing logs at
   `DEBUG` yet. A probe in the `runtime` image showed root, `app.*` and
   `uvicorn.*` at `DEBUG`, the body loggers at `WARNING`, and a `DEBUG`
   record written as JSON.
4. A failed start: exit 3, all stdout lines JSON. **Deviation:** the
   `StartupCheckError` traceback is in one `uvicorn.error` line's `event`,
   not in `exception`. opensearch-py's per-attempt warnings, logged with
   `exc_info`, do carry `exception`.
5. `LOG_LEVEL=VERBOSE`: exit 1, pydantic's plain-text error naming
   `log_level`. (AC3)

**Mutant (round 1).** With `opensearchpy.trace` removed from
`BODY_LOGGERS`, only that case of the body-logger test failed, on the new
effective-level assertion; with it restored, all five passed.

The dev stack's containers stopped once during implementation; the cause
wasn't found, and `make up` restored it.

## Review

Two rounds, over the architecture, code-quality, test-coverage,
correctness, security, standards and documentation lenses.

### Round 1: COMMENT, 1 major, 11 minor, 6 suggestions

`meta/reviews/prs/0025-json-logging-review-1.md`

Fixed:

- **The README said tracebacks go in `exception`** (major), but a failed
  start's traceback is in `event`. The README and design 6.5 now say that
  a record logged with an exception carries it in `exception`, and a failed
  startup is logged by uvicorn with it as text in `event`.
- **The README presented all output as JSON** (minor): it now says a
  settings error is plain text.
- **Design 6.1 gave `asgi.py`'s order wrong** (minor): now `Settings()`,
  `configure_logging(log_level)`, then `create_app(settings)`.
- **The `opensearchpy.trace` case passed without the cap** (minor): the
  test also asserts each logger's effective level, shown by the mutant
  above.
- **The only `# noqa` in the codebase** (minor): the test raises
  `ZeroDivisionError` directly.

Left as comments:

- **README wording on URLs** (minor): the body loggers' reason is accurate
  enough; design 6.5 has the full detail.
- **`isolated_logging` is subtle and relies on pytest's module name**
  (minor): it works and is tested by every logging test; moving it or
  tying it to `import_fresh` can come when 0026 adds filters.
- **Entry-point wiring tested with one value** (minor): a hard-coded level
  is unlikely, and `LOG_LEVEL`'s handling is covered in `test_config.py`.
- **Block-list of body loggers** (minor): the design's approach; an
  allow-list is a question for 0026.
- **Settings errors echo the input** (minor): tracked in 0026 as
  `hide_input_in_errors=True` (added in the closing change, see round 2).
- **Access lines carry unredacted query strings** (minor): 0026 and 0027,
  before any business route.
- **Suggestions** (the `LogLevel` lambda, `level: str`, a `json_handler()`,
  reserved keys, `datetime` extras, redacting rendered text in 0026):
  small, or for 0026.

### Round 2: COMMENT, no critical or major, 5 minor, 4 suggestions

`meta/reviews/prs/0025-json-logging-review-2.md`

The round 1 fixes were found correct. Fixed in the closing change
(documentation only):

- **A failed shutdown also puts its traceback in `event`** (minor): the
  README and design 6.5 now say "a failed startup or shutdown".
- **The plan's ticked Phase 3 box said "results as stated"** (minor): it
  now names the deviations of commands 3 and 4, and the Overview's
  traceback sentence matches the README.
- **The validation record stopped before `dc835b6`** (minor): "After
  simplify" points to the second pass, and a new section records it with
  `make check` on HEAD.
- **The settings-error echo wasn't tracked** (minor): ticket 0026 has a
  requirement and a criterion for `hide_input_in_errors=True`.

Left as comments:

- **`isolated_logging` drops pytest's session-level handlers** (minor):
  with `--log-file` or `--log-cli-level`, output stops after the first
  test that uses it. Nothing in the `Makefile` uses those options, and
  caplog keeps working.
- **Startup and shutdown tracebacks in `event`** (follow-up of the round 1
  major): logging the error in the lifespan before re-raising would add
  an `exception` field but duplicate the traceback. Documented instead.
- **Suggestions** (merge the README's settings-error sentence, say
  `request_id` is `null` for now, one `except` for both retry branches):
  cosmetic, or for 0026 and 0027.

## Commits on the branch

| Commit | Message |
|---|---|
| `82a30e2` | Add approved plan for ticket 0025 |
| `0620387` | Log every record as one JSON line at LOG_LEVEL (ticket 0025) |
| `64961ab` | Document JSON logging and LOG_LEVEL, tick 0025 plan |
| `5b06af9` | Address round 1 review of ticket 0025 |
| `dc835b6` | Simplify isolated_logging teardown (ticket 0025) |
| `c548dee` | Add round 2 review of ticket 0025 |

The closing commit adds this document and the run log, makes the round 2
documentation fixes, adds `hide_input_in_errors` to ticket 0026, and closes
the ticket and the plan.
