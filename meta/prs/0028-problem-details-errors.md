---
date: "2026-12-07T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0028"
pr_title: "Problem Details Errors"
status: complete
---

# 0028: Problem Details Errors

> **Not merged.** Review round 3 still had one major finding, and it is a
> documentation error, not a code one. The plan's Key Discoveries said
> invalid UTF-8 (`\xff\xfe`) gives `json_invalid`. In fact `\xff\xfe` is a
> UTF-16 byte-order mark with no content, which `json.loads` reads as an
> empty document. Genuinely invalid UTF-8 goes through FastAPI's own
> `HTTPException(400, "There was an error parsing the body")`. Both are a
> problem+json `400` that echoes nothing, so every acceptance criterion
> holds. The sentence is **fixed in this close-out but not re-reviewed**.
>
> Under the unattended rule, this branch is not merged into
> `base/after-0026`. The new base is **`base/after-0028`**, created from
> this branch and stacked on `base/after-0026`. `master` is unchanged.
> Later tickets branch from `base/after-0028` and merge into it.
>
> **Recommendation: accept it.** The code hasn't changed since round 2,
> `make check` passes, and the only open major was a wrong sentence in the
> plan, now corrected.

## Summary

- **Every error is RFC 9457 `application/problem+json`**, with `type`
  (`about:blank`), `title`, `status` and `detail`. `404`, `405` (with
  `Allow`), any `HTTPException` (with its headers) and `500` included.
- **Standard status codes instead of FastAPI's `422` for everything:**
  malformed JSON gives `400`; a body whose `Content-Type` is missing or
  isn't JSON gives `415`, which wins over `400`; a validation failure stays
  `422`, with `errors: [{"loc", "msg"}]` and no `input` or `ctx`.
- **No body echoes a submitted value, exception text or a traceback.** A
  `500` has the fixed detail `An unexpected error occurred`.
