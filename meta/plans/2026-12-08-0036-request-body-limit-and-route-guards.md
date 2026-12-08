---
date: "2026-12-08T07:00:00+00:00"
type: plan
skill: create-plan
ticket: "0036"
status: complete
---

# 0036: Request Body Limit and Route Guards Implementation Plan

## Overview

This ticket takes 0029's three follow-ups, which all protect the routes with
bodies that step 3 adds:

- **A body limit.** A new setting, `REQUEST_BODY_MAX_BYTES`: a positive
  integer, default `262144` (256 KiB). A body over it gets `413`
  problem+json with title `Content Too Large` (RFC 9110). The check runs
  before the body is parsed and before the key check, and the request line
  logs `413`. There are two layers:
  - **A declared `Content-Length` over the limit** is refused by a new
    `ContentLengthLimitMiddleware`, directly inside `RequestIdMiddleware`,
    before routing.
  - **A streamed body (chunked, no `Content-Length`)** is counted as it is
    read by FastAPI 0.165's own `max_body_size`. Past the limit, FastAPI
    raises an `HTTPException(413)`, and 0028's handler turns it into
    problem+json (Key Discoveries).
- **OpenAPI documents the `413`** on every operation with a request body.
- **An allowlist test.** A component test over the real app's OpenAPI:
  every operation except `GET /health` declares the `ApiKey` security.
- **API keys are checked however they are passed.** An `AfterValidator` on
  `ApiKeys` rejects an empty tuple and any empty or non-visible-ASCII key,
  from the environment or passed in code, with the same message.
- **Docs.** Design 5.1, 5.3, 5.4, 6.1, 6.7, 7.2 and 8.4, `.env.example` and
  the README record the limit and the `413`.

Under CLAUDE.md rule 3, as amended for `/orchestrate`:

- **Phase 1 is tested first.** The agent writes the failing unit and
  component tests, runs them through `make`, and keeps the output. No file
  under `app/` changes in this phase. The allowlist test is a guard: it
  passes on today's code and must still pass after Phase 2.
- **Phase 2** is the code, `.env.example` and the documentation, worked on
  until `make check` and `make test-integration` pass.
