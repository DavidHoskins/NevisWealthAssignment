---
date: "2026-12-07T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0029"
pr_title: "API Key Authentication"
status: complete
---

# 0029: API Key Authentication

**Stacked branch.** `ticket/0029-api-key-authentication` is based on
`base/after-0028`, not `master`, and merges into `base/after-0028`. Tickets
0026 and 0028 are unmerged pending the user (see
`meta/notes/unattended-run-log.md`).

## Summary

- **Business routes need `X-API-Key`.** `require_api_key` compares the
  header, as bytes, with every key in `API_KEYS` through
  `hmac.compare_digest`, without stopping at a match. A missing, empty or
  wrong key gets `401` problem+json (0028) with `WWW-Authenticate: ApiKey`.
- **`API_KEYS` is required.** A comma-separated list of visible-ASCII keys,
  held as `SecretStr`. Unset, empty or malformed (a blank entry, a space)
  stops startup with an error naming `api_keys`, never the value.
- **One business router per app.** `create_app` builds a router carrying
  the dependency and includes `BUSINESS_ROUTERS` in it (empty until step
  3). `/docs`, `/openapi.json` and routes on the app itself stay open.
- **`make up` creates `.env` if it is missing** (`up: .env`), so a fresh
  clone starts with a random key.
- **No deviations from the plan** beyond two test fixes mypy asked for and
  one test added for coverage, all recorded in the validation.

## Changes

### 1. The setting

`app/config.py`

- **What:** `api_keys: ApiKeys`, with no default. `ApiKeys` is
  `tuple[SecretStr, ...]` with `NoDecode` and a `BeforeValidator`,
  `_parse_api_keys`, which splits a string on commas, trims each key and
  requires each to fullmatch `[!-~]+`. Non-string input passes through.
- **Why:** design 8.4 and ADR-0008: no key means no protection, so startup
  fails. The parsing copies 0026's `LOG_REDACT_FIELDS`; `SecretStr` and
  `hide_input_in_errors` keep keys out of `repr` and errors.
- **Effect:** every `Settings()` now needs `API_KEYS`. The test fixtures,
  `tests/unit/test_asgi.py` and the integration `tools` service supply a
  test key.

### 2. The dependency

`app/api/dependencies.py` (new), `app/api/errors.py`

- **What:** `API_KEY_HEADER = APIKeyHeader(name="X-API-Key",
  scheme_name="ApiKey", auto_error=False)`; `get_settings(request)` reads
  `app.state.settings`; `require_api_key` encodes the header as latin-1
  (what Starlette decoded, so a non-ASCII header gets `401`, not `500`),
  compares it with every key in a list, and raises `HTTPException(401,
  ..., headers={"WWW-Authenticate": "ApiKey"})`. `document_problems` adds a
  `401` `Problem` response to every operation with `security`.
- **Why:** constant-time comparison of every key, so timing shows neither
  a match nor its position. `auto_error=False` replaces FastAPI's own
  `403`/`401` (`Not authenticated`, scheme `APIKey`) with ours, so the
  OpenAPI scheme name, the challenge and ADR-0009 agree.
- **Effect:** step 3's routes reuse `get_settings`. The `401` comes out of
  0028's handler, so it is problem+json with `X-Request-ID`.

### 3. The business router

`app/main.py`

- **What:** `BUSINESS_ROUTERS: tuple[APIRouter, ...] = ()` and a
  `routers=` parameter on `create_app`, like `steps=STEPS`. `create_app`
  builds `APIRouter(dependencies=[Depends(require_api_key)])`, includes
  each router in it, and includes it in the app.
- **Why:** a router built per app keeps test routers from leaking between
  tests; a route on it can't opt out of the key.
- **Effect:** step 3 adds its routers to `BUSINESS_ROUTERS`. A router added
  with `app.include_router` is public; 0030's `/health` goes that way on
  purpose. OpenAPI shows the `ApiKey` scheme once the first business route
  exists.

### 4. Make and compose

`Makefile`, `docker-compose.test.yml`

- **What:** `up: .env`, and the help line says so; the test `tools` service
  sets `API_KEYS`.
- **Why:** without it, `make up` on a fresh clone starts an api that exits
  for lack of `API_KEYS`. The `.env` rule never overwrites an existing file.
- **Effect:** `make up` on a fresh clone runs `make env` first.

### 5. Tests

`tests/conftest.py`, `tests/component/test_auth.py` (new, 18 tests),
`tests/component/test_app.py`, `tests/unit/test_dependencies.py` (new, 9
tests), `tests/unit/test_config.py`, `tests/unit/test_asgi.py`,
`tests/unit/test_redaction.py`, `tests/unit/test_checks.py`,
`tests/unit/test_summary_model.py`

- **What:** `TEST_API_KEY` and `TEST_API_KEYS` in `tests/conftest.py`, and
  the `environment` fixture sets the key. `test_auth.py` covers no, empty,
  wrong and non-ASCII keys (`401` with the whole problem+json contract),
  either of two keys (`200`), the key read only from `X-API-Key`, open
  routes, the OpenAPI scheme and `401`, malformed JSON without a key
  (`400`), and the request log without the key. `test_dependencies.py`
  pins that every key is compared with `compare_digest`. `test_config.py`
  covers parsing, the errors naming `api_keys` without the value, and keys
  passed directly; `test_redaction.py` covers the header and the setting.
- **Why:** test first (CLAUDE.md rule 3).
- **Effect:** 516 unit and component tests, coverage 100%.

