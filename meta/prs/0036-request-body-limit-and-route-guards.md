---
date: "2026-12-08T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0036"
pr_title: "Request Body Limit and Route Guards"
status: complete
---

# 0036: Request Body Limit and Route Guards

**Stacked branch.**
`ticket/0036-request-body-limit-and-route-guards` is based on
`base/after-0028`, not `master`, and merges into `base/after-0028`.
Tickets 0026 and 0028 are unmerged pending the user (see
`meta/notes/unattended-run-log.md`). Step 3 of epic 0031, after 0035.

## Summary

- **New setting `REQUEST_BODY_MAX_BYTES`**, a positive integer, default
  262144 (256 KiB), above a compact body at the document limits (about
  242 KB, design 6.7; 0042 adds the check that it stays so).
- **A body over the limit gets `413` problem+json** with title and detail
  `Content Too Large` (RFC 9110), before it is parsed and before the key is
  checked. The request line logs `413` and the response carries
  `X-Request-ID`. Two layers:
  - `ContentLengthLimitMiddleware`, directly inside `RequestIdMiddleware`,
    refuses a declared `Content-Length` over the limit before routing, for
    any path, with or without a key.
  - FastAPI 0.165's own `max_body_size` counts a streamed (chunked) body as
    a route reads it; its `HTTPException(413)` goes through 0028's
    `http_error` handler.
- **OpenAPI documents the `413`** on every operation with a request body.
- **An allowlist test** over the real app's OpenAPI: every operation but
  `GET /health` must declare the `ApiKey` security.
- **API keys are checked however they are passed.** An `AfterValidator` on
  `ApiKeys` rejects an empty tuple and any empty or non-visible-ASCII key,
  from the environment or in code, with the same message. This closes
  0029's hole where an empty key passed in code matched a request with no
  header.
- **Known limits, documented:** a chunked body that no route reads isn't
  counted (uvicorn discards it); routes outside OpenAPI aren't covered by
  the allowlist test; no concurrency cap before auth.
- **Deviations from the plan:** the `Content-Length` check also strips
  leading zeros and compares digit counts before `int()` (review round 1,
  finding 5); the middleware has 8 unit tests, not 6, and unit is 502, not
  500. The plan's notes say so.

## Changes

### 1. The setting and the API key check

`app/config.py`, `.env.example`

- **What:** `request_body_max_bytes: PositiveInt = 262144`, after
  `api_keys`. `ApiKeys` gains `AfterValidator(_check_api_keys)`: a
  non-empty tuple whose every key fullmatches `[!-~]+`. `_parse_api_keys`
  now only splits and trims a string. `.env.example` lists
  `REQUEST_BODY_MAX_BYTES=262144` after `API_KEYS`.
- **Why:** the ticket. The limit is a setting rather than derived from
  `DOCUMENT_CONTENT_MAX_CHARS`, so that it is visible and set deliberately
  (ADR-0008). The key check was on string input only, so
  `Settings(api_keys=())` or `(SecretStr(""),)` was accepted, and
  `require_api_key` then matched `b""` against a missing header.
- **Effect:** `0`, negative and non-integer limits fail at startup naming
  `request_body_max_bytes`. Every way of setting keys gets one rule and
  one message, with no value in the error text. No environment that worked
  before is refused.

### 2. The middleware and the app

`app/api/middleware.py`, `app/main.py`, `app/api/errors.py`

- **What:**
  - `ContentLengthLimitMiddleware(app, max_bytes)`: for an `http` scope it
    reads `content-length`, strips leading zeros, and answers
    `problem_response(413, TITLES[413])` without calling the app when the
    value is ASCII digits and either has more digits than the limit or is
    over it. Anything else passes through.
  - `Api` takes `max_body_bytes`, passes it to FastAPI as `max_body_size`,
    and builds `RequestIdMiddleware(ContentLengthLimitMiddleware(<FastAPI
    stack>, max_body_bytes))`. `create_app` passes
    `settings.request_body_max_bytes`.
  - `TITLES[413] = "Content Too Large"`; `document_problems` adds a `413`
    `Problem` response to every operation with a `requestBody`.