- **Phase 3 is checked by commands.** It covers three things the test
  suites can't show: the runtime image under uvicorn, the settings check in
  the runtime image, and the allowlist test failing once on a public
  router. Each command runs before the change (in Phase 1, before anything
  else) and after it. The allowlist demonstration runs only after.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-08-0036-request-body-limit-and-route-guards.md`.

**Recording rule.** Save each command's output, stdout and stderr merged,
to its own new file under the session scratchpad
(`$S/out/NN-<name>.txt`, with `NN` a running number). Never overwrite or
append to an earlier file. A rerun gets a new number. Paste a validation
block only from one of these files, unchanged, or trimmed with a note
saying where. Name each block's file in the validation, so a reviewer can
compare the two. 0035's review found a pasted output that hadn't come from
its run; this rule prevents that.

## Current State Analysis

- **`app/api/middleware.py`** has `RequestIdMiddleware`, the outermost
  layer. `Api.build_middleware_stack` in `app/main.py:24-25` wraps the
  whole FastAPI stack in it, outside Starlette's `ServerErrorMiddleware`.
  It sets `X-Request-ID` on every response and logs one `Request handled`
  line with the status.
- **`app/main.py:50`** builds `Api(lifespan=..., exception_handlers=...)`
  with no body limit. `create_app` includes `health.router` on the app
  itself (public) and a per-app business router carrying
  `Depends(require_api_key)`, fed by `BUSINESS_ROUTERS`, which is still
  `()`.
- **`app/api/errors.py`:**
  - `TITLES = {422: "Unprocessable Content"}`. Any other title is
    `HTTPStatus(status).phrase`, which for `413` is Python 3.12's `Request
    Entity Too Large`.
  - `http_error` renders any Starlette `HTTPException` as problem+json with
    its status, detail and headers.
  - `document_problems` adds `400` and `415` to operations with a
    `requestBody`, and `401` to operations with `security`.
- **`app/config.py`:** `_parse_api_keys` (`:56-62`) checks only string
  input. A tuple passed directly goes through unchecked, so `Settings(api_keys=())` and `Settings(api_keys=(SecretStr(""),))` are accepted. `require_api_key`
  then compares `b""` with `b""` for a request with no header, which
  matches. There's no body limit setting.
- **Tests:**
  - `tests/component/test_app.py:28-32`,
    `test_the_app_has_only_the_health_route`, pins today's paths. 0040
    changes it when the first business route arrives.
  - `tests/component/test_auth.py` has its own routers and an
    `app.get("/test/open")` route, so it can't guard the real app.
  - `tests/unit/test_config.py:241-251` has
    `test_api_keys_can_be_passed_directly` and the environment-only
    `test_rejects_invalid_api_keys`.
  - Counts on `ticket/0036-request-body-limit-and-route-guards` (collected
    2026-12-08, before any change): unit 483, component 84, integration 43.
- **Docs:**
  - Design 5.3 and 8.4 and the README say a body FastAPI can't read or
    parse gets `400` without a key. They say nothing about size.
  - Design 6.7 and `.env.example` have no body limit.
  - Design 8.4 says business routers are registered only through
    `BUSINESS_ROUTERS`, but no test enforces it.

### Key Discoveries

Probed on 2026-12-08 in WSL Ubuntu, in the `tools` image, with scripts and
outputs in the session scratchpad (`p36/`: `proto.py`, `e_asgi.py`,
`f_socket.py`, `g_settings.py`). Nothing in the repo was changed. Versions:
fastapi 0.165.0, starlette 1.10.0, uvicorn 0.55.0, httptools 0.9.0, h11
0.16.0, httpx 0.29.0, pydantic 2.14.4.

- **uvicorn has no body size limit** (the ticket's assumption holds):
  - A raw-socket `POST` of 10 MiB to a plain app was read in full, both
    with `Content-Length` and chunked (`{"n":10485760}`).
  - uvicorn's options cover headers (`h11_max_incomplete_event_size`, 16
    KiB, and only for h11), concurrency (`limit_concurrency`) and
    WebSocket messages (`ws_max_size`). None covers HTTP bodies.
  - `--http auto` uses httptools, which is installed with
    `uvicorn[standard]`. The `Dockerfile`'s `CMD` uses the default.
  - A malformed `Content-Length` (`abc`) gets uvicorn's own plain-text
    `400 Invalid HTTP request received.` before the app runs.
- **Starlette and FastAPI have a body limit, off by default.** Starlette
  1.10 added `RequestBodyLimitMiddleware` (`max_body_size` on
  `Starlette`, `Router`, `Route`, `Mount`). FastAPI 0.165 exposes it as
  `FastAPI(max_body_size=...)` and on routers and routes. Its
  `AppBodyLimitMiddleware` sits inside `ServerErrorMiddleware` and outside
  the user middleware and `ExceptionMiddleware`. Without `max_body_size`,
  `Request.body()` has no limit. Starlette's `max_part_size` (1 MiB)
  applies only to multipart forms, which this API doesn't use.
- **How the built-in limit behaves** (in-process, limit 1024, a keyed
  business router with a `POST /body` that takes a model and a `GET
  /nobody` with no body):
  - It wraps `receive`. Each chunk read is counted, and past the limit it
    raises `_RequestBodyTooLarge`, an `HTTPException(413, "Content Too
    Large")`. FastAPI reads the body before it solves dependencies, and
    re-raises an `HTTPException` from the body read
    (`fastapi/routing.py:505-507`) rather than turning it into its `400`.
    So `ExceptionMiddleware` hands it to our `http_error`, and a chunked
    body one byte over gets `413` problem+json, with or without a key.
    The route never runs.
  - **With a declared length over the limit, its answer is plain text.**
    Its `send` wrapper replaces any response with `PlainTextResponse("Content
    Too Large", 413)` when `Content-Length` is over the limit
    (`starlette/middleware/body_limit.py:115-122`). That includes our
    problem+json `413`, and the response of a route that never read the
    body: `GET /nobody` with an over-long body *ran the route*, then
    answered `text/plain` `413`.
  - A chunked body sent to a route that never reads it isn't counted: `GET
    /nobody` gave `200`, and an unknown path gave `404`. Nothing reads or
    parses it.
- **A `Content-Length` check in front makes both cases problem+json.** A
  prototype `ContentLengthLimitMiddleware` was placed directly inside
  `RequestIdMiddleware`, around the stack built with `max_body_size`. It
  answers `problem_response(413, "Content Too Large")` when the declared
  length is over the limit, without calling the app. Results:

  | Request (limit 1024) | Built-in only | Check in front + built-in |
  |---|---|---|
  | `Content-Length` 1025, `POST /body`, no key or key | `413` `text/plain` | `413` problem+json, route not run |
  | chunked 1025, `POST /body`, no key or key | `413` problem+json | `413` problem+json, route not run |
  | 1024, `POST /body`, key | `200` | `200` |
  | 1024, `POST /body`, no key | `401` | `401` |
  | `Content-Length` 1025, `GET /nobody`, key | route ran, then `413` `text/plain` | `413` problem+json, route not run |
  | `Content-Length` 1025, unknown path | `413` `text/plain` | `413` problem+json |
  | 1025 bytes of `text/plain`, malformed, key | `413` | `413` (before `415` and `400`) |
  | chunked 1025, `GET /nobody` / unknown path | `200` / `404` | `200` / `404` |

  Every response carried `X-Request-ID`. With the check in front, the
  built-in's `Content-Length` branch is never reached. Only its count of a
  streamed body is used.
- **The same under real uvicorn** (httptools, limit 262144, raw sockets):
  - At the limit, `200`, with `Content-Length` or chunked.
  - One byte over, `413` problem+json with `X-Request-ID`, with
    `Content-Length` or chunked.
  - 10 MiB with `Expect: 100-continue`, headers only: `413` at once, with
    no `100 Continue`, so the client never sends the body.
  - 10 MiB sent blindly, with `Content-Length` or chunked: the client
    still reads the `413`, with no reset.
  - The status line reads `413 Request Entity Too Large`. uvicorn writes
    Python's phrase there. The problem body's `title` is `Content Too
    Large`, as the ticket asks.
- **`Content-Length` parsing.** Starlette's own helper uses `int()`, which
  accepts `+1`, ` 1 ` and `1_0`. uvicorn rejects malformed values first,
  but in-process tests and other servers may not. The check therefore acts
  only on ASCII digits (`isascii() and isdigit()`) and leaves anything else
  to the server and to the streamed count. `isdigit()` alone is true for
  `²` (latin-1 `\xb2`), on which `int()` raises.
  *As changed in review round 1:* the check also strips leading zeros and
  refuses a value with more digits than the limit before calling `int()`,
  so a value over 4300 digits can't raise. The sketch below and the
  middleware count (6, now 8; unit 502) predate that. See the validation.
- **httpx sends a generator body chunked.** With `content=` an async
  generator, `httpx.ASGITransport` sends `transfer-encoding: chunked` and
  no `content-length`, one `http.request` message per chunk. The
  component tests can check `response.request.headers` to show the case
  is really chunked.
- **The settings** (a `Settings` copy with the proposed types):
  - **API keys.** An `AfterValidator` on `ApiKeys` that requires a
    non-empty tuple whose every key fullmatches `[!-~]+` rejects all of
    these with `loc` `("api_keys",)`, the message `Value error, must be one
    or more comma-separated keys of visible ASCII characters`, and no
    value in the error text:
    - passed directly: `()`, `(SecretStr(""),)`, `("",)`, a key with a
      space, a non-ASCII key, a good key with an empty one;
    - from the environment: `""`, `" "`, `key-1,,key-2`, `key-1,`, `kéy-1`,
      `two words`.

    `" key-1 , key-2 "` still gives two trimmed keys, and a list or a tuple
    of `SecretStr` still works. With that check in place,
    `_parse_api_keys` only splits and trims.
  - **`REQUEST_BODY_MAX_BYTES` as `PositiveInt`** accepts `262144`, `1`,
    ` 1024 `, `1_024` and `1.0`. It rejects `0` and `-1` ("greater than
    0"), and `1.5`, `abc`, `""`, `1e6` and `true` ("valid integer"), all
    naming `request_body_max_bytes`. `1.0` passing is pydantic's lax mode,
    as for the existing timeouts. FastAPI's own `validate_max_body_size`
    accepts any non-negative `int`, so every valid setting is valid there.

## Desired End State

- **`app/config.py`:**
  - `request_body_max_bytes: PositiveInt = 262144`, after `api_keys`.
  - `ApiKeys` gains `AfterValidator(_check_api_keys)`.
  - `_parse_api_keys` only splits and trims a string.
- **`app/api/errors.py`:** `TITLES[413] = "Content Too Large"`.
  `document_problems` adds a `413` `Problem` response to every operation
  with a `requestBody`.
- **`app/api/middleware.py`:** `ContentLengthLimitMiddleware(app,
  max_bytes)`.
- **`app/main.py`:** `Api` takes `max_body_bytes`, passes it to FastAPI as
  `max_body_size`, and builds `RequestIdMiddleware(ContentLengthLimitMiddleware(<FastAPI stack>, max_body_bytes))`. `create_app` passes
  `settings.request_body_max_bytes`.
- **Tests:**
  - `tests/component/test_body_limit.py` (new, 17 tests).
  - The allowlist test in `tests/component/test_app.py` (1).
  - Unit tests in `test_config.py` (10), `test_errors.py` (1) and
    `test_middleware.py` (6).
  - Counts: unit 500 (483 + 17), component 102 (84 + 18), integration 43.
    Coverage stays at 100% (at least 90%).
- **`.env.example`:** `REQUEST_BODY_MAX_BYTES=262144`, after `API_KEYS`.
- **Docs:** design 5.1, 5.3, 5.4, 6.1, 6.7, 7.2 and 8.4, and the README's
  "Authentication" and "Errors" sections, match.
- **Checks:** `make check` and `make test-integration` pass, and Phase 3's
  commands give the results stated.

## What We're NOT Doing

- **No limit on a streamed body that nothing reads.** A chunked body sent
  to a route without a body parameter, or to an unknown path, is never
  read, so it isn't counted or parsed. uvicorn discards it. Only a
  declared `Content-Length` is refused before routing.
- **No own byte counting.** FastAPI's `max_body_size` already counts a
  streamed body and raises an `HTTPException(413)` that our handler
  renders. The new middleware adds only what it lacks: a problem+json
  `413` before routing for a declared length.
- **No per-route limits.** One limit for the whole app. 0042 adds the check
  that it stays above the largest valid document body.
- **No limit on the time to send a body** (slow-client attacks). That is
  the server's or a proxy's job, and future work with rate limiting (8.4).
- **No change to uvicorn's options** or the `Dockerfile`.
- **No allowlist check of routes outside OpenAPI.** The 0029 review also
  suggested checking plain Starlette routes and routes with
  `include_in_schema=False`. The ticket asks for a test over the real app's
  OpenAPI, so that is what this plan builds.
- **No change to `test_the_app_has_only_the_health_route`.** 0040 changes
  it with the first business route.
- **No other 0029 review items.** The shared `401` constant, the
  `WWW-Authenticate` header in OpenAPI, the placeholder key and the
  two-key fixture stay as they are.
- **No custom `413` detail.** The detail is `Content Too Large`, the one
  Starlette's exception carries, so both layers give the same body
  (Routine decisions).
- **No simplify, review or ticket-closing steps** in this plan. The
  orchestrator runs those.

## Implementation Approach

Three phases:

1. **Tests first.** Record the baseline and Phase 3's "before" commands.
   Then write the unit and component tests, run red, and show the
   allowlist guard passing on today's code.
2. **The code and the docs.** The setting, the key check, the middleware,
   `Api`, the OpenAPI `413`, `.env.example`, the design and the README.
3. **Commands,** after the change: the runtime image under uvicorn, the
   settings check, and the allowlist test failing once on a public router.

### Sketches

`app/api/middleware.py`:

```python
from app.api.errors import problem_response

TOO_LARGE = "Content Too Large"


class ContentLengthLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            length = Headers(scope=scope).get("content-length", "")
            if length.isascii() and length.isdigit() and int(length) > self.max_bytes:
                await problem_response(413, TOO_LARGE)(scope, receive, send)
                return
        await self.app(scope, receive, send)
```

`app/main.py`:

```python
class Api(FastAPI):
    def __init__(self, *, max_body_bytes: int, **kwargs: Any) -> None:
        super().__init__(max_body_size=max_body_bytes, **kwargs)
        self.max_body_bytes = max_body_bytes

    def build_middleware_stack(self) -> ASGIApp:
        stack = super().build_middleware_stack()
        return RequestIdMiddleware(ContentLengthLimitMiddleware(stack, self.max_body_bytes))

...
    app = Api(
        lifespan=lifespan,
        exception_handlers=ERROR_HANDLERS,
        max_body_bytes=settings.request_body_max_bytes,
    )
```

`app/config.py`:

```python
API_KEYS_RULE = "must be one or more comma-separated keys of visible ASCII characters"


def _parse_api_keys(value: object) -> object:
    return tuple(key.strip() for key in value.split(",")) if isinstance(value, str) else value


def _check_api_keys(keys: tuple[SecretStr, ...]) -> tuple[SecretStr, ...]:
    if not keys or not all(API_KEY.fullmatch(key.get_secret_value()) for key in keys):
        raise ValueError(API_KEYS_RULE)
    return keys


ApiKeys = Annotated[
    tuple[SecretStr, ...],
    NoDecode,
    BeforeValidator(_parse_api_keys),
    AfterValidator(_check_api_keys),
]
```

`app/api/errors.py`:

```python
TITLES = {413: "Content Too Large", 422: "Unprocessable Content"}
...
            if "requestBody" in operation:
                responses["400"] = documented("Malformed JSON", "Problem")
                responses["413"] = documented(
                    "Body larger than REQUEST_BODY_MAX_BYTES", "Problem"
                )
                responses["415"] = documented("Content-Type isn't application/json", "Problem")
```

The allowlist test, in `tests/component/test_app.py`:

```python
OPEN_OPERATIONS = {("/health", "get")}


async def test_every_operation_but_the_open_ones_needs_the_api_key(
    client: httpx.AsyncClient,
) -> None:
    document = (await client.get("/openapi.json")).json()
    operations = {
        (path, method): operation
        for path, item in document["paths"].items()
        for method, operation in item.items()
    }

    assert OPEN_OPERATIONS <= set(operations)
    for key, operation in operations.items():
        expected = None if key in OPEN_OPERATIONS else [{"ApiKey": []}]
        assert operation.get("security") == expected, key
```

The sketches fix the behaviour. Names, wording and code may change as long
as the tests stay as planned.

### Routine decisions

- **Built-in counting, our own `Content-Length` check.** The alternatives:
  - FastAPI's `max_body_size` alone answers a declared over-long body with
    plain text, and runs a route that doesn't read the body first (Key
    Discoveries). That breaks 5.4's "every error is problem+json".
  - Our own middleware doing both the length check and the counting is
    about ten more lines, and duplicates what FastAPI already does.

  So the new middleware checks only the declared length. FastAPI counts the
  stream.
- **The check sits directly inside `RequestIdMiddleware`**, outside
  `ServerErrorMiddleware` and FastAPI's body limit. That way its `413`
  carries `X-Request-ID` and is logged, and the built-in's `send` wrapper
  never sees it. As a user middleware (`app.add_middleware`), it would sit
  inside the built-in, and its `413` would be replaced by plain text. Design
  6.5 says `RequestIdMiddleware` must stay the outermost layer; it does.
- **`Api` takes `max_body_bytes`** and passes it on as `max_body_size`, so
  both layers read one value. FastAPI types `max_body_size` as `int |
  None`, so a separate `int` attribute avoids a `None` branch. Reading
  `self.state.settings` in `build_middleware_stack` was the alternative,
  but it depends on `create_app` setting the state first.
- **The detail is `Content Too Large`.** Starlette's `_RequestBodyTooLarge`
  carries that detail, and our middleware uses the same, so a client gets
  one body whichever layer refused. The README and design give the limit.
  The detail matches the title, as for `404` and `405`.
- **Every route gets the `Content-Length` check**, open ones included
  (`/health`, `/docs`). No route takes a body that large, and refusing
  before routing is the point.
- **`PositiveInt`** for the setting, the ticket's "positive integer", with
  no upper bound. Pydantic's lax mode accepts `1.0`, as it does for the
  timeouts.
- **The API key rule moves to an `AfterValidator`** and keeps today's
  message. The ticket asks for the same message on both paths, and the
  0029 review's first suggestion was this one. Making
  `require_api_key` refuse an empty header as well was the alternative; a
  setting that can't hold an empty key makes that unnecessary.
- **The component tests use a 1024-byte limit** from the environment
  (`REQUEST_BODY_MAX_BYTES=1024`), which also shows the setting reaches the
  app. The default is pinned in `test_config.py`'s `DEFAULTS`, and on the
  running api in Phase 3.
- **The allowlist is `(path, method)` pairs over the OpenAPI document**,
  with open operations required to have *no* `security`. The test also
  fails if `GET /health` disappears or gains a key. `/docs` and
  `/openapi.json` aren't OpenAPI operations, so they need no entry.
- **The allowlist demonstration edits `app/main.py` temporarily** in Phase
  3. After Phase 2 the file has uncommitted changes, so it is copied aside
  first, restored afterwards, and checked byte-identical with `cmp`. `git
  diff` can't show that.
- **Setting and docs placement:** the field after `api_keys`; the
  `.env.example` line after `API_KEYS`; the design 6.7 row after
  `DOCUMENT_CONTENT_MAX_CHARS`, the limit it must stay above.

## Phase 1: Baseline and the tests (tests first)

### Overview

Record the baseline and Phase 3's "before" commands. Then write the tests
and run them through `make`. No file under `app/` and no `.env.example`
line changes in this phase.

### Changes Required

#### 1. Baseline (validation, "Before")

- `git status --porcelain` is empty, apart from this plan, and the branch
  is `ticket/0036-request-body-limit-and-route-guards`.
- The counts: `docker compose run --rm -T tools pytest -m <suite>
  --collect-only -q | tail -1` for `unit`, `component` and `integration`
  gives 483, 84 and 43.
- `make check` (with coverage) passes.
- Phase 3's commands 1 and 2, "before".

#### 2. `tests/unit/test_config.py`

- `DEFAULTS` gains `"request_body_max_bytes": 262144`.
- `test_values_come_from_the_environment` sets
  `REQUEST_BODY_MAX_BYTES=1024` and asserts it.
- New `test_rejects_a_body_limit_that_is_not_a_positive_integer`,
  parametrised over `0`, `-1`, `1.5`, `abc` and `""`, through
  `assert_rejected("REQUEST_BODY_MAX_BYTES")` (5).
- New `test_api_keys_passed_directly_are_checked_like_the_environment`,
  parametrised over `()`, `(SecretStr(""),)`, `(SecretStr("two
  words"),)`, `(SecretStr("kéy-1"),)` and `(SecretStr("key-1"),
  SecretStr(""))` (5). Each `Settings(api_keys=value)` raises a
  `ValidationError` with one error, whose `loc` is `("api_keys",)` and
  whose `msg` equals the `msg` from `API_KEYS=""` in the environment.
  `str(error)` contains `api_keys`. For `(SecretStr("two words"),)` it
  doesn't contain `two words`.
- `test_api_keys_can_be_passed_directly` and
  `test_env_example_lists_every_setting_with_its_default` stay. The second
  fails until `.env.example` has the line.

#### 3. `tests/unit/test_errors.py`

New `test_the_413_title_follows_rfc_9110`: `problem_response(413, "Content
Too Large")` has title `Content Too Large`.

#### 4. `tests/unit/test_middleware.py`

With `ContentLengthLimitMiddleware` from `app.api.middleware`, a limit of
10, and an inner app that records its calls and answers `200`:

- `test_the_length_check_passes_other_scopes_through`: a `lifespan` scope
  reaches the inner app with the same `scope`, `receive` and `send`.
- `test_a_content_length_that_is_not_digits_is_left_to_the_server`,
  parametrised over the raw header values `b"abc"`, `b"-1"`, `b"+11"`,
  `b"1e3"` and `b"\xb2"` (5). The inner app is called, and nothing raises.

The over-limit and at-limit cases are the component tests' job.

#### 5. `tests/component/test_body_limit.py` (new)

Module fixtures:

- `settings`: the `environment` fixture plus `API_KEYS` set to
  `TEST_API_KEYS` and `REQUEST_BODY_MAX_BYTES=1024`.
- `app`: `create_app(settings, routers=(router,))`. The router has `POST
  /test/business-body`, taking a `Payload` (`name: str`), and `GET
  /test/business`, with no body. Both append to a `ran` list fixture.
- Helpers:
  - `body_of(size)`: `{"name": "xxx…"}` padded to exactly `size` bytes.
  - `send(client, method, path, body, mode, headers)`: posts the bytes
    as-is (`content-length`), or as an async generator of 100-byte chunks
    (`chunked`).

  In chunked mode a test asserts `"content-length" not in
  response.request.headers`, and that `transfer-encoding` is `chunked`.
- `assert_too_large(response)`: status `413`, `content-type`
  `application/problem+json`, body `{"type": "about:blank", "title":
  "Content Too Large", "status": 413, "detail": "Content Too Large"}`,
  `X-Request-ID` present.

Tests (17):

- `test_a_body_over_the_limit_returns_413_and_the_route_never_runs`:
  1025 bytes to `POST /test/business-body`, parametrised over mode
  (`content-length`, `chunked`) and key (none, a valid key) (4).
  `assert_too_large`, and `ran == []`.
- `test_a_body_at_the_limit_is_accepted`: 1024 bytes with a key, both
  modes (2). `200`, `ran == ["body"]`.
- `test_a_body_at_the_limit_without_a_key_still_gets_401`: both modes (2).
  `401`, `ran == []`.
- `test_the_413_comes_before_415_and_400`: 1025 bytes with a key, both
  modes, as `text/plain`, and as malformed JSON (`{"name": ` padded) with
  `application/json` (4). `assert_too_large`.
- `test_a_declared_length_over_the_limit_is_refused_before_routing`: 1025
  bytes with `content-length` to `GET /test/business` with a key, and to
  `POST /no-such-path` (2). `assert_too_large`, and `ran == []`. Without
  the middleware, the first would run the route, and both would answer
  plain text.
- `test_the_413_is_on_the_request_line`: both modes (2), with the `logs`
  fixture. The one `Request handled` line has `status` `413` and the
  response's `X-Request-ID` as `request_id`.
- `test_the_openapi_schema_documents_the_413_on_operations_with_a_body`
  (1): `POST /test/business-body` has a `413` response whose only content
  is `application/problem+json` with `$ref`
  `#/components/schemas/Problem`. `GET /test/business` has no `413`.

#### 6. `tests/component/test_app.py`

New `test_every_operation_but_the_open_ones_needs_the_api_key`, as
sketched, over the real app (`create_app(settings)` from the component
`app` fixture).

### Success Criteria

#### Automated Verification

- [x] `git status --porcelain app/ .env.example` is empty at the end of
      the phase.
- [x] **Red run** (validation, Phase 1):
  - `make test-unit` fails or errors only on these:
    - `test_defaults_follow_the_design`,
      `test_values_come_from_the_environment`, the five body-limit cases,
      the five direct API key cases,
      `test_env_example_lists_every_setting_with_its_default`;
    - `test_the_413_title_follows_rfc_9110`;
    - `test_middleware.py`, which errors at collection because
      `ContentLengthLimitMiddleware` doesn't exist yet.

    A collection error makes `make test-unit` exit 2, as in 0035. Show the
    rest with `docker compose run --rm -T tools pytest -m unit
    --continue-on-collection-errors`: every other unit test passes.
  - `make test-component` fails exactly 13 tests in
    `test_body_limit.py`. The four at-limit tests and every other
    component test pass, including the new allowlist test (the guard).
    *As run:* `make test-component` exited 2 on the collection error in
    `tests/unit/test_middleware.py`; the 13 failures were shown with
    `--continue-on-collection-errors`. Simplify later merged
    `test_the_413_title_follows_rfc_9110` into
    `test_the_title_follows_rfc_9110`. See the validation.
  - `make lint` passes.
  - `make typecheck` fails only on names that don't exist yet:
    `ContentLengthLimitMiddleware` and `request_body_max_bytes`.

---

## Phase 2: The code and the docs

### Overview

Make Phase 1's tests pass, add the `.env.example` line, and bring the
design and the README up to date.

### Changes Required

#### 1. Code

- **`app/config.py`:** `PositiveInt` imported from pydantic;
  `request_body_max_bytes: PositiveInt = 262144` after `api_keys`;
  `_check_api_keys` and the new `ApiKeys`, as sketched.
- **`app/api/errors.py`:** `TITLES[413]`, and the `413` in
  `document_problems`, as sketched.
- **`app/api/middleware.py`:** `ContentLengthLimitMiddleware`, as
  sketched.
- **`app/main.py`:** `Api.__init__` and `build_middleware_stack`, and
  `create_app` passing the setting, as sketched.

#### 2. `.env.example`

`REQUEST_BODY_MAX_BYTES=262144` after `API_KEYS=...`.

#### 3. Design (`meta/research/2026-12-01-search-api-architecture.md`)

- **5.1:** add `413` to the error lists of both `POST` rows. After "All
  business endpoints require `X-API-Key`", add: "A request body over
  `REQUEST_BODY_MAX_BYTES` gets `413` (5.3)."
- **5.3:**
  - A table row after the first: "Body larger than
    `REQUEST_BODY_MAX_BYTES` (declared or streamed)" | "— (no limit)" |
    "**`413 Content Too Large`**".
  - A paragraph after the table's notes: a declared `Content-Length` over
    the limit is refused before routing, by `ContentLengthLimitMiddleware`
    inside the request-ID middleware. A streamed body is counted as it is
    read, by FastAPI's `max_body_size`, which raises before parsing. So
    `413` comes before `415`, `400` and the key check. A streamed body
    that no route reads is never counted.
  - The key-check paragraph: "a body over the limit gets `413` first; a
    body FastAPI can't read or parse … `400` without a key".
- **5.4:**
  - `title` is the RFC 9110 phrase, "`Content Too Large` for `413`, which
    Python 3.12 calls `Request Entity Too Large`".
  - The list of later errors built by `problem_response` gains `413`.
  - The OpenAPI sentence documents "the `400`, `413`, `415` and `422`
    responses".
- **6.1:** `middleware.py`: "X-Request-ID; the `Content-Length` limit".
- **6.7:** a row after `DOCUMENT_CONTENT_MAX_CHARS`:
  `REQUEST_BODY_MAX_BYTES` | `262144` | "Largest request body in bytes;
  over it, `413` before the body is parsed or the key checked (5.3). Must
  stay above the largest valid body: 200 title and 20,000 content
  characters, each a JSON `\uXXXX` surrogate pair, is about 243 KB (0042
  checks it)".
- **7.2:** the status code list gains "`413` for a body over the limit,
  with or without `Content-Length`, before the key".
- **8.4:**
  - **Keys:** "the same rules apply when `Settings` is built in code, not
    only from the environment".
  - **Responses:** "a body over `REQUEST_BODY_MAX_BYTES` gets `413` before
    the key is checked, so an anonymous caller can make the server read at
    most that many bytes of a body".
  - **Which routes need a key:** "A component test over the real app's
    OpenAPI fails if any operation other than `GET /health` lacks the
    `ApiKey` security, so a router added with `app.include_router` can't
    become public unnoticed."

#### 4. README

- **"Authentication":**
  - The pre-auth paragraph starts with "A body over
    `REQUEST_BODY_MAX_BYTES` gets `413` before anything else".
  - A sentence: a test fails if a business endpoint is added without the
    key.
- **"Errors":**
  - A table row: "The body is larger than `REQUEST_BODY_MAX_BYTES`
    (default 262144 bytes, 256 KiB), with or without `Content-Length`" |
    `413`.
  - The note under the table: "`413` comes first: a body over the limit
    isn't read to the end or parsed". A declared length over the limit is
    refused for any path; a streamed body only when a route reads it.
  - The `/docs` paragraph gains "the `413`" next to the `400` and `415`.

### Success Criteria

#### Automated Verification

- [x] `make check` passes, coverage 100% (at least 90%).
- [x] `make test-integration` passes (43). `create_app` changed, and the
      integration lifespan test goes through it.
- [x] Counts: unit 500, component 102, integration 43.
- [x] `grep -n REQUEST_BODY_MAX_BYTES .env.example README.md
      meta/research/2026-12-01-search-api-architecture.md` lists the
      `.env.example` line, the README's two sections and the design's 5.1,
      5.3, 6.7 and 8.4.
- [x] `grep -rn "Request Entity Too Large" app tests` finds nothing.

---

## Phase 3: Commands (checked by commands)

### Overview

Each block is one WSL script, run from `/mnt/f/Nevis - Backend Home
Assignment` with `pipefail` and stderr merged, using `MSYS_NO_PATHCONV=1
wsl -d Ubuntu -- bash <script>`. The scripts live in the session
scratchpad (`$S`). The WSL VM stops after about 60 s idle, so each block
that needs the stack starts with `make up`. No command reads or prints
`.env`. Every output goes to its own new file under `$S/out/` (the
recording rule). Commands 1 and 2 run **before** (Phase 1, item 1) and
**after** Phase 2. Command 3 runs only after.

The test bodies are made in WSL: `head -c 262144 /dev/zero | tr '\0' x >
$S/at.bin`, and the same with 262145 for `$S/over.bin`. Neither is JSON;
`/health` never reads them.

### Commands

#### 1. The running api (runtime image, uvicorn)

- `make up`, then `curl -s -w "\nHTTP %{http_code}\n"
  http://127.0.0.1:8000/health`. Expected: `200` before and after.
- `curl -s -D - -o $S/out/NN-body.txt -X POST --data-binary @$S/over.bin
  -H "Content-Type: application/json" -H "X-Request-ID:
  probe-0036-<before|after>-cl" http://127.0.0.1:8000/health`, then `cat`
  the body file. Expected:
  - Before: `405` with `Allow: GET`.
  - After: `413`, `content-type: application/problem+json`, `x-request-id:
    probe-0036-after-cl`, and the body with title and detail `Content Too
    Large`.
- The same with `$S/at.bin` (`…-at`). Expected: `405` before and after.
- The same with `$S/over.bin` and `-H "Transfer-Encoding: chunked"`
  (`…-chunked`). Expected: `405` before and after, because `/health`
  never reads a body. This records the limit's stated scope.
- `docker compose logs api | grep probe-0036-<before|after>`. Expected:
  one `Request handled` line per request, with `status` `405`, `405`,
  `405` before, and `413`, `405`, `405` after.

#### 2. The settings in the runtime image

- `docker compose run --rm --no-deps -T -e API_KEYS=probe-key-0036 -e
  REQUEST_BODY_MAX_BYTES=0 api python -c "from app.config import
  Settings; print(Settings().model_dump().get('request_body_max_bytes'))"`.
  Expected:
  - Before: `None`, exit 0; the variable is ignored.
  - After: a `ValidationError` naming `request_body_max_bytes`, exit 1.
- The same without `REQUEST_BODY_MAX_BYTES`. Expected: `None` before,
  `262144` after.
- `grep -n REQUEST_BODY_MAX_BYTES .env.example`. Expected: nothing (exit
  1) before; the line after.

#### 3. The allowlist test fails on a public router (after only)

- `cp app/main.py $S/main.py.saved`.
- Add, with the Edit tool, just before `return app` in `create_app`:

  ```python
      leak = APIRouter()
      leak.add_api_route("/test/leak", lambda: {}, methods=["GET"])
      app.include_router(leak)
  ```

- `docker compose run --rm -T tools pytest
  tests/component/test_app.py -q`. Expected: exit 1, with
  `test_every_operation_but_the_open_ones_needs_the_api_key` failing on
  `('/test/leak', 'get')`. `test_the_app_has_only_the_health_route` fails
  too.
- `cp $S/main.py.saved app/main.py && cmp $S/main.py.saved app/main.py`
  (exit 0). Then the same `pytest` command again. Expected: exit 0.

### Success Criteria

#### Automated Verification

- [x] Each block's commands ran as stated, with output and `(exit N)` in
      the validation, each block pasted from its own `$S/out/` file and
      naming it.
- [x] The "after" results are as expected:
  - the over-long declared body gets `413` problem+json with its
    `X-Request-ID`, and is logged as `413`;
  - `REQUEST_BODY_MAX_BYTES=0` stops the settings naming the variable;
  - the allowlist test fails on the public router and passes again once
    `app/main.py` is restored byte-identical.
- [x] The stack ends healthy (`make ps`), and `git status --porcelain`
      shows only the ticket's files.

#### Manual Verification

- [x] None beyond the recorded commands.

---

## Testing Strategy

### Unit Tests

- The setting: its default, from the environment, five invalid values
  (named in the error).
- API keys passed directly: empty tuple, empty key, a space, non-ASCII,
  and a good key with an empty one, each with the environment's message.
- The `413` title.
- The length check: other scopes pass through; a `Content-Length` that
  isn't ASCII digits is left to the server.

### Component Tests

- One byte over the limit, with `Content-Length` and chunked, without and
  with a key: `413` problem+json with `X-Request-ID`, and the route never
  runs.
- At the limit: accepted with a key, `401` without.
- `413` wins over `415` and `400`.
- A declared length over the limit is refused before routing (a route
  without a body, an unknown path).
- The request line logs `413`.
- OpenAPI documents the `413` only where there is a body.
- The allowlist over the real app's OpenAPI.

### Integration Tests

- Unchanged. They run to show the `create_app` change doesn't affect the
  lifespan.

### Manual Testing Steps

- Phase 3's commands.

## Performance Considerations

- The length check is one header lookup per request.
- FastAPI's count adds one comparison per chunk read.
- A body over the limit is no longer read to the end and parsed. With
  `Expect: 100-continue`, the client doesn't even send it.

## Migration Notes

- None. A new setting with a default; existing `.env` files keep working.
- An `.env` with an empty or malformed `API_KEYS` was already rejected, so
  the stricter check changes nothing for the environment.

## References

- Ticket: `meta/tickets/0036-request-body-limit-and-route-guards.md`
- Epic: `meta/tickets/0031-step-3-write-flows.md`
- PR and review: `meta/prs/0029-api-key-authentication.md`,
  `meta/reviews/prs/0029-api-key-authentication-review-1.md` (the
  `app/config.py:57-58`, `app/main.py:45-48` and `README.md:182-184`
  comments)
- Run log: `meta/notes/unattended-run-log.md` (0029; step 3 drafting,
  decision 4)
- Design: `meta/research/2026-12-01-search-api-architecture.md` (5.1, 5.3,
  5.4, 6.1, 6.5, 6.7, 7.2, 8.4)
- Decisions: `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Code: `app/main.py:23-57`, `app/api/middleware.py`,
  `app/api/errors.py:13,79-110`, `app/config.py:56-62,84`,
  `tests/component/test_app.py:28-32`, `tests/unit/test_config.py:241-251`
- Library: `starlette/middleware/body_limit.py`, `fastapi/_body_limit.py`,
  `fastapi/routing.py:460-516` (in the `tools` image)