### 6. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:** a README "Authentication" section, the `401` row in "Errors",
  and `make up`'s new behaviour. Design 5.3 has the `401` row and the
  pre-auth body read; 8.4 describes the header, keys, checking, responses
  and which routes need a key; 6.1, 6.6 and 6.7 match.
- **Why:** the docs match the code.
- **Effect:** none on code.

### 7. Closing documentation fixes (review round 1)

- **README and design 5.3, 8.4:** "any other request without a valid key
  gets `401`" claimed too much. Now: a body FastAPI can't read or parse
  gets `400`, an unknown path or wrong method `404`/`405`, and a request
  that reaches a business route without a valid key `401`.
- **Design 5.3:** the paragraph on FastAPI's own `422` now says "for the
  table's first two rows" and comes before the key-check paragraph, so it
  no longer reads as `400` and `401`.
- **README:** a warning that the `.env.example` placeholder works as a real
  key; use `make env` or set a random key.
- **Design 8.4:** business routers are registered only through
  `BUSINESS_ROUTERS`; a router added with `app.include_router` is public.
- **Validation:** a "Close-out" section with `make check`.
- **Ticket and plan:** `done`, every criterion ticked; `complete`.

## Tests and validation

All commands ran in WSL Ubuntu through `make`, `docker compose` or
`docker run`; `meta/validations/2026-12-07-0029-api-key-authentication.md`
records each with its exit code.

**Red runs (Phase 1).** With no change under `app/`: `make lint` failed
only on ruff's `I001` for the import of the missing
`app.api.dependencies`; `make typecheck` on `app.api.dependencies`,
`routers=` and `Settings.api_keys`; `make test-unit` stopped at collection,
exit 2. With `--continue-on-collection-errors`, 15 unit tests failed and
418 passed; the 18 `test_auth.py` tests errored and `test_app.py` passed.

**Green runs.**

| When | Result |
|---|---|
| Phase 2 | `make check`: 516 passed, 100%, exit 0; `make test-integration`: 41 passed, exit 0 |
| After simplify | `make check`: 516 passed, 100%, exit 0 |
| Close-out | `make check`: 516 passed, 100%, exit 0 |

**Command checks (Phase 3),** before and after:

1. `make up` with no `.env`. Before: no `.env` was created, and the api
   started without a key.
   After: `.env` is created with one 64-hex key and 13 lines, and the api
   passes its startup check.
2. The runtime image without `API_KEYS`. Before: it retried OpenSearch and
   failed the startup check after 120 s. After: it exits at once naming
   `api_keys`; with `API_KEYS=marker-7f3a,` the error names `api_keys` and
   never the marker.
3. `/docs` and `/openapi.json` give `200` without a key; no
   `securitySchemes` yet, since there is no business route.
4. The test compose project's `tools` service has `API_KEYS`: `0` before,
   `1` after.
5. `make help` shows the new `up` line.

**The user's `.env`.** Command 1 deletes `.env`, so the script backed it up
to the session scratchpad first, restored it afterwards and on exit, and
checked it with `cmp`: byte-identical after both runs, also checked from
the Windows host. No command printed a key.

## Review

One round, over the architecture, code-quality, test-coverage,
correctness, security, standards and documentation lenses.

### Round 1: COMMENT, no critical or major, 8 minor, 5 suggestions

`meta/reviews/prs/0029-api-key-authentication-review-1.md`

Fixed in the closing change (documentation only):

- **README, design 5.3 and 8.4: "any other request without a valid key
  gets `401`" overstates** (minor): reworded (see Changes 7).
- **Design 5.3: "for both" lost its reference** (minor): fixed.
- **The `.env.example` placeholder works as a real key** (minor): the
  README warns about it.
- **Design 8.4: say business routers go only through `BUSINESS_ROUTERS`**
  (suggestion): added.

Left as comments:

- **Key rules apply only to string input** (minor): `Settings(api_keys=())`
  and an empty `SecretStr` are accepted when passed directly, and an empty
  key would let a request with no header through. Not reachable: the app
  always reads the environment. Recommended for step 3; see the run log.
- **Routes are open unless they join `BUSINESS_ROUTERS`** (minor): no test
  guards the real app. An allowlist test over its OpenAPI is recommended
  for step 3; see the run log.
- **Unauthenticated callers can make the server parse whole JSON bodies**
  (minor): no route has a body yet; a body size limit belongs with step 3.
- **The `401` detail is written twice, and `document_problems` keys on any
  `security`** (minor): one scheme today; worth a shared constant when a
  second scheme arrives.
- **`WWW-Authenticate: ApiKey` names a scheme `Authorization` doesn't
  accept** (minor, low confidence): set by ADR-0009 and the ticket; the
  README and OpenAPI point clients at the header.
- **Suggestions:** rename the `API_KEY` pattern, document the
  `WWW-Authenticate` header in OpenAPI, a shared two-key settings fixture,
  and the `lower-case-name` test case that the transport normalises.
  Naming and test tidying with no change in behaviour.

## Commits on the branch

Base: `base/after-0028`.

| Commit | Message |
|---|---|
| `ed0d1d8` | Add approved plan for ticket 0029 |
| `6417202` | Require X-API-Key on business routes (ticket 0029) |
| `1cc1644` | Document API key authentication, tick 0029 plan |
| `a6d1ccf` | Share TEST_API_KEYS across tests (ticket 0029) |
| `78200ed` | Add round 1 review of ticket 0029 |

The closing commit adds this document and the run log entry, makes the
round 1 documentation fixes, records `make check` in the validation, and
closes the ticket and the plan.
