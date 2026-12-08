---
date: "2026-12-08T00:30:00+00:00"
type: plan
skill: create-plan
ticket: "0030"
status: approved
---

# 0030: Health Endpoint and API Health Check Implementation Plan

## Overview

`GET /health` reports OpenSearch and Ollama as up or down, without an API
key, and the `api` service uses it as its compose health check, so `make up`
waits until the startup check has passed:

- **The lifespan keeps the startup context.** After the startup check
  passes, the lifespan stores its `StartupContext` (settings, both clients,
  the embedding model ID) as `app.state.startup`. The clients are still
  closed on shutdown. A dependency, `get_startup`, gives it to handlers.
- **The checks.** A new `app/services/health.py` checks both dependencies
  at the same time, each bounded by `HEALTH_CHECK_TIMEOUT_SECONDS` (default
  5):
  - OpenSearch is up when the cluster is `yellow` or `green` and the
    embedding model is `DEPLOYED`.
  - Ollama is up when `/api/tags` answers and lists `SUMMARY_MODEL`, as in
    startup step 7.
  - Anything else is down: an error, a timeout, another status or state.
    Each down dependency is logged at `WARNING` with the reason; the body
    never shows it.
- **The route.** `app/api/routes/health.py`, tagged `operations`, added to
  the app itself, so it needs no key. All up gives `200` `{"status": "up",
  "dependencies": {...}}`; any down gives a `503` problem+json body from
  `problem_response` with the same `dependencies` member.
- **OpenAPI.** `document_problems` moves every error response documented
  as `application/json` to `application/problem+json`, so the `503`'s
  `HealthProblem` schema shows the right media type. Step 3's error
  responses get the same treatment.
- **Request log.** A `200` from `/health` writes its `Request handled` line
  at `DEBUG`, so the compose health check doesn't add a line to `make logs`
  every few seconds. Any other status from `/health` stays at `INFO`.
- **Compose.** The `api` service gets a health check: a short Python call
  to `/health`, since the image has no curl. Its `start_period` covers a
  first start. `make up`'s existing `--wait` then waits for the api.
- **Docs.** The README gets a "Health" section, and its first-start warning
  is rewritten. Design 1.2, 5.1, 6.1, 6.5, 6.6, 8.3 and 8.7 match.

Under CLAUDE.md rule 3, as amended for `/orchestrate`:

- **Phase 1 is tested first.** The agent writes the failing unit,
  component and integration tests, runs them through `make` and keeps the
  output. No file under `app/` changes before that run. The agent also
  runs Phase 3's "before" commands in this phase.
- **Phase 2** is the code, `.env.example` and the documentation, worked on
  until `make check` and `make test-integration` pass.