- **Why:** FastAPI reads and parses a body before it checks the key, so an
  anonymous caller could make the server parse a body of any size (0029
  review). FastAPI's built-in limit counts streamed bodies, but for a
  declared length its `send` wrapper replaces any response with a
  plain-text `413`, after running a route that never read the body (plan,
  Key Discoveries). The check in front makes both cases problem+json and
  leaves the built-in only its stream count. Leading zeros and the digit
  count keep `int()` away from values over 4300 digits, which raised
  outside `ServerErrorMiddleware` (review round 1).
- **Effect:** the order is now RequestId → ContentLengthLimit →
  ServerError → … . A pre-routing `413` never passes through the exception
  handlers. `413` comes before `415`, `400`, `401`, `404` and `405` for a
  declared length. One app-wide limit: routers and routes must not set
  their own `max_body_size`. The detail must equal Starlette's
  `_RequestBodyTooLarge` detail; the component tests' exact-body assertion
  guards that.

### 3. Tests

`tests/component/test_body_limit.py` (new), `tests/component/test_app.py`,
`tests/unit/test_config.py`, `tests/unit/test_errors.py`,
`tests/unit/test_middleware.py`

- **What:**
  - `test_body_limit.py` (17): one byte over, with `Content-Length` and
    chunked, without and with a key, gets the exact `413` problem body and
    the route never runs; at the limit, accepted with a key and `401`
    without; `413` before `415` and `400`; a declared length over the limit
    refused before routing (an unknown path, a route without a body);
    `413` on the request line; OpenAPI documents the `413`. Chunked
    cases assert the request really was chunked.
  - `test_app.py` (1): the allowlist test over `/openapi.json`'s
    `(path, method)` pairs.
  - `test_config.py` (10): the limit from the environment and five
    invalid values (`0`, `-1`, `1.5`, `abc`, `""`); five kinds of key
    passed directly are checked like the environment, naming the field,
    not the value. The default joins the defaults test.
  - `test_errors.py`: the title test made parametric over `413` and `422`.
  - `test_middleware.py` (8): other scopes pass through; non-digit values
    (`abc`, `-1`, `+11`, `1e3`, `\xb2`) are left to the server; a value of
    5000 digits is over the limit without raising; 5000 leading zeros then
    `10` at limit 10 pass through.
- **Why:** the acceptance criteria, and round 1's finding 5, written
  first.
- **Effect:** unit 483 → 502, component 84 → 102, integration 43.

### 4. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`,
`meta/tickets/0036-…`, `meta/tickets/0042-…`

- **What:** design 5.1, 5.3 (the `413` row and the rule for streamed
  bodies), 5.4 (the title and the status line), 6.1, 6.7 (the setting and
  the 242 KB compact body), 7.2 and 8.4 (the bound, the allowlist test's
  OpenAPI-only scope). The README's Authentication and Errors sections:
  the `413` row, the order, the streamed-body rule, the allowlist scope,
  and the status line `Request Entity Too Large` beside the title
  `Content Too Large`. Tickets 0036 and 0042 now give about 242 KB for a
  compact body, matching 6.7.