- **The `500` is logged once**, by `RequestIdMiddleware`, as `Unhandled
  error` with the traceback and the request ID. uvicorn's `Exception in
  ASGI application` line, with its `null` `request_id`, is gone.
- **One helper, `problem_response`,** builds every body, for 0029's `401`
  and step 3's `404`/`409`/`502`-`504` and the `/health` `503`.
- **The OpenAPI schema** documents `400`, `415` and `422` as `Problem` and
  `ValidationProblem`; FastAPI's `HTTPValidationError` is removed.
- **Three review rounds,** each with one major, all documentation. Rounds
  1 and 2 fixed; round 3 fixed here, not re-reviewed (above).

## Changes

### 1. The handlers

`app/api/errors.py` (new)

- **What:** `PROBLEM_JSON`; the models `Problem`, `FieldError` and
  `ValidationProblem`; `problem_response(status, detail, headers=None,
  **extensions)`; `is_json`, FastAPI's own JSON rule (`application/json`
  or `application/*+json`, parameters allowed); the handlers `http_error`,
  `validation_error` and `server_error`, mapped in `ERROR_HANDLERS`; and
  `document_problems(schema)`, which rewrites the OpenAPI error responses.
  `validation_error` returns `415` when a body error comes with a
  non-JSON `Content-Type`, then `400` for `json_invalid`, then `422`.
- **Why:** design 5.3 and 5.4, principle 6, ADR-0001's later changes.
  FastAPI 0.165 never returns `415`, and its `422` echoes the raw body
  (plan, Key Discoveries), so the mapping is done in the validation
  handler, which covers every route and router with nothing per route.
- **Effect:** every later route's errors come out in this format. The
  handlers go to the `FastAPI` constructor, so they type-check under
  strict mypy.

### 2. The app

`app/main.py`

- **What:** `create_app` passes `exception_handlers=ERROR_HANDLERS`.
  `Api.openapi()` runs `document_problems` once on FastAPI's cached schema.
- **Why:** one place for the handlers and the schema rewrite.
- **Effect:** `/openapi.json` and `/docs` show the problem responses.

### 3. The middleware

`app/api/middleware.py`

- **What:** an exception that reaches `RequestIdMiddleware` after a
  response has started is logged at `ERROR` as `Unhandled error` and not
  re-raised. One raised before any response still propagates.
- **Why:** `REQUEST_ID` is still set there, and it is the one place that
  both logs the exception and stops uvicorn's duplicate `null`-ID line.
- **Effect:** a `500` gives one log line with the ID, before `Request
  handled`. 0027's open note about the `null` ID is closed.

### 4. Tests

`tests/component/test_errors.py` (new), `tests/unit/test_errors.py`
(new), `tests/component/conftest.py`, `tests/component/test_app.py`,
`tests/component/test_request_id.py`, `tests/unit/test_middleware.py`

- **What:** component tests for each case through test routes: `400`
  (three bodies), `415` (six forms, `415` before `400`), accepted JSON
  media types, `422` with `loc` and `msg` only, an empty JSON body, three
  no-echo cases, a query `422`, `404`, `405` with `Allow`, an
  `HTTPException`'s headers, the generic `500`, the single `Unhandled
  error` line with the ID and redacted traceback, and the OpenAPI schema.
  Unit tests for `problem_response`, the `422` title, `is_json` and the
  middleware. The `output` and `logs` fixtures moved to the component
  `conftest.py`; `test_request_id.py`'s `request_lines` now also requires
  `Request handled`, and its `500` test uses the shared `client`.
- **Why:** test first (CLAUDE.md rule 3).
- **Effect:** 474 unit and component tests, coverage 100%.

### 5. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`,
`meta/decisions/ADR-0001-python-fastapi-stack.md`

- **What:** the README has an "Errors" section: the format, the status
  table, the no-echo rule, the `Unhandled error` line and `/docs`. Design
  5.3 has the `415` row with `application/*+json`, and what FastAPI 0.165
  does itself; 5.4 the title, `errors` items, the helper and the OpenAPI
  schema; 6.1 `errors.py`'s role; 6.5 the middleware's logging; 7.2 the
  `415` wording. ADR-0001's later changes cover a missing `Content-Type`.
- **Why:** the docs match the code.
- **Effect:** none on code.

### 6. Ticket, plan and validation

- **Ticket** 0028: `review`, not `done`, since it isn't merged. All four
  criteria ticked.
- **Plan** `meta/plans/2026-12-07-0028-problem-details-errors.md`:
  corrected after each review round, round 3 in this close-out;
  `complete`.
- **Validation** `meta/validations/2026-12-07-0028-problem-details-errors.md`:
  every command and its output, the simplify pass, each round's fixes and
  the close-out `make check`.

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`; the
validation file records each with its exit code.

**Red run (Phase 1).** With no change under `app/`: `make lint` failed
only on ruff's `I001` for the missing module; `make typecheck` only on
`app.api.errors`; `make test-unit` stopped at collection, exit 2. With
collection errors allowed, the one new middleware test failed and every
other unit test passed; 22 component tests failed and 32 passed (the
three accepted-media-type cases, `test_request_id.py`'s 27 and
`test_app.py`'s other two), as planned.

**Green runs.**

| When | Result |
|---|---|
| Phase 2 | `make check`: 474 passed, 100%, exit 0; `make test-integration`: 41 passed |
| Simplify | `make check`: 474 passed, 100%, exit 0 |
| Round 1 fixes | `test_request_id.py`: 27 passed; `make check`: 474 passed, 100%, exit 0 |
| Round 2 fixes | `make check`: 474 passed, 100%, exit 0 |
| Close-out | `make check`: 474 passed, 100%, exit 0 |

Phase 2 had two deviations, both in the validation: a mypy fix in the new
unit test, and `request_lines` in `test_request_id.py`.

**Command checks (Phase 3), before and after.**

1. `GET /no-such-path?q=john.doe@neviswealth.com` on the dev stack:
   `application/json` `{"detail":"Not Found"}` before; problem+json with
   `x-request-id` after. No `john` in the logs either time. (AC1)
2. `POST /openapi.json`: the same `allow`, and a problem+json `405` with
   `x-request-id` after. Every log line JSON.
3. A raising route under real uvicorn: before, `text/plain` and uvicorn's
   `Exception in ASGI application` line with `"request_id": null`; after,
   the generic problem+json `500`, one `Unhandled error` line with the
   header's ID and `RuntimeError: boom j***@neviswealth.com`, no uvicorn
   line, no `jane.doe`. (AC3)

## Review

Three rounds. Round 1 ran eight lenses; rounds 2 and 3 only those relevant
to what changed.

### Round 1: COMMENT, 1 major, 10 minor, 12 suggestions

`meta/reviews/prs/0028-problem-details-errors-review-1.md`

- **Design 5.3 said FastAPI echoes the body for malformed JSON**
  (major): it gives `input: {}`; only a non-JSON body is echoed. Fixed.
- **Fixed minors and suggestions:** the README's `500` logging and
  `/docs` sentences, the `415` detail naming only `application/json`
  (documented), ADR-0001 and 7.2's `415` wording, the plan's note on
  `test_request_id.py`, and the stale `raise_app_exceptions=False` in its
  `500` test, which hid a regression.

### Round 2: COMMENT, 1 major, 5 minor, 9 suggestions

`meta/reviews/prs/0028-problem-details-errors-review-2.md`

- **The plan still repeated round 1's echo claim** (major), in Current
  State Analysis and Phase 2 item 5. Fixed.
- **Fixed minors:** the acceptance-criteria table's "(unchanged)", the
  README `422` row covering only bodies, design 5.3's empty-body case, and
  design 6.5 on exceptions stopping at the outermost middleware.

### Round 3: COMMENT, 1 major, 1 minor, 1 suggestion

`meta/reviews/prs/0028-problem-details-errors-review-3.md`

Round 2's major was found resolved; only the correctness and
documentation lenses ran, since no code had changed.

- **`\xff\xfe` is not invalid UTF-8** (major): see the note at the top.
  Fixed in this close-out, not re-reviewed: the plan's Key Discoveries,
  its "A body error is always a `422`" (suggestion), and design 5.3's
  "`422` for every request-body problem" now name the read-error `400`.
  The test `test_malformed_json_returns_400[\xff\xfe]` is unchanged; it
  covers the BOM case, not invalid UTF-8.
- **README `422` row** (minor): now "Valid JSON, or a request parameter,
  that fails validation", so header and cookie parameters are covered.
  Fixed.

### Left open (minors and suggestions)

- **The 415 rule and the OpenAPI rewrite assume every body is JSON.** A
  Form or multipart route would get `415` and wrongly documented
  responses.
- **A non-string `HTTPException` detail** is rendered as a Python repr;
  `204`/`304` would get a body; an unregistered code raises in
  `HTTPStatus` and becomes a `500`.
- **`msg` and `loc` pass through.** pydantic's messages name the rule,
  not the value; step 3's validators must keep it that way.
- **The 422 schema and body have separate sources** (`FieldError` only
  feeds OpenAPI); `Lines` is imported from `conftest.py`.
- `json_invalid` from a `Json[...]` field, `HTTPValidationError`
  references outside `paths`, `is_json` with two slashes, a
  `RequestValidationError` without `type`, extensions overriding core
  members, and how services will signal `502`-`504` (decide before step
  3).

### Note for 0029

FastAPI reads and decodes the body before it runs dependencies. So
malformed JSON sent without an API key gets `400`, not `401`. A non-JSON
body without a key gets `401`. 0029 decides whether that order matters.

## Commits on the branch

| Commit | Message |
|---|---|
| `ffaa202` | Add approved plan for ticket 0028 |
| `b85fc97` | Return every error as RFC 9457 problem+json (ticket 0028) |
| `acfdaad` | Document problem details errors, tick 0028 plan |
| `2cec2ad` | Reuse PROBLEM_JSON in error component tests (ticket 0028) |
| `2d52156` | Add round 1 review of ticket 0028 |
| `482bb13` | Address round 1 review of ticket 0028 |
| `a84ca41` | Add round 2 review of ticket 0028 |
| `d9d8705` | Address round 2 review of ticket 0028 |
| `f5c64f0` | Add round 3 review of ticket 0028 |

The closing commit adds this document and the run log entry, fixes the
round 3 documentation finding, closes the plan, and sets the ticket to
`review`. It is not merged; `base/after-0028` is created from it.