- **Phase 3 is checked by commands.** The compose health check, `make up`
  waiting for it, and `/health` against a stopped or hung Ollama can't be
  shown by the test suites. They are checked by commands on the dev stack,
  before and after the change.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-07-0030-health-endpoint-and-api-health-check.md`.

## Current State Analysis

- **`app/main.py`** (0015-0029): the lifespan opens `AsyncOpenSearch` and
  `httpx.AsyncClient` with `async with`, runs `run_startup_check(
  StartupContext(settings, opensearch, ollama), steps)` and yields nothing.
  The context is dropped, so no handler can reach the clients (0015 review,
  finding 22). `create_app` stores `app.state.settings` and includes one
  business router carrying `require_api_key`; routes on the app itself are
  open (design 8.4).
- **`app/bootstrap/checks.py`**: `StartupContext` is a dataclass with
  `settings`, `opensearch`, `ollama: httpx.AsyncClient | None = None` and
  `embedding_model_id: str | None = None`; `ensure_embedding_model` sets the
  ID. `READY_STATUSES` is `{"yellow", "green"}`. `NotReady` is the "not
  yet" exception of the polling helper. The optional fields stay as they
  are (the step 3 tidy ticket owns the context's shape).
- **`app/bootstrap/ollama.py`**: `TAGS_PATH`, `listed_names(tags)` and
  `is_listed(model, names)` (a name without a tag matches `:latest`).
- **`app/api/errors.py`** (0028): `problem_response(status, detail,
  headers=None, **extensions)` builds every problem body.
  `document_problems` adds `Problem` and `ValidationProblem` to the schema
  components and documents `400`, `401`, `415` and `422`.
- **`app/api/dependencies.py`** (0029): `get_settings(request)` reads
  `request.app.state.settings`.
- **`app/api/middleware.py`** (0027): one `Request handled` line per
  request at `INFO`, with `method`, `path`, `status` and `duration_ms`.
- **`app/config.py`**: `Timeout` (positive, finite float) is used by the
  three existing timeouts. There is no `health_check_timeout_seconds`.
  Design 6.7 already lists `HEALTH_CHECK_TIMEOUT_SECONDS` (default `5`).
- **`docker-compose.yml`**: `opensearch` and `ollama` have health checks;
  `api` has none, so `--wait` treats it as ready once it runs. The runtime
  image (`python:3.12-slim`) has no curl.
- **`Makefile`**: `up` runs `docker compose up -d --wait --force-recreate
  api`, then `docker compose up -d --wait`. Both waits will cover the api
  once it has a health check, so the recipe doesn't change, only its help
  line.
- **Tests**:
  - `tests/unit/conftest.py` holds `fake_cluster`, which builds a real
    `AsyncOpenSearch` with its calls replaced by `tests/unit/fakes.py`'s
    `FakeCluster`. That fake already scripts `cluster.health` replies
    (statuses, exceptions, `HANG`), holds `DEPLOYED_MODEL_ID` as
    `DEPLOYED`, and fails any method listed in `errors`. Component tests
    can't see the fixture.
  - `tests/component/conftest.py`: `app` is `create_app(settings)`;
    `client` uses `httpx.ASGITransport`, which doesn't run the lifespan.
  - `tests/component/test_app.py::test_the_app_has_no_business_routes_yet`
    asserts `paths == {}`, which `/health` changes.
  - `tests/integration/test_startup_check.py` enters
    `app.router.lifespan_context(app)` itself.
- **Docs**: design 5.1 gives the bodies and the timeout; 8.3 says the api's
  check is "a tiny Python check"; 8.4 says `/health` is open and shows only
  up/down. The README's "Authentication" says "neither will `/health`", and
  "Startup check" ends with the warning that `make up` returns before the
  check finishes.

### Key Discoveries

Probed on 2026-12-08 in the `tools` container (FastAPI 0.165, Docker
28.3.2, Compose 2.38.2) with a script mounted from the session scratchpad
(`s30/`). Nothing in the repo was changed.

- **Lifespan state doesn't reach requests in the test harness.** A lifespan
  that yields `{"thing": 1}`, entered with `app.router.lifespan_context(app)`
  and called through `httpx.ASGITransport`, gives handlers an empty
  `request.state`. Starlette copies the yielded dict into
  `scope["state"]` only when the server runs the lifespan protocol. So the
  context goes on `app.state`, as the ticket says, and not in the yielded
  state that the 0015 review (finding 22) preferred. The integration test
  then works as the ticket's technical note describes, and `get_startup`
  matches `get_settings`.
- **FastAPI documents an extra response under `application/json`.**
  `responses={503: {"model": HealthProblem, "description": ...}}` adds
  `HealthProblem` (and the `Dependencies` model it uses) to
  `components.schemas` and documents the `503` as `application/json`. So
  `document_problems` moves it to `application/problem+json`.
- **`problem_response(503, ..., dependencies={...})` already gives the
  body** `{"type": "about:blank", "title": "Service Unavailable", "status":
  503, "detail": ..., "dependencies": {...}}` with
  `application/problem+json`, so `errors.py` needs no new helper.
- **A route on an `APIRouter(tags=["operations"])` added with
  `app.include_router`** is tagged `operations` and has no `security`.

## Desired End State

- **`app/config.py`**: `health_check_timeout_seconds: Timeout = 5`.
- **`app/main.py`**: the lifespan stores the context as
  `app.state.startup` once the check passes; `create_app` includes the
  health router on the app.
- **`app/api/dependencies.py`**: `get_startup(request) -> StartupContext`.
- **`app/services/health.py`** (new): the two checks and
  `check_dependencies(context)`.
- **`app/api/routes/health.py`** (new): the `Health`, `Dependencies` and
  `HealthProblem` models and `GET /health`.
- **`app/api/errors.py`**: `document_problems` moves error responses from
  `application/json` to `application/problem+json`.
- **`app/api/middleware.py`**: a `200` from `/health` is logged at `DEBUG`.
- **`docker-compose.yml`**: the `api` health check.
- **`Makefile`**: the `up` help line says it waits for the api.
- **`.env.example`**: `HEALTH_CHECK_TIMEOUT_SECONDS=5`.
- **Tests** cover every acceptance criterion, including the integration
  test against `nevis-test`.
- **Docs**: the README and design match the code.
- **Checks pass:** `make check` (coverage at least 90%; 100% today) and
  `make test-integration`. Phase 3's commands give the results stated.

## What We're NOT Doing

- **No request-time retry or timeout policy for opensearch-py.** Its
  defaults still apply; `asyncio.timeout` bounds each health check from
  outside. The policy for repositories is step 3's (0015 review, findings
  10 and 13).
- **No change to `StartupContext`'s optional fields.** The health checks
  read a missing client or model ID as down. Reshaping the context belongs
  to step 3's tidy ticket.
- **No readiness/liveness split, no `/metrics`** (design 8.3, future
  work).
- **No versions, hosts or error text in the body** (design 8.4). The reason
  for a down dependency goes to the log only.
- **No `api` service in the `nevis-test` project** (epic, out of scope).
  The integration test runs the app in process.
- **No fix for the window after an OpenSearch restart** in which the model
  reads `DEPLOYED` before ML Commons redeploys it (design 8.7). `/health`
  can report up then; it is recorded as a known limitation.
- **No change to `make up`'s recipe.** Its `--wait` already waits for every
  service with a health check.
- **No caching of health results.** Each call checks both dependencies.
- **No fix for the WSL idle shutdown** that stops the dev stack. It is a
  host setting (run log, 0026).

## Implementation Approach

`app/config.py`, after `embedding_model_deploy_timeout_seconds` (the order
of design 6.7):

```python
    health_check_timeout_seconds: Timeout = 5
