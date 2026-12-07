---
date: "2026-12-07T23:30:00+00:00"
type: plan
skill: create-plan
ticket: "0029"
status: approved
---

# 0029: API Key Authentication Implementation Plan

## Overview

Business routes require an `X-API-Key` header that matches one of the keys
in `API_KEYS`:

- **The setting.** `API_KEYS` is a required, comma-separated list of keys,
  held as `SecretStr`. A missing, empty or malformed value stops startup
  with an error that names `api_keys` and shows no value.
- **The check.** `require_api_key`, in the new `app/api/dependencies.py`,
  compares the header with every configured key using `hmac.compare_digest`.
  A missing, empty or wrong key gets a `401` problem+json body (0028's
  handler) with `WWW-Authenticate: ApiKey`.
- **The router.** `create_app` builds one business `APIRouter` that carries
  the dependency and includes the routers it is given. There are none yet;
  step 3's routers join it. `/docs`, `/openapi.json` and anything added to
  the app itself, such as 0030's `/health`, stay open.
- **OpenAPI.** The header is an `apiKey` security scheme named `ApiKey`, so
  **Authorize** works in `/docs`. Each business operation documents its
  `401` as `Problem`.
- **Make.** `make up` creates `.env` first if it is missing (`up: .env`),
  so a fresh clone starts with a random key.

Under CLAUDE.md rule 3, as amended for `/orchestrate`:

- **Phase 1 is tested first.** The agent writes the failing unit and
  component tests, runs them through `make` and keeps the output. No file
  under `app/` changes before that run. The agent also runs Phase 3's
  "before" commands in this phase.
- **Phase 2** is the code, the compose and Makefile changes, and the
  documentation, worked on until `make check` and `make test-integration`
  pass.