- **Why:** the ticket's documentation requirement and the review rounds.
- **Effect:** 0042 has a target that exists (JSON allows any amount of
  whitespace, so a valid body has no maximum size).

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`;
`meta/validations/2026-12-08-0036-request-body-limit-and-route-guards.md`
records each with its exit code. Every block is pasted from its own
never-overwritten output file (`$S/out/NN-*.txt`, files 01–76).

| When | Result |
|---|---|
| Before | unit 483, component 84, integration 43; `make check` 567 passed, 100%; an over-limit body to `/health` gets `405` |
| Phase 1 red | `test_middleware.py` errors at collection; 14 unit and 13 component tests fail; the allowlist guard passes on the old code; lint passes; mypy fails only on the missing names; `app/` unchanged |
| Phase 2 | `make check` 602 passed, 100%; `make test-integration` 43 passed |
| Phase 3 | under uvicorn: `Content-Length` one over gets `413` problem+json with `X-Request-ID`, logged `413`; at the limit and chunked over to `/health`, `405`; `REQUEST_BODY_MAX_BYTES=0` fails; default 262144 |
| Allowlist | a public router added to `create_app` fails the test (2 failed); restored, it passes |
| Simplify | `make check` 602 passed |
| Round 1 fixes | two red unit runs (`ValueError`), then green; `make check` 604 passed, 100%; one integration run failed with its cause lost (file 70), two reruns 43 passed |
| Close-out | `make check`: 604 passed, 100%, exit 0 |

The failing integration run (file 70) was recorded with `tail -4`, which
hid the failing test. Nothing under `tests/integration` or the stack had
changed. Two reruns in the record and two more for review round 2 passed
43/43, so it is possibly a flaky test that can't be named. Integration
output is now recorded in full or filtered with `grep -v`, never `tail`.

`.env` was neither read nor changed.

## Review

Two rounds.

### Round 1: COMMENT, no critical, 2 major, 12 minor, 7 suggestions

`meta/reviews/prs/0036-request-body-limit-and-route-guards-review-1.md`

The code was found correct and the layering sound. Fixed in `5fc2919`:

- **Design 5.3 said "the table's first two rows"** (major) after the
  `413` row was inserted second: it now says "the `400` and `415` rows".
- **Design 8.4 and the README stated the allowlist guarantee without its
  scope** (major): both now say it covers operations in the OpenAPI
  document and list what it doesn't check.
- **A `Content-Length` over 4300 digits made `int()` raise** outside
  `ServerErrorMiddleware`, a bare `500` in-process (minor, finding 5):
  fixed test-first with leading-zero stripping and a digit-count
  shortcut.
- **8.4's "at most that many bytes" and the README's "before anything
  else" overstated the limit** (minors): both scoped to what is read and
  to a declared length.
- **The Simplify block's path, the plan's red-run box, 5.4's status line
  and 6.7's 243 KB** (minors): corrected.

Left as comments:

- **In-process, the two layers parse `Content-Length` differently**
  (finding 6): uvicorn rejects such values first, so production is
  unaffected.
- **The allowlist test never compares a real keyed operation** (finding 7)
  while `BUSINESS_ROUTERS` is `()`: 0040's first route exercises it.
- **The streamed-body scope is pinned only by a Phase 3 command**
  (finding 12), **per-router `max_body_size`** (13) and **no concurrency
  cap before auth** (14): stated limits, revisited with 0040.
- **Suggestions 15–21:** a named `413` detail constant, one name for the
  limit, a stronger value-leak assertion, unit tests for the over-limit
  branch (partly covered by round 1's tests), `_require_api_keys` naming,
  the OpenAPI `413` description, and naming the new layer in design 6.5.
  Cosmetic or covered by the component tests; left to keep the change
  small.

### Round 2: COMMENT, no critical or major, 4 minor, 4 suggestions

`meta/reviews/prs/0036-request-body-limit-and-route-guards-review-2.md`

Both majors and the round 1 fixes were confirmed; the `Content-Length`
change was traced as correct for every input, and the record matched its
raw files.

Fixed in the closing change (documentation only):

- **Raw file 71 wasn't mentioned** (minor): the validation says it is an
  earlier status check, identical to file 75.
- **The README's `title` was "the status phrase"** (minor): it now says
  the `413` status line reads `Request Entity Too Large` while `title` is
  `Content Too Large`.
- **The plan's check sketch predates round 1** (suggestion): an "As
  changed in review round 1" note.
- The 243 KB "largest valid body" in tickets 0036 and 0042 now reads
  about 242 KB for a compact body, matching design 6.7.

Left as comments:

- **No test for padded values over the limit, or `"0"`/`"000"`**
  (finding 1, suggestion 5): correct today; a parametrised test is a test
  change, out of scope for a documentation-only close.
- **File 70's failure was never identified** (finding 3): taken as a
  process rule (full integration output) rather than a ticket, until it
  recurs.
- **The unit `413` test checks only status** (suggestion 6) and **the red
  runs don't show why the leading-zeros test is needed** (suggestion 8):
  low risk; the review itself records the mutation results.

## Commits on the branch

Base: `base/after-0028`.

| Commit | Message |
|---|---|
| `0b52eec` | Add approved plan for ticket 0036 |
| `b40fb4b` | Limit request bodies and guard public routes (ticket 0036) |
| `37dc510` | Document the body limit and 413, tick 0036 plan |
| `71619f1` | Share the 413 title and inline the API key message (ticket 0036) |
| `81bc5c9` | Add round 1 review of ticket 0036 |
| `5fc2919` | Address round 1 review of ticket 0036 |
| `7fe2c7e` | Add round 2 review of ticket 0036 |

The closing commit adds this document and the run log entry, makes the
round 2 documentation fixes, records `make check` in the validation, and
closes the ticket and the plan.