```

`app/main.py`:

```python
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with (
            AsyncOpenSearch(hosts=[settings.opensearch_url]) as opensearch,
            httpx.AsyncClient(base_url=settings.ollama_url) as ollama,
        ):
            context = StartupContext(settings, opensearch, ollama)
            await run_startup_check(context, steps)
            app.state.startup = context
            yield

    app = Api(lifespan=lifespan, exception_handlers=ERROR_HANDLERS)
    app.state.settings = settings
    app.include_router(health.router)
    ...
```

`app/api/dependencies.py`:

```python
def get_startup(request: Request) -> StartupContext:
    context: StartupContext = request.app.state.startup
    return context
```

`app/services/health.py` (new):

```python
DependencyStatus = Literal["up", "down"]
logger = logging.getLogger(__name__)


async def check_opensearch(context: StartupContext) -> None:
    if context.embedding_model_id is None:
        raise NotReady("no embedding model ID")
    status = (await context.opensearch.cluster.health())["status"]
    if status not in READY_STATUSES:
        raise NotReady(f"cluster status {status}")
    model = await context.opensearch.plugins.ml.get_model(model_id=context.embedding_model_id)
    if model.get("model_state") != "DEPLOYED":
        raise NotReady(f"embedding model {model.get('model_state')}")


async def check_ollama(context: StartupContext) -> None:
    if context.ollama is None:
        raise NotReady("no Ollama client")
    response = await context.ollama.get(TAGS_PATH)
    response.raise_for_status()
    if not is_listed(context.settings.summary_model, listed_names(response.json())):
        raise NotReady(f"summary model {context.settings.summary_model} not listed")


CHECKS = {"opensearch": check_opensearch, "ollama": check_ollama}


async def dependency_status(name: str, check: Check, context: StartupContext) -> DependencyStatus:
    timeout = context.settings.health_check_timeout_seconds
    try:
        async with asyncio.timeout(timeout):
            await check(context)
        return "up"
    except TimeoutError:
        reason = f"no answer within {timeout} s"
    except Exception as error:
        reason = f"{type(error).__name__}: {error}"
    logger.warning("Dependency down", extra={"dependency": name, "reason": reason})
    return "down"


async def check_dependencies(context: StartupContext) -> dict[str, DependencyStatus]:
    statuses = await asyncio.gather(
        *(dependency_status(name, check, context) for name, check in CHECKS.items())
    )
    return dict(zip(CHECKS, statuses, strict=True))
```

`app/api/routes/health.py` (new):

```python
class Dependencies(BaseModel):
    opensearch: DependencyStatus
    ollama: DependencyStatus


class Health(BaseModel):
    status: Literal["up"]
    dependencies: Dependencies


class HealthProblem(Problem):
    dependencies: Dependencies


router = APIRouter(tags=["operations"])


@router.get(
    "/health",
    response_model=Health,
    responses={503: {"model": HealthProblem, "description": "A dependency is down"}},
)
async def health(context: Annotated[StartupContext, Depends(get_startup)]) -> Response | Health:
    dependencies = await check_dependencies(context)
    if all(status == "up" for status in dependencies.values()):
        return Health(status="up", dependencies=Dependencies.model_validate(dependencies))
    return problem_response(503, "A dependency is down", dependencies=dependencies)
```

`app/api/errors.py`, in `document_problems`'s loop over operations:

```python
            for code, response in responses.items():
                content = response.get("content", {})
                if code.isdigit() and int(code) >= 400 and "application/json" in content:
                    content[PROBLEM_JSON] = content.pop("application/json")
```

`app/api/middleware.py`:

```python
QUIET_PATHS = frozenset({"/health"})
...
        finally:
            quiet = scope["path"] in QUIET_PATHS and status == 200
            logger.log(logging.DEBUG if quiet else logging.INFO, "Request handled", extra={...})
```

`docker-compose.yml`, under `api`:

```yaml
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"]
      interval: 5s
      timeout: 30s
      retries: 3
      start_period: 20m