- **Phase 3 is checked by commands.** Tests can't show three things: what
  `make up` does without `.env`, how the `runtime` image fails without a
  key, and what the test compose project gives the `tools` container. So
  these are checked by commands, before and after the change.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-07-0029-api-key-authentication.md`.

## Current State Analysis

- **`app/config.py`**: `Settings` has `hide_input_in_errors=True` (0026),
  so no validation error shows a value. `LOG_REDACT_FIELDS` shows the
  pattern for a comma-separated value: `NoDecode` and a `BeforeValidator`
  that parses the string. `log_redact_hmac_key` shows `SecretStr`. Nothing
  reads `API_KEYS`.
- **`app/main.py`** (0027, 0028): `Api(FastAPI)` wraps the built stack in
  `RequestIdMiddleware` and runs `document_problems` once on the OpenAPI
  schema. `create_app(settings, steps=STEPS)` builds
  `Api(lifespan=..., exception_handlers=ERROR_HANDLERS)` and stores
  `app.state.settings`. The app has no routes of its own.
- **`app/api/errors.py`** (0028): `http_error` turns any `HTTPException`
  into problem+json and keeps its headers, so a raised
  `HTTPException(401, ..., headers={"WWW-Authenticate": "ApiKey"})` is
  already right (`tests/component/test_errors.py::
  test_an_http_exception_keeps_its_status_detail_and_headers`).
  `document_problems` adds `400`, `415` and `422`; nothing adds `401`.
- **`app/logging/redaction.py`** (0026): `x_api_key`, `api_key`,
  `api_keys` and `apikey` are always redacted, as is a header pair whose
  first item is one of them. `tests/unit/test_redaction.py::
  test_an_api_key_or_credential_is_never_shown` covers names and header
  shapes, but not a `Settings` object.
- **`app/api/middleware.py`** (0027): the request line logs `method`,
  `path`, `status` and `duration_ms` only, never headers.
- **`Makefile`**: `env: .env` and a `.env` rule that writes a random
  64-hex key (`secrets.token_hex(32)`) into a copy of `.env.example`. `up`
  has no prerequisite.
- **`docker-compose.yml`**: `api` reads `.env` with `required: false`.
  `tools` reads no env file. **`docker-compose.test.yml`**: `tools` gets
  only `OPENSEARCH_URL` and `OLLAMA_URL`.
- **`.env.example`**: first line `API_KEYS=replace-with-a-random-key`.
  The local `.env` (from an earlier `make env`) holds one line,
  `API_KEYS=` and a 64-character value, checked without printing it.
- **Tests**:
  - `tests/conftest.py`: `empty_environment` deletes every setting's
    variable, and `settings` builds `Settings()` after it. It is used by
    `settings`, `tests/unit/test_asgi.py` (module mark),
    `tests/unit/test_config.py` (module mark),
    `tests/unit/test_checks.py::short_timeout` and two fixtures in
    `tests/unit/test_summary_model.py`. Once `API_KEYS` is required, every
    `Settings()` there needs a key. The `tools` container has no
    `API_KEYS`.
  - `tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default`
    deletes `API_KEYS` from the parsed `.env.example`, because it isn't a
    setting yet.
  - `tests/integration/conftest.py` and four integration tests call
    `Settings()` in the `nevis-test` `tools` container.
- **Docs**: design 8.4 and ADR-0009 state the behaviour; 6.7 has the
  `API_KEYS` row; 6.1 lists `dependencies.py` as "FastAPI Depends →
  services"; 6.6's `make up` row doesn't create `.env`. The README's
  `make up` row and "Running the stack" say `make env` must run once.

### Key Discoveries

Probed on 2026-12-07 in the `tools` container (FastAPI 0.165.0, pydantic
2.14, pydantic-settings 2.16) with scripts mounted from the session
scratchpad (`s29/`). Nothing in the repo was changed.

- **`APIKeyHeader`'s own error is wrong for us.** With `auto_error=True`
  a missing key gives `401` with `WWW-Authenticate: APIKey` (not `ApiKey`)
  and detail `Not authenticated`. So the dependency uses
  `auto_error=False` and raises its own `HTTPException`.
- **`APIKeyHeader(auto_error=False)` returns `None` for a missing or empty
  header.** So "missing" and "empty" are one case in the dependency.
- **Starlette decodes header values as latin-1.** A header with byte
  `\xe9` arrives as `"géood"`. `hmac.compare_digest` raises `TypeError` on
  a `str` with non-ASCII characters, so the header is compared as
  `value.encode("latin-1")` against each key's ASCII bytes. The probe gave
  `401`, not `500`, that way.
- **Order of checks on a business route without a key** (0028's note):
  - malformed JSON → `400` `The request body is not valid JSON`
  - invalid UTF-8 → FastAPI's own `400` `There was an error parsing the
    body`
  - a non-JSON `Content-Type`, an invalid JSON body, a valid body, or an
    invalid query parameter → `401`

  FastAPI reads and decodes the body before it solves dependencies; body
  and parameter validation run after them.
- **A router-level dependency gives each operation `security:
  [{"ApiKey": []}]`** and `components.securitySchemes.ApiKey =
  {"type": "apiKey", "in": "header", "name": "X-API-Key"}` (with
  `scheme_name="ApiKey"`). A route added to the app itself has no
  `security`. **An app with no secured route has no `securitySchemes`**,
  so the running app shows no **Authorize** button until step 3 adds a
  business route.
- **Settings parsing.** `Annotated[tuple[SecretStr, ...], NoDecode,
  BeforeValidator(...)]`:
  - unset → `Field required [type=missing]` at `api_keys`
  - `""`, `" "`, `"a,,b"`, `"a,"`, `"kéy"`, `"two words"` → the
    validator's message, at `api_keys`, with no value shown
  - `" key-1 , key-2 "` → two `SecretStr`; `repr` shows only
    `SecretStr('**********')`; `model_dump()` compares equal to a tuple of
    `SecretStr` with the same values
- **Logging a `Settings` object never shows a key** through 0026's filter
  with no configured fields: as a `%s` argument and as `extra` it becomes
  `{"api_keys": "[REDACTED]"}`; in an f-string it is `SecretStr` stars.
  A raw key string under a name the filter doesn't know (`extra={"keys":
  [...]}`) is written in clear; nothing in the app does that.

## Desired End State

- **`app/config.py`**: `api_keys: ApiKeys`, required, where `ApiKeys`
  parses the comma-separated value into a tuple of `SecretStr`. Each key is
  trimmed and must be one or more visible ASCII characters (`!` to `~`).
- **`app/api/dependencies.py`** (new): `API_KEY_HEADER`, `get_settings`
  and `require_api_key`.
- **`app/main.py`**: `create_app(settings, steps=STEPS,
  routers=BUSINESS_ROUTERS)` includes each router through one business
  router that depends on `require_api_key`. `BUSINESS_ROUTERS` is empty.
- **`app/api/errors.py`**: `document_problems` adds a `401` `Problem`
  response to every operation with `security`.
- **`Makefile`**: `up: .env`, and the help line says so.
- **`docker-compose.test.yml`**: the `tools` service has `API_KEYS`.
- **Tests**: the shared fixture sets a test key; new unit and component
  tests cover every acceptance criterion.
- **Docs**: the README has an "Authentication" section and says `make up`
  creates `.env`. Design 5.3, 6.1, 6.6, 6.7 and 8.4 match the code.
- **Checks pass:** `make check` (coverage at least 90%; 100% today) and
  `make test-integration`. Phase 3's commands give the results stated.

## What We're NOT Doing

- **No business routes.** The tests add their own through the `routers`
  argument (epic drafting note).
- **No `/health`.** That is 0030. It goes on the app, outside the business
  router, so it stays open.
- **Malformed JSON without a key stays `400`.** It is recorded as known
  behaviour, in the README and design 5.3 and 8.4, and pinned by a
  component test. Returning `401` first would need a check before FastAPI
  reads the body, a middleware or a custom route class, repeating the
  router's job. The `400` reveals only that the body isn't JSON, and no
  route code runs.
- **The `.env.example` placeholder is not rejected.** `make env` and now
  `make up` replace it. Rejecting it would make `.env.example` itself an
  invalid configuration, and the settings test reads it as valid.
- **No minimum key length or duplicate-key check.** `make env` writes 64
  hex characters; a duplicate is harmless.
- **No logging of failed attempts.** The request line already logs the
  `401` with its path and request ID. No key or header is logged.
- **No rate limiting, per-key identity or OAuth2** (ADR-0009, future
  work).
- **`api`'s `env_file` stays `required: false`.** Without `.env`, the api
  now exits naming `api_keys`, which is the fail-fast the ticket wants; and
  `make up` creates `.env` first.
- **No change to the redaction filter.** It already redacts every API-key
  name (0026).

## Implementation Approach

`app/config.py` (additions):

```python
API_KEY = re.compile(r"[!-~]+")


