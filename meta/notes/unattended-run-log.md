Log of an unattended /orchestrate run started 2026-12-07. Entries marked REVIEW need the user's attention.

## 0025: JSON Logging

- Plan approved by the orchestrator, unchanged, including capping the
  `opensearch` logger (a fix of fact to the ticket and design 6.5: it is
  the opensearch-py logger that writes request and response bodies).
- Simplify was run by a fresh agent inside implementation (no change), then
  again after the round 1 fixes (one change, `tests/unit/conftest.py`).
- Review: round 1 had 1 major (the README's traceback claim), fixed; round 2
  had no critical or major; minors and suggestions left as comments.
- Open: startup and shutdown tracebacks land in `event`, not `exception`.
  Logging the error in the lifespan before re-raising would add an
  `exception` field but duplicate the traceback. Left as is.
- Open: `isolated_logging` drops pytest's session-level `--log-file` and
  `--log-cli-level` handlers for later tests (round 2 minor). Left as is.
- Open: the dev stack's containers stopped once during implementation,
  cause not found; `make up` restored it.
- `hide_input_in_errors` was added to ticket 0026's requirements.

## 0026: Log Redaction — REVIEW

- **REVIEW, not merged:** review round 3 still has one major. A card
  number followed by its expiry date or CVV is written in clear
  (`Card 4111 1111 1111 1111 12/27`): the card pattern's optional digit
  tail takes in the expiry or CVV, and Luhn then fails on the longer
  string. The base is now `base/after-0026`, created from
  `ticket/0026-log-redaction`; later tickets branch from it and merge into
  it until the user decides. `master` stays at "Complete ticket 0025".
  Suggested fix (review 3): allow the digit tail only with no separator,
  and check Luhn on each 13-19 digit window. See
  `meta/prs/0026-log-redaction.md`.
- Plan approved by the orchestrator, unchanged.
- Review history:
  - Round 1: 9 majors, all fixed. Objects and context strings, default
    fields, URL user info, `%40` emails, card length, docs, API keys and
    headers, and fail-closed tests.
  - Round 2: 3 majors, all fixed. Format args, the over-eager phone
    pattern and the out-of-date plan.
  - Round 3: 1 major, open (above). The plan's Key Discoveries note was
    completed and the plan closed; the ticket is `review`, not `done`.
- Decisions taken for the user:
  - Phone and card rules: a phone needs `+`, `%2B` or a leading `0`; a
    card is 13-19 digits starting 2-6 and must pass Luhn.
  - A digit-only context string of 9 or more digits with a leading `0` is
    redacted.
  - A two-item list or tuple counts as a header pair only when its first
    item is a credential name.
  - The credential-name rule matches the fixed set, any name containing
    `password`, and names ending in `_token`, `_secret` or `_api_key`.
  - `apikey` was added to the always-redacted names.
  - The default `LOG_REDACT_FIELDS` gained `full_name`, `embedding_chunks`,
    `query` and `query_text` (design 6.7 updated).
- Open minors worth knowing:
  - Lower-case IBANs and non-ASCII emails pass through.
  - Luhn false positives on runs of 4-digit groups
    (`years 2023 2024 2025 2026` gives `years [REDACTED]`).
  - Amex 4-6-5 grouping is not caught.
  - Walking a mapping expands a Starlette `Request` into its whole scope,
    `query_string` included; relevant for 0027.
- **REVIEW, host setting:** the dev stack keeps stopping because the WSL
  VM shuts down after 60 s idle (WSL's default `vmIdleTimeout`). The fix
  is `C:\Users\David\.wslconfig` with `[wsl2]` and `vmIdleTimeout=-1`,
  outside the repo; the user has to apply it.

## 0027: Request IDs and the Request Log Line

- Plan approved by the orchestrator, unchanged. The branch is stacked on
  `base/after-0026` and merges into it, not into `master`.
- The planning probe found that in FastAPI 0.165, middleware added with
  `add_middleware` sits inside `ServerErrorMiddleware`, so a `500` had no
  `X-Request-ID`. An `Api(FastAPI)` subclass wraps the whole built stack
  instead.
- uvicorn's access log is turned off in `configure_logging` (no handlers,
  no propagation on `uvicorn.access`) rather than with `--no-access-log`,
  so it stays off however uvicorn is started.
- Two 0026 tests that logged through `uvicorn.access` were moved to other
  loggers (`uvicorn` and `app.example`).
- Review: one round, no critical or major. The documentation minors were
  fixed; the other minors and the suggestions are left as comments.
- Open: the request line logs a status even if the client disconnected
  before the response was sent (review minor 4); design 6.5 says `null`.
- Open: uvicorn's `Exception in ASGI application` line still has a `null`
  `request_id` until 0028.
- Process note: the implementing agent ran a few text-editing scripts with
  Python on the Windows host. Nothing was installed and all tests ran in
  WSL, but it broke CLAUDE.md rule 5. Later agents are told not to.

## 0028: Problem Details Errors — REVIEW

- **REVIEW, not merged:** review round 3 still had one major, a false
  statement in the plan: its Key Discoveries said invalid UTF-8
  (`\xff\xfe`) gives `json_invalid`. `\xff\xfe` is a UTF-16 byte-order
  mark; genuinely invalid UTF-8 goes through FastAPI's own `400` ("There
  was an error parsing the body"). The behaviour meets every acceptance
  criterion. The plan, design 5.3 and the README were fixed in the
  close-out but not re-reviewed. The orchestrator recommends accepting it:
  the code is unchanged since round 2. See
  `meta/prs/0028-problem-details-errors.md`.
- The base is now `base/after-0028`, created from
  `ticket/0028-problem-details-errors` and stacked on `base/after-0026`.
  Later tickets branch from it and merge into it. `master` is unchanged.
- Plan approved by the orchestrator, unchanged.
- Review history:
  - Round 1: 1 major, design 5.3's claim that FastAPI echoes the body for
    malformed JSON. Fixed.
  - Round 2: 1 major, the same claim left in the plan. Fixed.
  - Round 3: 1 major, the UTF-8 statement (above).
- Decisions taken for the user:
  - `application/*+json` is accepted, as FastAPI does. This slightly
    widens the ticket's "`Content-Type` isn't `application/json`"; recorded
    in design 5.3.
  - A missing `Content-Type`, even on an empty body, gives `415`.
  - The middleware logs the unhandled `500` once, with the request ID, and
    no longer re-raises once a response has started. This removes
    uvicorn's `null`-ID `Exception in ASGI application` line.
  - Titles are the `HTTPStatus` phrases, except `422`, which is
    `Unprocessable Content` (RFC 9110).
- Note for 0029: FastAPI decodes the body before it runs dependencies, so
  malformed JSON sent without an API key gets `400`, not `401`.
- Open minors worth knowing:
  - The `415` rule and the OpenAPI rewrite assume every body is JSON.
    This matters if a Form or multipart route is ever added.
  - A non-string `HTTPException` detail is rendered as a Python repr.

## 0029: API Key Authentication

- Plan approved by the orchestrator, unchanged. The branch is stacked on
  `base/after-0028` and the ticket is merged into it, not into `master`.
- Decisions taken for the user:
  - `WWW-Authenticate: ApiKey`, with our own `401` rather than FastAPI's
    `APIKey` scheme and `Not authenticated` detail.
  - Keys are visible ASCII. A blank entry stops startup.
  - Every key is compared, as bytes, without stopping at a match.
  - A per-app business router fed by `BUSINESS_ROUTERS`, which stays empty
    until step 3.
  - `make up` depends on `.env`, so a fresh clone gets a random key.
- Known behaviour: malformed JSON sent without a key gets `400`, not `401`,
  because FastAPI reads the body before it runs dependencies. With no body
  size limit, an unauthenticated caller can make the server parse a large
  body. Revisit when step 3 adds routes with bodies.
- Worth doing in step 3:
  - An allowlist test over the real app's OpenAPI, so a router added
    outside `BUSINESS_ROUTERS` can't become public unnoticed.
  - Make `_parse_api_keys` reject an empty tuple and empty keys passed
    directly (`Settings(api_keys=...)`). That path can't be reached from
    the environment today, but an empty key would authenticate a request
    with no header.
- The `.env.example` placeholder works as a real key; the README now warns
  about it.
- Review: one round, no critical or major. The documentation minors were
  fixed; the other minors and the suggestions are left as comments. See
  `meta/prs/0029-api-key-authentication.md`.
- The user's `.env` was backed up, restored and checked byte-identical with
  `cmp`.

## 0030: Health Endpoint and API Health Check

- Plan approved by the orchestrator, unchanged. The branch is stacked on
  `base/after-0028` and the ticket is merged into it, not into `master`.
- Decisions taken for the user:
  - A `200` from `/health` logs its request line at DEBUG; every other
    status logs at INFO.
  - The startup context lives on `app.state.startup`, not in yielded
    lifespan state, because yielded state doesn't reach in-process tests.
  - The checks run concurrently, each bounded by
    `HEALTH_CHECK_TIMEOUT_SECONDS` (default 5).
  - Compose health check timings: interval 5s, timeout 30s, retries 3,
    start_period 20m.
  - Every documented error response is now under
    `application/problem+json`.
- Open:
  - `start_period: 20m` is shorter than the worst-case first start with
    default timeouts, about 35 min (review minor 1). On a very slow first
    pull, `make up --wait` could fail while the startup check is still
    running. Raising it is a one-line config change.
  - The dependency list is defined twice (`CHECKS` and the `Dependencies`
    model).
  - Shared fakes now live in `tests/unit/fakes.py` but are used across test
    packages.
  - `/health` makes three outbound calls per request, with no cache or
    rate limit; acceptable while bound to 127.0.0.1.
- Review: one round, no critical or major. The documentation minors were
  fixed; the other minors and the suggestions are left as comments. See
  `meta/prs/0030-health-endpoint-and-api-health-check.md`.
- Process note: the close-out agent ran two short text-editing scripts with
  Python on the Windows host (string replacements in the README, design
  and epic). Nothing was installed and `make check` ran in WSL, but it
  broke CLAUDE.md rule 5, as in 0027.

## Step 2 summary — REVIEW

- All six tickets of epic 0024 are built. 0025, 0027, 0029 and 0030 passed
  review. 0026 and 0028 are unmerged and marked REVIEW (above). Epic 0024
  is `review`: every acceptance criterion but "Tickets 0025–0030 are done"
  is met.
- `master` is at "Complete ticket 0025". The current base is
  `base/after-0028`, which carries everything (0026 to 0030).
- Branches to look at:
  - `ticket/0026-log-redaction`: one open major (card number followed by
    expiry or CVV).
  - `ticket/0028-problem-details-errors`: the plan's UTF-8 statement,
    fixed in the close-out but not re-reviewed.
  - `base/after-0026`: 0026 plus 0027.
  - `base/after-0028`: 0026, 0027, 0028, 0029 and 0030.
- Suggested merge order once the user accepts them: fix or accept 0026 on
  its branch (and carry the fix up into `base/after-0026` and
  `base/after-0028`), accept 0028, then merge `base/after-0028` into
  `master`.