```

Routine decisions in these sketches:

- **`app.state.startup`, set after the check passes.** The ticket says "on
  the app"; the probe shows yielded lifespan state doesn't reach requests
  in the in-process harness the ticket's integration test uses; and it
  matches `get_settings`. Setting it only after a passing check means no
  handler can see a half-built context. Nothing is removed on shutdown: the
  server stops serving before the lifespan exits.
- **The checks live in `app/services/health.py`,** not in the route,
  because design 6.2 keeps OpenSearch and Ollama calls out of routes. There
  are no repositories yet, so the service calls the clients directly.
  Design 6.1 gains the file.
- **The models live in the route module.** `Health`, `Dependencies` and
  `HealthProblem` are only used there, and `app/schemas/` is for step 3's
  business models (design 5.2). `HealthProblem` extends 0028's `Problem`.
- **Both checks run at the same time** (`asyncio.gather`), so a hung
  dependency costs one timeout, not two, and `/health` answers within about
  `HEALTH_CHECK_TIMEOUT_SECONDS`.
- **OpenSearch's two calls share one timeout.** "Each check" in the ticket
  is per dependency.
- **Any exception reads as down.** A health check reports state, so every
  failure, including an unexpected response shape, is down rather than a
  `500`. `CancelledError` is a `BaseException` and still propagates.
- **The startup step's helpers are reused,** not its error handling:
  `READY_STATUSES`, `NotReady`, `TAGS_PATH`, `listed_names` and
  `is_listed`. `ollama_models` raises `StartupCheckError` with startup
  wording, so the health check calls `/api/tags` itself.
- **A down dependency is logged at `WARNING`**, event `Dependency down`,
  with `dependency` and `reason` as context fields (ADR-0008: errors are
  logged with context). The reason can name a host; that is fine in the
  log, never in the body.
- **The `503` detail is `A dependency is down`,** whichever is down; the
  `dependencies` member says which.
- **A `200` from `/health` logs its request line at `DEBUG`,** not
  dropped and not at `INFO`. The compose check calls `/health` every 5 s,
  about 17,000 lines a day at `INFO`. At `DEBUG` the line still exists
  for anyone who turns it on, and a `503`, or any other status, stays at
  `INFO` next to the `Dependency down` warning. Alternatives were to keep
  every line at `INFO` (the flood the 0027 note warns about) or to skip the
  line entirely (losing it even at `DEBUG`).
- **Error responses documented as `application/json` move to
  `application/problem+json`** in `document_problems`, for every status
  `400` or above. Every error body is problem+json (design 5.4), so the
  rule holds for step 3's `404`, `409` and `502`-`504` too.
- **The compose check:**
  - Python's `urllib.request.urlopen` raises on a `503` or a refused
    connection, so the command exits non-zero. It runs with the image's
    `python`, so nothing is installed.
  - `interval: 5s`: `make up` returns within about 5 s of the startup
    check passing, without `start_interval`, which needs Docker Engine 25.
  - `timeout: 30s`: well above the 5 s health timeout, so a slow but
    answering `/health` isn't cut off. The README says to keep
    `HEALTH_CHECK_TIMEOUT_SECONDS` under 30.
  - `retries: 3`: the api reads unhealthy after about 15 s of failures.
  - `start_period: 20m`: failures don't count while the startup check
    runs. A first start took about 3 minutes here (embedding model deploy,
    then the 986 MB summary model download, which is bounded by
    `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`, 15 minutes). The api is marked
    healthy at the first passing check, so a long `start_period` doesn't
    slow a normal start. A failed startup check stops the process, and
    `--wait` reports that at once.

The sketches fix the behaviour. Names, wording and code may change if the
tests stay as planned.

## Phase 1: Failing tests (test first)

### Overview

Write the tests below. Then run them through `make` and keep the output,
before any change under `app/` (`git status --porcelain app/` empty). Also
run Phase 3's "before" commands.

### Changes Required

#### 1. Shared fixture: `tests/conftest.py`, `tests/unit/conftest.py`

- `fake_cluster` moves, unchanged, from `tests/unit/conftest.py` to
  `tests/conftest.py`, so component tests can use it. `tests/unit/conftest.py`
  is deleted if nothing is left in it. Every existing unit test still
  passes.

#### 2. Unit tests: `tests/unit/test_config.py`

- `DEFAULTS` gains `"health_check_timeout_seconds": 5`, after
  `embedding_model_deploy_timeout_seconds`.
- `test_rejects_a_timeout_that_is_not_positive_and_finite` gains
  `HEALTH_CHECK_TIMEOUT_SECONDS`.
- `test_values_come_from_the_environment` gains
  `HEALTH_CHECK_TIMEOUT_SECONDS=0.5` read as `0.5`.
- `test_env_example_lists_every_setting_with_its_default` is unchanged; it
  fails until `.env.example` lists the variable.

#### 3. Unit tests: `tests/unit/test_main.py`

- `test_lifespan_keeps_the_startup_context_on_the_app`: during
  `lifespan_context`, `app.state.startup` is the context the recorder step
  saw (`is`), with its settings, both clients, and the model ID a step
  set.
- `test_a_failed_check_keeps_no_startup_context`: with a failing step,
  `app.state` has no `startup` after the `StartupCheckError`.
- The existing closing tests stay as they are: they check the clients
  close on shutdown and on a failed check (ticket requirement).

#### 4. Unit tests: `tests/unit/test_health.py` (new)

A `context` fixture builds `StartupContext(settings, cluster.client,
ollama, embedding_model_id=DEPLOYED_MODEL_ID)` from `fake_cluster("green")`
and an `httpx.AsyncClient` on an `httpx.MockTransport` whose async handler
answers `/api/tags` with the summary model, unless the test changes it.
`settings` has `HEALTH_CHECK_TIMEOUT_SECONDS=0.2`.

- `test_both_up`: `check_dependencies` gives `{"opensearch": "up",
  "ollama": "up"}`, and nothing is logged at `WARNING`.
- `test_yellow_is_up`: cluster `yellow` gives OpenSearch up.
- `test_opensearch_is_down_when`, parametrised: cluster `red`; `cluster.health`
  raising `ConnectionError`; `cluster.health` raising `TransportError(500,
  ...)`; the model `DEPLOYING`, `UNDEPLOYED` or `DEPLOY_FAILED`;
  `get_model` raising `NotFoundError`; no embedding model ID. Each gives
  OpenSearch down and Ollama up.
- `test_ollama_is_down_when`, parametrised: `/api/tags` answering `500`;
  the summary model not listed; `httpx.ConnectError`; a body that isn't
  JSON; no Ollama client. Each gives Ollama down and OpenSearch up.
- `test_an_untagged_summary_model_matches_latest`: `SUMMARY_MODEL=qwen2.5`
  with `qwen2.5:latest` listed gives Ollama up (reuses `is_listed`).
- `test_a_hung_dependency_is_down_within_the_timeout`, parametrised over a
  hanging `cluster.health` (`HANG`), a hanging `get_model`, and a handler
  that waits forever: the hung one is down, the other up, and the call
  takes less than 1 s.
- `test_both_hung_take_one_timeout`: with `HEALTH_CHECK_TIMEOUT_SECONDS=0.5`
  and both hanging, both are down and the call takes less than 0.9 s,
  which shows the checks run at the same time.
- `test_a_down_dependency_is_logged_with_its_reason`: with the cluster
  `red`, one `WARNING` record from `app.services.health`, event
  `Dependency down`, `dependency` `opensearch` and `reason` containing
  `red`. A timeout's reason says `no answer within 0.2 s`.

#### 5. Unit tests: `tests/unit/test_errors.py`

- `test_error_responses_documented_as_json_become_problem_json`:
  `document_problems` on a schema whose operation has a `503` and a `404`
  under `application/json` moves both to `application/problem+json` with
  the same schema, and leaves a `200` under `application/json`.

#### 6. Unit tests: `tests/unit/test_middleware.py`

`http_scope` takes the path. With `caplog` at `DEBUG`:

- `test_a_successful_health_check_is_logged_at_debug`: `/health` answered
  `200` gives one `Request handled` record at `DEBUG`.
- `test_other_requests_are_logged_at_info`, parametrised over `/health`
  answered `503` and `/x` answered `200`: the record is at `INFO`.

#### 7. Component tests: `tests/component/test_health.py` (new)

The module overrides `settings` (`HEALTH_CHECK_TIMEOUT_SECONDS=0.2`) and
`app`: `create_app(settings)`, then `app.state.startup` set to a context
built as in the unit tests. A `deps` fixture lets each test put OpenSearch
or Ollama down: OpenSearch with the cluster `red`, Ollama with `/api/tags`
answering `500`. Tests:

- `test_health_reports_each_combination` (AC1), parametrised over the four
  combinations of up and down:
  - both up: `200`, `application/json`, body `{"status": "up",
    "dependencies": {"opensearch": "up", "ollama": "up"}}`
  - otherwise: `503`, `application/problem+json`, body `{"type":
    "about:blank", "title": "Service Unavailable", "status": 503, "detail":
    "A dependency is down", "dependencies": {...}}` with the right values
  - each response has `X-Request-ID`
- `test_a_hung_dependency_reads_as_down_within_the_timeout` (AC2),
  parametrised over OpenSearch and Ollama hanging: `503` with that one
  down, in less than 1 s.
- `test_health_needs_no_key`: no `X-API-Key`, `200`; a wrong key, `200`.
- `test_the_body_names_no_host_version_or_error`: with OpenSearch raising
  an OpenSearch `ConnectionError` whose text names `opensearch.invalid`,
  the `503` text contains neither `opensearch.invalid` nor
  `ConnectionError`.
- `test_health_is_documented_in_openapi`: `/health` `get` has `tags:
  ["operations"]`, no `security`, a `200` referring to `Health` under
  `application/json`, and a `503` referring to `HealthProblem` under
  `application/problem+json` only; `HealthProblem` has a required
  `dependencies`.
- `test_only_a_failing_health_check_is_logged_at_info`, with the `logs`
  fixture (`INFO`): a `200` writes no `Request handled` line; a `503`
  writes one with `path` `/health` and `status` `503`, and a `Dependency
  down` warning with the same `request_id`.

#### 8. Component test: `tests/component/test_app.py`

- `test_the_app_has_no_business_routes_yet` becomes
  `test_the_app_has_only_the_health_route`: `paths` has exactly
  `/health`, and there is no `securitySchemes`.

#### 9. Integration test: `tests/integration/test_health.py` (new)

- `test_health_reports_both_up_after_the_startup_check` (AC3):
  `create_app(Settings())`, then inside `app.router.lifespan_context(app)`
  (`ASGITransport` doesn't run the lifespan, ticket technical note) an
  `httpx.AsyncClient` over `ASGITransport` gets `/health`: `200` and
  `{"status": "up", "dependencies": {"opensearch": "up", "ollama": "up"}}`.

### Success Criteria

#### Automated Verification

- [x] `make lint` passes on the new tests, apart from ruff's `I001` on the
      imports of the missing `app.services.health` and
      `app.api.routes.health` (as in 0020 and 0025-0029).
- [x] `make typecheck` fails only on the missing modules, `get_startup` and
      `Settings.health_check_timeout_seconds`.
- [x] `make test-unit` stops at collection on `tests/unit/test_health.py`,
      exit 2.
- [x] With `--continue-on-collection-errors` (`make test-unit
      TOOLS='docker compose run --rm -e
      PYTEST_ADDOPTS=--continue-on-collection-errors tools'`, as in 0025,
      0028 and 0029): the same collection error; the new and changed tests
      in `test_config.py`, `test_main.py`, `test_errors.py` and
      `test_middleware.py` fail; every other unit test passes, which shows
      the `fake_cluster` move kept them working. (Two guard tests pass on
      red, as they should; see the validation, "Against the plan".)