def _parse_api_keys(value: object) -> object:
    if not isinstance(value, str):
        return value
    keys = tuple(key.strip() for key in value.split(","))
    if not all(API_KEY.fullmatch(key) for key in keys):
        raise ValueError("must be one or more comma-separated keys of visible ASCII characters")
    return keys


ApiKeys = Annotated[tuple[SecretStr, ...], NoDecode, BeforeValidator(_parse_api_keys)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(hide_input_in_errors=True)

    api_keys: ApiKeys
    ...
```

`app/api/dependencies.py` (new):

```python
import hmac
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import APIKeyHeader

from app.config import Settings

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", scheme_name="ApiKey", auto_error=False)


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


async def require_api_key(
    api_key: Annotated[str | None, Security(API_KEY_HEADER)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    given = (api_key or "").encode("latin-1")
    matches = [hmac.compare_digest(given, key.get_secret_value().encode()) for key in settings.api_keys]
    if not any(matches):
        raise HTTPException(401, "Missing or invalid API key", headers={"WWW-Authenticate": "ApiKey"})
```

`app/main.py`:

```python
BUSINESS_ROUTERS: tuple[APIRouter, ...] = ()


def create_app(
    settings: Settings,
    steps: Sequence[Step] = STEPS,
    routers: Sequence[APIRouter] = BUSINESS_ROUTERS,
) -> FastAPI:
    ...
    app = Api(lifespan=lifespan, exception_handlers=ERROR_HANDLERS)
    app.state.settings = settings
    business = APIRouter(dependencies=[Depends(require_api_key)])
    for router in routers:
        business.include_router(router)
    app.include_router(business)
    return app
```

`app/api/errors.py`, in `document_problems`'s loop:

```python
            if "security" in operation:
                responses["401"] = documented("Missing or invalid API key", "Problem")
```

Routine decisions in these sketches:

- **Every key is compared,** even after a match (a list, not a short-
  circuiting `any` over a generator), as design 8.4 says. An empty or
  missing header compares `b""`, which never matches, since a key can't
  be empty.
- **Keys must be visible ASCII.** A key with a space or a non-ASCII
  character can't be sent reliably in a header, and ASCII keys make the
  byte comparison exact. A blank entry (`a,,b`, a trailing comma) stops
  startup, as a blank name does in `LOG_REDACT_FIELDS`.
- **`api_keys` is a tuple of `SecretStr`,** parsed by a `BeforeValidator`
  with `NoDecode` (ticket technical note). `repr`, `model_dump()` and the
  log filter never show a key.
- **The settings come through `get_settings`,** a dependency reading
  `request.app.state.settings`, so the check can be unit-tested with plain
  arguments, and step 3 can reuse it.
- **The business router is built in `create_app`, per app,** and
  `routers` defaults to `BUSINESS_ROUTERS`, like `steps` and `STEPS`.
  `include_router` copies routes when called, so a module-level router
  that tests add routes to would leak between tests. Step 3 adds its
  routers to `BUSINESS_ROUTERS`.
- **The scheme is named `ApiKey`,** matching `WWW-Authenticate: ApiKey`,
  rather than FastAPI's default `APIKeyHeader`.
- **The `401` detail is `Missing or invalid API key`,** the same for every
  case, so it doesn't tell a caller which keys exist.
- **`document_problems` documents the `401`,** as 0028 did for `400`,
  `415` and `422`, keyed on the operation's `security`.

The sketches fix the behaviour. Names, wording and code may change if the
tests stay as planned.

## Phase 1: Failing tests (test first)

### Overview

Write the tests below. Then run them through `make` and keep the output,
before any change under `app/` (`git status --porcelain app/` empty). Also
run Phase 3's "before" commands.

### Changes Required

#### 1. Shared fixture: `tests/conftest.py` and its users

- `TEST_API_KEY = "test-key-7f3a"`.
- `empty_environment` is renamed `environment`: it deletes every
  setting's variable, as before, then sets `API_KEYS` to `TEST_API_KEY`.
  `settings` depends on it.
- The five users switch to `environment`: `tests/unit/test_asgi.py` and
  `tests/unit/test_config.py` (module marks),
  `tests/unit/test_checks.py::short_timeout`, and the two fixtures in
  `tests/unit/test_summary_model.py`.

Before the change, `Settings` ignores the extra variable, so every
existing test still passes.

#### 2. Unit tests: `tests/unit/test_config.py`

- `DEFAULTS` gains `"api_keys": (SecretStr(TEST_API_KEY),)`.
- `test_api_keys_are_required`: with `API_KEYS` deleted,
  `assert_rejected("API_KEYS")`. (AC4)
- `test_api_keys_are_read_as_trimmed_comma_separated_keys`: `" key-1 ,
  key-2 "` gives secrets `["key-1", "key-2"]`.
- `test_rejects_invalid_api_keys`, parametrised over `""`, `" "`,
  `"key-1,,key-2"`, `"key-1,"`, `"kéy-1"` and `"two words"`:
  `assert_rejected("API_KEYS")`.
- `test_the_api_keys_are_never_shown`: with `API_KEYS=marker-7f3a,other-7f3a`,
  `settings.api_keys` holds two keys, and neither is in `repr(settings)`
  or `str(settings.model_dump())`.
- `test_a_settings_error_names_the_variable_but_not_the_value` gains the
  cases `("API_KEYS", "marker-7f3a,")` and `("API_KEYS", "marker-7f3a
  x")`. (AC4: no key value in the error)
- `test_env_example_lists_every_setting_with_its_default` no longer
  deletes `API_KEYS`, and expects `DEFAULTS` with `api_keys` set to the
  placeholder `replace-with-a-random-key`.

#### 3. Unit tests: `tests/unit/test_asgi.py`

- `test_module_stops_without_api_keys`: with `API_KEYS` deleted,
  `import_fresh("app.asgi")` raises `ValidationError`, and its text names
  `api_keys`.

#### 4. Unit tests: `tests/unit/test_dependencies.py` (new)

With a `settings` built from `API_KEYS=key-one-7f3a,key-two-7f3a`:

- `test_a_configured_key_passes`, parametrised over both keys:
  `await require_api_key(key, settings)` returns `None`.
- `test_a_missing_or_wrong_key_raises_401`, parametrised over `None`,
  `""`, `"wrong"`, the first key with a character added, and the first key
  upper-cased: it raises `HTTPException` with `status_code` `401`, detail
  `Missing or invalid API key` and headers `{"WWW-Authenticate":
  "ApiKey"}`.
- `test_every_key_is_compared_with_compare_digest`: with
  `hmac.compare_digest` wrapped by a recorder (monkeypatched on the
  module's `hmac`), a call with the first key makes two comparisons, both
  of `bytes`.
- `test_a_non_ascii_header_is_refused_without_error`: `"kéy"` (as
  Starlette's latin-1 decoding gives it) raises the `401`, not
  `TypeError`.

#### 5. Unit test: `tests/unit/test_redaction.py`

- `test_the_configured_api_keys_never_reach_a_log_line` (AC5), with
  `API_KEYS=key-one-7f3a,key-two-7f3a` and logging configured with 0026's
  filter and no configured fields (`redaction({})`). It logs the settings
  as a `%s` argument, as `extra={"settings": settings}`, as
  `f"{settings!r}"`, as `extra={"headers": {"X-API-Key": key}}` and as
  `extra={"raw_headers": [(b"x-api-key", key.encode())]}`. Neither key is
  in the captured output, every line is JSON, and the `extra` line's
  `settings` is `{..., "api_keys": "[REDACTED]", ...}`. The last assertion
  makes the test fail before the setting exists.

#### 6. Component tests: `tests/component/test_auth.py` (new)

The module overrides `settings` (with `API_KEYS=key-one-7f3a,key-two-7f3a`)
and `app`: `create_app(settings, routers=(router,))`, where `router` is an
`APIRouter` with:

- `GET /test/business` returning `{}`
- `GET /test/business-query` taking `n: int`
- `POST /test/business-body` taking a `Payload` model (`name: str`)

and the app itself gets `GET /test/open`, standing in for `/health`.

Tests, using a helper like 0028's `assert_problem`:

- `test_a_missing_empty_or_wrong_key_returns_401` (AC1), parametrised over
  no header, `""`, `"wrong-key"`, the first key with a character added,
  the first key without its last character, and the first key
  upper-cased: `401`, problem+json, `Unauthorized`, `Missing or invalid
  API key`, `WWW-Authenticate: ApiKey`, and `X-Request-ID`.
- `test_either_configured_key_returns_200` (AC2), parametrised over both
  keys, and the first key sent as `x-api-key` (header names are
  case-insensitive).
- `test_the_key_is_read_only_from_x_api_key`: the first key in
  `Authorization: ApiKey <key>` or in `?api_key=` gives `401`.
- `test_a_non_ascii_key_returns_401`: a raw header `b"k\xe9y"` gives
  `401`, not `500`.
- `test_open_routes_need_no_key` (AC3), parametrised over `/docs`,
  `/openapi.json` and `/test/open`: `200` with no header.
- `test_without_a_key_validation_waits_for_the_key`: with no key, an
  invalid query (`n=abc`), a valid JSON body and a `text/plain` body each
  give `401`.
- `test_malformed_json_without_a_key_returns_400`: with no key, malformed
  JSON sent as `application/json` gives `400` (known behaviour, recorded
  in the README and design).
- `test_the_openapi_schema_declares_the_api_key_scheme` (AC3):
  - `components.securitySchemes` is `{"ApiKey": {"type": "apiKey", "in":
    "header", "name": "X-API-Key"}}`
  - each business operation has `security: [{"ApiKey": []}]` and a `401`
    response referring to `#/components/schemas/Problem` under
    `application/problem+json`
  - `/test/open` has no `security` and no `401`
- `test_the_key_never_appears_in_log_output` (AC5), with 0028's `logs`
  fixture: requests with the first key, with `wrong-key-7f3a`, and with
  the first key in the query string. No line contains either configured
  key or `wrong-key-7f3a`, and the `Request handled` lines have statuses
  `200`, `401` and `401`.

#### 7. Component test: `tests/component/test_app.py`

- `test_the_app_has_no_business_routes_yet`: `create_app(settings)`'s
  OpenAPI document has empty `paths` and no `securitySchemes`. This pins the
  default `BUSINESS_ROUTERS` and records that **Authorize** appears with
  the first business route.

### Success Criteria

#### Automated Verification

- [ ] `make lint` passes on the new tests, apart from ruff's `I001` on the
      import of the missing `app.api.dependencies` (as in 0020 and
      0025-0028).
- [ ] `make typecheck` fails only on the missing `app.api.dependencies`,
      `Settings.api_keys` and `create_app`'s `routers` argument.
- [ ] `make test-unit` stops at collection on
      `tests/unit/test_dependencies.py`, exit 2.
- [ ] With `--continue-on-collection-errors` (`make test-unit
      TOOLS='docker compose run --rm -e
      PYTEST_ADDOPTS=--continue-on-collection-errors tools'`,
      as in 0025 and 0028): the same collection error; the new and changed
      tests in `test_config.py`, `test_asgi.py` and `test_redaction.py`
      fail; every other unit test passes, which shows the fixture rename
      kept them working.
- [ ] `make test-component`, run the same way: every test in
      `test_auth.py` errors (no `routers` argument) and
      `test_app.py::test_the_app_has_no_business_routes_yet` passes (it
      guards today's behaviour); every other component test passes.

  Any other result is written up in the validation and fixed before
  Phase 2.

---

## Phase 2: Implementation, configuration and documentation

### Overview

Write the code until `make check` passes, make the two configuration
changes, then update the docs.

### Changes Required

#### 1. `app/config.py`

`API_KEY`, `_parse_api_keys`, `ApiKeys` and the required `api_keys`
field, as in Implementation Approach.

#### 2. `app/api/dependencies.py` (new)

As in Implementation Approach.

#### 3. `app/main.py`

`BUSINESS_ROUTERS`, the `routers` argument and the business router.

#### 4. `app/api/errors.py`

`document_problems` adds the `401` to secured operations.

#### 5. `Makefile`

- `up: .env`.
- The `up` help line: `Create .env if missing, build the api image and
  start the stack, ...`.

#### 6. `docker-compose.test.yml`

`tools.environment` gains `API_KEYS: integration-test-key`, so
`Settings()` in the integration tests has a key.

#### 7. `README.md`

- The `make up` row and the "Running the stack" block: `make up` creates
  `.env` with a random API key if it is missing; `make env` is only needed
  to create it without starting the stack.
- A new section, "Authentication", before "Errors":
  - Business endpoints need `X-API-Key: <key>`; `/docs`, `/openapi.json`
    and `/health` (0030) don't.
  - `API_KEYS` is a comma-separated list, so a key can be rotated with an
    overlap. Each key is trimmed and must be visible ASCII. Unset, empty
    or malformed stops the api with an error naming `api_keys`, never the
    value. `.env` from `make env` or `make up` holds a random key; read it
    with `grep API_KEYS .env`.
  - A missing or wrong key gets `401` with `WWW-Authenticate: ApiKey` and
    a problem+json body. Keys are compared in constant time.
  - Malformed JSON gets `400` even without a key, because FastAPI reads
    the body before it checks the key. Any other request without a key
    gets `401` before validation.
  - `/docs` has an **Authorize** button once a business endpoint exists.
  - Keys are never logged (the always-redacted names in "Configuration").
- "Errors": a row for `401`.

#### 8. `meta/research/2026-12-01-search-api-architecture.md`

- **5.3:** after the table, one line: a business route reads and decodes
  the body before it checks the key, so malformed JSON without a key gets
  `400`; everything else without a key gets `401` before validation.
- **6.1:** `dependencies.py`: "FastAPI Depends: settings, the API key
  check; later the services".
- **6.6:** the `make up` row starts "Create `.env` if missing (as `make
  env`), then ...".
- **6.7:** the `API_KEYS` row: each key trimmed, visible ASCII; blank
  entries stop startup; held as secrets.
- **8.4:**
  - the dependency (`require_api_key` in `app/api/dependencies.py`), the
    business router in `create_app` that step 3's routers join, and the
    open routes on the app itself
  - the header compared as bytes against every key
  - the scheme name `ApiKey`, the `401` documented in OpenAPI, and that
    the scheme appears with the first business route
  - the malformed-JSON `400` before the key check
  - `make up` creates `.env` if it is missing

### Success Criteria

#### Automated Verification

- [ ] `make check` passes: lint, typecheck, unit and component tests, and
      coverage at least 90% (expected 100%). (AC6)
- [ ] `make test-integration` passes, with the key from
      `docker-compose.test.yml`. (AC6)

---

## Phase 3: Command checks (Make, the runtime image, the test compose project)

### Overview

Each block is one WSL script, run with `MSYS_NO_PATHCONV=1 wsl -d Ubuntu
-- bash <script>` from `/mnt/f/Nevis - Backend Home Assignment`, with
`pipefail`. The scripts live in the session scratchpad. `wait_api` is the
0025 helper (0025 plan, Phase 3). The WSL VM stops after about 60 s idle,
so each block that needs the dev stack starts with `make up`. No command
prints a key: `.env` is only checked with `grep -c` and patterns.

Each is run **before** (in Phase 1, with no change under `app/`, the
`Makefile` or the compose files) and **after** (Phase 2 done).

### Commands

1. **`make up` without `.env`.** Copy `.env` to the session scratchpad,
   remove it, run `make up` and `wait_api`, then:
   `test -f .env && grep -cE '^API_KEYS=[0-9a-f]{64}$' .env`, and
   `docker compose logs --no-log-prefix api | grep -c 'Startup check
   passed'`. Then put the saved `.env` back and run `make up`, so the
   user's key is unchanged (`cmp` with the copy exits 0).
   - Before: no `.env` is created; the api still starts, since nothing
     reads `API_KEYS`.
   - After: `.env` exists with one 64-hex key, and the api passes its
     startup check.
2. **The runtime image without a key.**
   - `timeout 60 docker run --rm nevis-search-api:runtime`, with no
     environment: before, it doesn't fail on settings (it fails later,
     reaching no OpenSearch, or is stopped by `timeout`); after, it exits
     non-zero at once with pydantic's error naming `api_keys` (`Field
     required`). (Epic AC)
   - `timeout 60 docker run --rm -e 'API_KEYS=marker-7f3a,'
     nevis-search-api:runtime 2>&1 | grep -c marker-7f3a`: after, `0`,
     and the output names `api_keys`. (AC4)
3. **Open routes on the dev stack.** After `make up` and `wait_api`:
   `curl -s -o /dev/null -w '%{http_code}'` for `/docs` and
   `/openapi.json`, with no key: `200` before and after. `curl -s
   http://127.0.0.1:8000/openapi.json | grep -c securitySchemes`: `0`
   before and after (no business route yet).
4. **The test project gives `tools` a key.** `docker compose -p
   nevis-test -f docker-compose.yml -f docker-compose.test.yml config
   tools | grep -c 'API_KEYS'`: `0` before, `1` after.
5. **`make help`** shows the new `up` line after the change.

### Success Criteria

#### Automated Verification

- [ ] Each command above is recorded, before and after, with its output
      and `(exit N)`, in
      `meta/validations/2026-12-07-0029-api-key-authentication.md`, and
      gives the results stated. Any deviation is written up there and
      pointed to from this box.
- [ ] After command 1, `.env` is the user's original file.

#### Manual Verification

- None: every check is a recorded command.

---

## Testing Strategy

### Unit Tests

- `Settings`: `API_KEYS` required, parsed, trimmed, rejected when blank,
  with a blank entry, with spaces or non-ASCII; never shown in `repr`,
  dumps or errors; `.env.example` parses.
- The entry point stops without keys.
- `require_api_key`: each key passes; missing, empty, wrong, longer,
  shorter and case-changed keys raise the `401`; every key is compared
  with `compare_digest` on bytes; a non-ASCII header doesn't raise
  `TypeError`.
- 0026's filter with no configured fields keeps the keys out of every
  log shape the settings and header can take.

### Component Tests

- `401` with `WWW-Authenticate: ApiKey` for each bad key; `200` for each
  configured key; only `X-API-Key` is read.
- Open routes, `/docs` and `/openapi.json` without a key.
- The order of checks without a key, including the known malformed-JSON
  `400`.
- The OpenAPI security scheme, per-operation `security` and `401`; an app
  with no business routes has none.
- No key in any log line during requests.

### Integration Tests

- None new. `make test-integration` runs with the compose key.

### Acceptance criteria → tests

| Acceptance criterion | Tests and checks |
|---|---|
| AC1: no, empty or wrong key → `401` with `WWW-Authenticate: ApiKey` (component) | `test_auth.py::test_a_missing_empty_or_wrong_key_returns_401`, `::test_the_key_is_read_only_from_x_api_key`, `::test_a_non_ascii_key_returns_401`; `test_dependencies.py::test_a_missing_or_wrong_key_raises_401` |
| AC2: either of two keys → `200` (component) | `test_auth.py::test_either_configured_key_returns_200`; `test_dependencies.py::test_a_configured_key_passes` |
| AC3: `/docs`, `/openapi.json` and an open route without a key; the security scheme (component) | `test_auth.py::test_open_routes_need_no_key`, `::test_the_openapi_schema_declares_the_api_key_scheme`; Phase 3 command 3 |
| AC4: no `API_KEYS` → settings fail naming the variable, no key value in the error (unit) | `test_config.py::test_api_keys_are_required`, `::test_rejects_invalid_api_keys`, `::test_a_settings_error_names_the_variable_but_not_the_value`; `test_asgi.py::test_module_stops_without_api_keys`; Phase 3 command 2 |
| AC5: the key never in log output (unit, with 0026's filter) | `test_redaction.py::test_the_configured_api_keys_never_reach_a_log_line`; `test_auth.py::test_the_key_never_appears_in_log_output` |
| AC6: `make check` and `make test-integration` pass | Phase 2 success criteria |
| Requirement: constant-time comparison with each key | `test_dependencies.py::test_every_key_is_compared_with_compare_digest` |
| Requirement: `up: .env` | Phase 3 command 1 |
| Requirement: test key in the settings fixture, `test_asgi.py` and the integration `tools` | `tests/conftest.py::environment`; Phase 3 command 4; `make test-integration` |
| Tests written first | Phase 1 red runs in the validation file |

## Performance Considerations

- One header read and one `compare_digest` per configured key per business
  request: negligible. Open routes are unchanged.

## Migration Notes

- `API_KEYS` becomes required. An existing `.env` from `make env` already
  has it; without `.env`, `make up` now creates one. Any other way of
  running the api needs `API_KEYS` set.
- Rollback: revert the commit. There is no state.

## References

- Ticket: `meta/tickets/0029-api-key-authentication.md`
- Epic: `meta/tickets/0024-step-2-api-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (5.1, 5.3,
  6.1, 6.6, 6.7, 7.2, 8.4)
- Decisions: `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Earlier tickets: `meta/prs/0026-log-redaction.md` (always-redacted
  names, `hide_input_in_errors`), `meta/prs/0028-problem-details-errors.md`
  (`problem_response`, `http_error`, the note on body decoding before
  dependencies), `meta/plans/2026-12-07-0028-problem-details-errors.md`
  (red-run commands), `meta/plans/2026-12-07-0025-json-logging.md` (Phase 3
  helpers), `meta/notes/unattended-run-log.md`
- Code: `app/config.py`, `app/main.py`, `app/api/errors.py`,
  `app/logging/redaction.py`, `Makefile`, `docker-compose.test.yml`,
  `tests/conftest.py`, `tests/component/conftest.py`,
  `tests/unit/test_config.py`, `tests/unit/test_asgi.py`
- Library code: FastAPI 0.165 `fastapi/security/api_key.py`
  (`APIKeyHeader`, `auto_error`), `fastapi/routing.py`
  (`get_request_handler`: body read before `solve_dependencies`)