- [x] `make test-component`, run the same way: `tests/component/test_health.py`
      stops at collection (it imports the route's models) or every test in
      it fails; `test_app.py::test_the_app_has_only_the_health_route`
      fails; every other component test passes.
- [x] `make test-integration`: `test_health.py` fails (`404`); every other
      integration test passes. (Collection errors stop the plain run; the
      recipe was re-run with `--continue-on-collection-errors`; see the
      validation.)

  Any other result is written up in the validation and fixed before
  Phase 2.

---

## Phase 2: Implementation, configuration and documentation

### Overview

Write the code until `make check` passes, add the compose health check and
the settings line, then update the docs.

### Changes Required

#### 1. `app/config.py`

`health_check_timeout_seconds: Timeout = 5`.

#### 2. `app/main.py`

The lifespan stores `app.state.startup` after the check; `create_app`
includes `health.router`.

#### 3. `app/api/dependencies.py`

`get_startup`.

#### 4. `app/services/__init__.py`, `app/services/health.py` (new)

As in Implementation Approach.

#### 5. `app/api/routes/__init__.py`, `app/api/routes/health.py` (new)

As in Implementation Approach.

#### 6. `app/api/errors.py`

`document_problems` moves error responses to problem+json.

#### 7. `app/api/middleware.py`

`QUIET_PATHS` and the `DEBUG` level for a `200` on them.

#### 8. `docker-compose.yml`

The `api` health check, as in Implementation Approach.

#### 9. `Makefile`

The `up` help line: `Create .env if missing, build the api image and start
the stack, waiting until opensearch, ollama and the api are healthy`.

#### 10. `.env.example`

`HEALTH_CHECK_TIMEOUT_SECONDS=5` after
`EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`.

#### 11. `README.md`

- **Developer workflow:** the `make up` row waits until the api is healthy,
  which means its startup check passed.
- **Running the stack:** the `make up` comment says it waits for the api.
- **A new section, "Health",** before "Startup check":
  - `GET /health` needs no key. It checks that OpenSearch is `yellow` or
    `green` with the embedding model `DEPLOYED`, and that Ollama lists
    `SUMMARY_MODEL`, both at once, each within
    `HEALTH_CHECK_TIMEOUT_SECONDS` (default 5; keep it under the compose
    check's 30 s).
  - The two bodies (`200` and `503`), as in design 5.1.
  - The body shows only up or down. The reason for a down dependency is
    logged at `WARNING` as `Dependency down`, with `dependency` and
    `reason`.
  - `make ps` shows the api `healthy`; the compose check calls `/health`
    every 5 s. Those calls log their request line at `DEBUG`, so `make logs`
    shows only failing ones.
  - Known limitation: for a few seconds after OpenSearch restarts,
    `/health` can report up before the model is redeployed.
- **Authentication:** "`/docs`, `/openapi.json` and `/health` don't".
- **Errors:** a row: a dependency is down (`/health`) → `503` with
  `dependencies`.
- **Startup check:** the closing paragraph: `make up` returns once the api
  is healthy, after the startup check; on a first start that includes the
  embedding model's deploy and the summary model's download, a few
  minutes. If `make up` is interrupted during a first start, the api keeps
  starting: wait for `make ps` to show it healthy, or for `Startup check
  passed` in `make logs`, before running `make up` again, since a restart
  while the embedding model is registering can register it twice.

#### 12. `meta/research/2026-12-01-search-api-architecture.md`

- **1.2, "Interrupted first start":** the likely trigger is `make up`
  interrupted and run again during the first start (it now waits for the
  api).
- **5.1, `/health`:** the checks run at the same time; any failure,
  timeout or other state reads as down; the `503` detail is `A dependency
  is down`; OpenAPI documents the `503` as `HealthProblem` under
  problem+json.
- **5.4:** `document_problems` documents every error response as
  problem+json.
- **6.1:** `routes/health.py` exists; `services/health.py` (the dependency
  checks) added; `dependencies.py` lists the startup context; `main.py`'s
  lifespan keeps the context on the app.
- **6.2:** the lifespan stores the context as `app.state.startup` for
  request handlers (`get_startup`).
- **6.5, request log line:** a `200` from `/health` is logged at `DEBUG`;
  every other request at `INFO`.
- **6.6:** the `make up` row waits until opensearch, ollama and the api are
  healthy.
- **8.3:** the api's check: `urllib.request.urlopen` on `/health`, every
  5 s, timeout 30 s, 3 retries, `start_period` 20 minutes, and why.
- **8.7:** the restart bullet adds that `/health` can report up in that
  window; the double-register bullet says "`make up` interrupted and run
  again".

### Success Criteria

#### Automated Verification

- [x] `make check` passes: lint, typecheck, unit and component tests, and
      coverage at least 90% (expected 100%). (AC5)
- [x] `make test-integration` passes, `test_health.py` included. (AC3, AC5)

---

## Phase 3: Command checks (the compose health check on the dev stack)

### Overview

Each block is one WSL script, run with `MSYS_NO_PATHCONV=1 wsl -d Ubuntu
-- bash <script>` from `/mnt/f/Nevis - Backend Home Assignment`, with
`pipefail`. The scripts live in the session scratchpad. `wait_api` is the
0025 helper (0025 plan, Phase 3). The WSL VM stops after about 60 s idle,
so each block starts with `make up`. No command reads or prints `.env`; the
user's `.env` has no `HEALTH_CHECK_TIMEOUT_SECONDS`, so the default `5`
applies.

Each is run **before** (in Phase 1, with no change under `app/`, the
`Makefile` or the compose files) and **after** (Phase 2 done).

### Commands

1. **The compose file.** `docker compose config api | grep -A6
   healthcheck`: before, nothing (exit 1); after, the test, `interval: 5s`,
   `timeout: 30s`, `retries: 3`, `start_period: 20m0s`.
2. **`make up` waits for the api.** `make up`, then at once `docker compose
   logs --no-log-prefix api | grep -c 'Startup check passed'` and `make
   ps`:
   - Before: the count may be `0` (`make up` returned while the check
     ran), and `make ps` shows the api `Up` with no health status.
   - After: the count is `1`, and `make ps` shows the api `(healthy)`.
     (AC4)
3. **`/health` on the running stack.** `curl -s -w '\n%{http_code}\n'
   http://127.0.0.1:8000/health`, no key: before, `404` problem+json;
   after, `200` and `{"status":"up","dependencies":{"opensearch":"up",
   "ollama":"up"}}`. (Epic AC)
4. **Ollama stopped.** `docker compose stop ollama`; the same `curl`;
   `docker compose start ollama`; then the `curl` repeated every 2 s, up to
   60 s, until it gives `200`.
   - Before: `404` throughout.
   - After: `503`, `application/problem+json`, `dependencies`
     `{"opensearch": "up", "ollama": "down"}`; then `200` after the start.
     (AC4, epic AC)
5. **Ollama hung.** `docker compose pause ollama`; `curl -s -o /dev/null
   -w '%{http_code} %{time_total}\n'`; `docker compose unpause ollama`; the
   `curl` again.
   - Before: `404`.
   - After: `503` in about 5 s (between 4.5 and 8), then `200`. (AC2 on
     the real stack)
6. **The request log.** After commands 3-5: `docker inspect -f '{{len
   .State.Health.Log}}' $(docker compose ps -q api)` (the health checks
   that ran) and, from `docker compose logs --no-log-prefix api`, the
   `Request handled` lines with `"path": "/health"` and their statuses,
   and the count of `Dependency down` lines naming `ollama`.
   - Before: the inspect fails (no health check), and each curl has one
     `404` line.
   - After: several health checks ran, no `Request handled` line for
     `/health` has status `200`, each `503` from commands 4 and 5 has one,
     and `Dependency down` lines name `ollama`.
7. **`make help`** shows the new `up` line after the change.

### Success Criteria

#### Automated Verification

- [x] Each command above is recorded, before and after, with its output and
      `(exit N)`, in
      `meta/validations/2026-12-07-0030-health-endpoint-and-api-health-check.md`,
      and gives the results stated. Any deviation is written up there and
      pointed to from this box. Deviations, in the validation's Phase 3:
      command 1 was narrowed to the `api` block (`config api` prints its
      dependencies too) and given `-A10`; the first after run caught
      OpenSearch's redeploy window (design 8.7) right after the WSL VM's
      idle restart, so command 3 gave `503` with the model `DEPLOYING`, and
      the run was repeated on the warm stack with the planned results.
- [x] After command 5, Ollama is unpaused and the api is healthy again
      (`make ps`). Ollama's own health check read `unhealthy` for a short
      time after the unpause, before and after this change, and recovered
      by itself; see the validation, "Ollama's own health check".

#### Manual Verification

- None: every check is a recorded command.

---

## Testing Strategy

### Unit Tests

- `Settings`: the new timeout's default, environment value and rejection
  of zero, negative, infinite and NaN; `.env.example` lists it.
- The lifespan keeps the context only after a passing check; clients still
  close.
- Each check: every up and down case, a missing client or model ID, a
  hang, both hanging at once, and the warning with its reason.
- `document_problems` moves JSON error responses to problem+json.
- The middleware's level for `/health`.

### Component Tests

- The four up/down combinations, with status, media type, body and
  `X-Request-ID`.
- A hung dependency is down within the timeout.
- No key needed; no host, version or error text in the body.
- OpenAPI: tag, no security, `Health` and `HealthProblem`.
- The request line at `INFO` only for a failing check.

### Integration Tests

- The in-process app reports both up after its own startup check against
  `nevis-test`.

### Acceptance criteria → tests

| Acceptance criterion | Tests and checks |
|---|---|
| AC1: each combination of up and down gives the body and status (component) | `test_health.py` (component) `::test_health_reports_each_combination`; `test_health.py` (unit) `::test_opensearch_is_down_when`, `::test_ollama_is_down_when` |
| AC2: a hung dependency reads as down within the timeout (component) | `test_health.py` (component) `::test_a_hung_dependency_reads_as_down_within_the_timeout`; unit `::test_a_hung_dependency_is_down_within_the_timeout`, `::test_both_hung_take_one_timeout`; Phase 3 command 5 |
| AC3: against `nevis-test`, an in-process app reports both up (integration) | `tests/integration/test_health.py::test_health_reports_both_up_after_the_startup_check` |
| AC4: `make ps` shows the api healthy; Ollama stopped → `503` with `ollama` down; started → `200` | Phase 3 commands 2 and 4 |
| AC5: `make check` and `make test-integration` pass | Phase 2 success criteria |
| Requirement: the lifespan keeps the context and still closes the clients | `test_main.py::test_lifespan_keeps_the_startup_context_on_the_app`, `::test_a_failed_check_keeps_no_startup_context`, the existing closing tests |
| Requirement: tagged `operations`, no key | component `::test_health_is_documented_in_openapi`, `::test_health_needs_no_key`; `test_app.py::test_the_app_has_only_the_health_route` |
| Requirement: `HEALTH_CHECK_TIMEOUT_SECONDS` in settings, `.env.example` and the README | `test_config.py`; README "Health" |
| Requirement: compose health check, `make up` waits | Phase 3 commands 1, 2 and 6 |
| Decision: health-check request lines at `DEBUG` | `test_middleware.py`; component `::test_only_a_failing_health_check_is_logged_at_info`; Phase 3 command 6 |
| Tests written first | Phase 1 red runs in the validation file |

## Performance Considerations

- Each `/health` call makes two OpenSearch requests and one Ollama request,
  at the same time, every 5 s from the compose check: negligible.
- `/health` answers within about `HEALTH_CHECK_TIMEOUT_SECONDS` even when a
  dependency hangs.

## Migration Notes

- `HEALTH_CHECK_TIMEOUT_SECONDS` is optional; an existing `.env` gets the
  default.
- `make up` now returns only once the api is healthy, which on a first
  start takes a few minutes, and fails if the api's startup check fails.
- Rollback: revert the commit. There is no state.

## References

- Ticket: `meta/tickets/0030-health-endpoint-and-api-health-check.md`
- Epic: `meta/tickets/0024-step-2-api-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 1.3,
  5.1, 5.4, 6.1, 6.2, 6.5, 6.6, 6.7, 8.3, 8.4, 8.7)
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`,
  `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`
- Earlier tickets: `meta/prs/0027-request-ids-and-the-request-log-line.md`
  (the request line), `meta/prs/0028-problem-details-errors.md`
  (`problem_response`, `document_problems`),
  `meta/prs/0029-api-key-authentication.md` (`BUSINESS_ROUTERS`, open
  routes on the app), `meta/reviews/prs/0015-opensearch-connection-and-startup-check-hook-review-1.md`
  (findings 10, 13 and 22), `meta/plans/2026-12-07-0029-api-key-authentication.md`
  (red-run commands), `meta/plans/2026-12-07-0025-json-logging.md` (Phase 3
  helpers), `meta/notes/unattended-run-log.md`
- Code: `app/main.py`, `app/bootstrap/checks.py` (`StartupContext`,
  `READY_STATUSES`, `NotReady`), `app/bootstrap/ollama.py`,
  `app/api/errors.py`, `app/api/dependencies.py`, `app/api/middleware.py`,
  `app/config.py`, `docker-compose.yml`, `Makefile`, `tests/unit/fakes.py`,
  `tests/unit/conftest.py`, `tests/component/conftest.py`,
  `tests/integration/test_startup_check.py`
