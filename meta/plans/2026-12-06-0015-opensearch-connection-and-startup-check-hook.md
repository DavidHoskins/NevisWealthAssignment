---
date: "2026-12-06T22:00:00+00:00"
type: plan
skill: create-plan
ticket: "0015"
status: complete
---

# 0015: OpenSearch Connection and Startup Check Hook Implementation Plan

## Overview

Add `app/bootstrap/checks.py`: the startup check as an ordered tuple of
async steps, and its first step, which waits for OpenSearch to report
`yellow` or `green` with bounded, logged backoff. `create_app()` gets a
lifespan hook that creates `AsyncOpenSearch` from `OPENSEARCH_URL`, runs the
steps, and closes the client on shutdown. A failed check stops startup, so
uvicorn exits non-zero. `app/asgi.py` sets up standard `logging` at `INFO` so
the check's lines reach `make logs`. The URL validator is tightened, as left
open by 0014's review.

Under CLAUDE.md rule 3 (as amended for `/orchestrate`):

- **Phase 1 is tested first:** the agent writes the failing unit and
  integration tests and runs them through `make` before any production code,
  keeping the output. It also runs Phase 3's "before" commands.
- **Phase 2** is the code, until `make check` and `make test-integration`
  pass.
- **Phase 3 is checked by commands:** `make up` logs that the check passed,
  and an unreachable `OPENSEARCH_URL` stops the api container. Each is run
  before and after.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md`.

## Current State Analysis

- `app/main.py`: `create_app(settings)` returns `FastAPI()` with
  `app.state.settings = settings`. There's no lifespan.
- `app/asgi.py`: `app = create_app(Settings())`. Nothing configures
  `logging`.
- `app/config.py`: `opensearch_url: HttpUrlText = "http://opensearch:9200"`
  and `opensearch_startup_timeout_seconds: Timeout = 120` (positive and
  finite). `_require_http_url` checks the scheme and host only.
- `pyproject.toml`: `opensearch-py[async]~=3.2.0` is already a runtime
  dependency, so the lock doesn't change. `pytest-asyncio` runs with
  `asyncio_mode = "auto"`, and `filterwarnings = ["error"]`, so an unclosed
  aiohttp session would fail a test.
- `tests/conftest.py` has `empty_environment`, `settings` and
  `import_fresh`. `tests/component/conftest.py` serves `create_app(settings)`
  over `httpx.ASGITransport`. `tests/unit/` has no `conftest.py`.
- `tests/integration/test_stack.py` has two sync tests against `nevis-test`.
  `make test-integration` starts `opensearch` and `ollama` in `nevis-test`,
  then runs `pytest -m integration` in `tools`.
- No `app/bootstrap/` yet. Design 6.1 places the steps in
  `app/bootstrap/checks.py`.
- 0013/0016 moved `search.allow_expensive_queries` out of the startup check.
  Neither this ticket nor 1.2's step 1 touches cluster settings.
- Checked in WSL Ubuntu on 2026-12-06: the dev stack is up (`api` running,
  `opensearch` and `ollama` healthy). `.env` exists (1 line), and
  `nevis-test` isn't running. The `api` log ends at `Application startup
  complete` / `Uvicorn running`.

### Key Discoveries:

These were checked in the `tools` container with a scratch script outside
the repo.

- **opensearch-py retries on its own.** `AsyncTransport` defaults to
  `max_retries=3`, retrying on `ConnectionError` and on status 502, 503 and
  504. A fake at the connection layer (`connection_class`) would see 4 calls
  per health attempt, which couples the tests to the client's internals.
  Decided: the unit tests fake the cluster at the client's API.
  `client.cluster.health` and `client.close` are replaced on a real
  `AsyncOpenSearch` (see Phase 1).
- **Exception hierarchy:** `ConnectionError`, `SSLError` and
  `AuthenticationException` are all `TransportError` subclasses.
- **`AsyncOpenSearch` is an async context manager**, and `__aexit__` awaits
  `self.close()`. Building one makes no connection: no aiohttp session until
  the first request. For `http://opensearch.invalid:9200/`,
  `transport.hosts` is `[{'host': 'opensearch.invalid', 'port': 9200}]`. The
  client drops the trailing slash itself.
- **Bad ports raise `ValueError` from `urlsplit(...).port`:** `Port could not
  be cast to integer value as 'abc'` and `Port out of range 0-65535`. Today
  `_require_http_url` never reads `.port`, so `OPENSEARCH_URL=http://opensearch:abc`
  passes validation and would only fail inside the client in the lifespan.
- **uvicorn 0.55's logging config** sets up only the `uvicorn`,
  `uvicorn.error` and `uvicorn.access` loggers, not the root logger. An
  `INFO` line from `app.bootstrap.checks` would reach no handler, and
  Python's last-resort handler prints only `WARNING` and above. So
  `logging.basicConfig(level=logging.INFO)` is needed for the AC's "logs show
  the check passed". `uvicorn` and `uvicorn.access` have
  `propagate: False`, so their lines aren't duplicated.
- **`httpx.ASGITransport` sends no lifespan events** (ticket assumption), so
  the component `client` fixture never runs the check, and component tests
  need no stack. `make check` in Phase 2 confirms this.

### Review findings carried over from 0014

- **Round 1, finding 2 (URL validator edge cases): in scope.** This ticket is
  the first code to use `OPENSEARCH_URL`, and the integration fixture joins
  `f"{opensearch_url}/_cluster/health"`. A bad port would otherwise surface
  as a raw `ValueError` from the client in the lifespan, not as a
  `ValidationError` naming the variable (ADR-0008). Planned in Phase 2,
  item 1: strip whitespace, drop trailing slashes, reject a bad port, a query
  or a fragment. A path is still allowed (a reverse-proxy prefix).
- **Round 1, finding 4 (untyped `app.state`): resolved by the lifespan's
  shape.** The lifespan is defined inside `create_app` and closes over the
  typed `settings`, so this ticket reads nothing from `app.state`.
  `app.state.settings` stays: `tests/unit/test_asgi.py` uses it to show the
  environment reaches the app. A typed accessor such as
  `get_settings(request) -> Settings` comes with the first route dependency
  that needs it.

## Desired End State

```
app/bootstrap/__init__.py       new, empty
app/bootstrap/checks.py         new: StartupContext, Step, StartupCheckError, retry_delays,
                                is_transient, wait_for_cluster_health, STEPS, run_startup_check
app/main.py                     create_app(settings, steps=STEPS) with a lifespan hook
app/asgi.py                     + logging.basicConfig at INFO
app/config.py                   tighter URL validation
tests/unit/conftest.py          new: FakeCluster and the fake_cluster fixture
tests/unit/test_checks.py       new: the step, backoff and runner
tests/unit/test_main.py         + lifespan tests
tests/unit/test_config.py       + URL edge cases
tests/integration/test_startup_check.py  new: the check passes against nevis-test
README.md                       + "Startup check" paragraph
pyproject.toml                  filterwarnings: ignore aiohttp's enable_cleanup_closed DeprecationWarning
```

- Given a healthy cluster, the api's lifespan creates the client, the check
  logs the cluster status and `Startup check passed`, and the api serves.
- Given an unreachable or `red` cluster, each attempt is logged at
  `WARNING` with its number and reason, the delay doubles from 0.5 s up to
  5 s, and after `OPENSEARCH_STARTUP_TIMEOUT_SECONDS` startup fails with a
  `StartupCheckError` naming OpenSearch. uvicorn then exits non-zero.
- The client is closed on shutdown and when the check fails.
- `make check` and `make test-integration` pass.

## What We're NOT Doing

- Steps 2–7 of 1.2: ML Commons settings, the embedding model, pipelines,
  indices and aliases, and Ollama (0016–0020). No `httpx.AsyncClient` for
  Ollama yet (0020).
- No cluster settings. `search.allow_expensive_queries` isn't set by the
  startup check (0013/0016).
- TLS and authentication (deployment, 1.2 row 1, 8.5).
  `OPENSEARCH_USERNAME`/`PASSWORD`/`CA_CERT` aren't added. Connection
  errors (`SSLError` included) and HTTP 5xx are retried until the timeout;
  any other HTTP error (400, 401, 403, 404) stops at once (review round 1).
  The deployment ticket makes TLS failures stop at once.
- No change to opensearch-py's own transport retries (`max_retries=3`). The
  request-time policy belongs with the repositories.
- JSON logging, request IDs and redaction (6.5). Plain `logging` with
  `%`-style arguments. Nothing logged is personal data, and the URL isn't
  logged, since it could carry credentials.
- No `/health` endpoint and no `api` health check in compose (5.1, 8.3). So
  `make up --wait` still returns once `api` is running (ticket technical
  note).
- The client isn't stored on `app.state`. The first repository ticket
  decides how routes get it.
- No change to the `api` service in the test compose project (epic note:
  startup integration tests run in-process from `tools`).

## Implementation Approach

`app/bootstrap/checks.py` defines:

- a `StartupContext` dataclass with what steps share (`settings`,
  `opensearch`)
- `Step = Callable[[StartupContext], Awaitable[None]]`
- `STEPS: tuple[Step, ...] = (wait_for_cluster_health,)`
- `run_startup_check(context, steps)`, which awaits each step in order and
  logs `Startup check passed`

Later tickets append their step functions to `STEPS` in 1.2's order. They
add fields to `StartupContext`: 0020 adds the Ollama client, and 0016 can
record the model ID for 0017. It's a plain mutable dataclass for that
reason.

The health step's whole loop runs inside `asyncio.timeout(...)`, so a
request that hangs is bounded too. Connection errors, HTTP 5xx and a status
other than `yellow`/`green` count as "not ready" (`is_transient`). Any other
HTTP error raises `StartupCheckError` at once, and any other exception
propagates. The delays come from a pure generator, `retry_delays(first, maximum)`, so the backoff is unit-tested
without timing.

`create_app(settings, steps=STEPS)` builds the lifespan as a closure. It
opens `AsyncOpenSearch(hosts=[settings.opensearch_url])` with `async with`,
so `close()` runs on shutdown and on a failed check. The `steps` parameter
is the seam the lifespan tests use. Production always uses the default.

---

## Phase 1: Failing Tests (tested first)

### Overview

Write every test below, run them through `make`, and record the failures
before any production code exists. Run Phase 3's "before" commands as well.

### Changes Required:

#### 1. Fake cluster

**File**: `tests/unit/conftest.py` (new)

`FakeCluster` holds scripted replies for `cluster.health`. Each reply is a
status string, an exception to raise, or `HANG` (await forever). The last
reply repeats. It counts `calls` and records `closed`. The `fake_cluster`
fixture returns a factory: `fake_cluster(*replies) -> FakeCluster`. Each
`FakeCluster` has a `.client`: a real
`AsyncOpenSearch(hosts=["http://opensearch.invalid:9200"])` with
`monkeypatch.setattr(client.cluster, "health", ...)` and
`monkeypatch.setattr(client, "close", ...)`. The step and lifespan stay typed
against `AsyncOpenSearch` with no casts, and no request leaves the process.
Build the client inside the running loop (async fixture or inside the
factory called from an async test).

Sketch:

```python
HANG = object()


class FakeCluster:
    def __init__(self, client: AsyncOpenSearch, replies: Sequence[object]) -> None: ...
    async def health(self, **_: object) -> dict[str, str]: ...
    async def close(self) -> None: ...
```

#### 2. Step, backoff and runner

**File**: `tests/unit/test_checks.py` (new)

Tests use `settings` / `empty_environment`. The timeout is set with
`Settings(opensearch_startup_timeout_seconds=0.2)`, and the module's delay
constants are patched to `0.01` and `0.02` with `monkeypatch.setattr(checks,
...)`, so each test takes well under a second. Logs are read with
`caplog.set_level(logging.INFO, logger="app.bootstrap.checks")`.

- `test_retry_delays_double_up_to_the_maximum`:
  `list(islice(retry_delays(0.5, 5.0), 6)) == [0.5, 1.0, 2.0, 4.0, 5.0, 5.0]`.
- `test_wait_for_cluster_health_passes_at_once_on_a_ready_cluster`,
  parametrized `yellow` / `green`: one call, no `WARNING` records, and an
  `INFO` record naming the status.
- `test_wait_for_cluster_health_retries_until_the_cluster_is_ready`:
  replies `ConnectionError("N/A", "refused", None)`, `"red"`, `"yellow"`.
  Three calls, then two `WARNING` records for attempts 1 and 2 (the first
  names the connection error, the second `red`), then the `INFO` record.
- `test_wait_for_cluster_health_retries_a_server_error_until_the_cluster_is_ready`:
  replies `TransportError(503, ...)`, `"green"`. Two calls, one `WARNING`
  naming 503.
- `test_a_client_error_fails_at_once_without_retrying`, parametrized 400,
  401, 403, 404: raises `StartupCheckError` after one call, with no
  `WARNING`.
- `test_startup_fails_after_logged_retries_when_the_cluster_never_becomes_ready`,
  parametrized `red` / unreachable (`ConnectionError`): raises
  `StartupCheckError` with `OpenSearch` in the message. At least two calls,
  and exactly one `WARNING` record per call.
- `test_a_health_request_that_hangs_is_bounded_by_the_timeout`: reply
  `HANG`. Raises `StartupCheckError` within the timeout plus a margin
  (`time.monotonic()` around the call, under 1 s).
- `test_an_unexpected_error_is_not_retried`: reply `ValueError("boom")`.
  `ValueError` propagates after one call.
- `test_run_startup_check_runs_the_steps_in_order_and_logs_that_it_passed`:
  two recording steps get the same context, in order. Then the
  `Startup check passed` record.
- `test_run_startup_check_stops_at_the_first_failing_step`: the first step
  raises `StartupCheckError` and the second isn't called. No "passed"
  record.
- `test_cluster_health_is_the_first_step`:
  `checks.STEPS[0] is checks.wait_for_cluster_health`.

#### 3. Lifespan

**File**: `tests/unit/test_main.py` (additions)

The lifespan runs with `async with app.router.lifespan_context(app):`.
`main.AsyncOpenSearch` is replaced with
`monkeypatch.setattr(main, "AsyncOpenSearch", factory)`, where `factory`
records its keyword arguments and returns a `FakeCluster`'s client.

- `test_lifespan_runs_the_check_with_a_client_for_the_configured_url`: with
  `steps=(recording_step,)`, the factory gets
  `hosts=[settings.opensearch_url]`. The step's context has `settings` and
  that client.
- `test_lifespan_closes_the_client_on_shutdown`: `closed` is false inside
  the block and true after.
- `test_lifespan_closes_the_client_when_the_check_fails`: a step raises
  `StartupCheckError`. Entering the lifespan raises it, and `closed` is
  true.
- `test_create_app_runs_the_default_steps`: `create_app(settings)` with a
  `green` fake cluster. The lifespan enters and health is called once.

The existing three tests are unchanged.

#### 4. URL edge cases

**File**: `tests/unit/test_config.py` (changes)

- Rename `test_rejects_a_url_that_is_not_http_or_https` to
  `test_rejects_an_invalid_url`. Add the values `http://opensearch:abc`,
  `http://opensearch:99999`, `http://opensearch:9200?pretty` and
  `http://opensearch:9200#top`, still through `assert_rejected` (one error,
  at the variable).
- `test_whitespace_and_trailing_slashes_are_removed_from_a_url`,
  parametrized over both URL variables: `" http://opensearch:9200/ "` loads
  as `"http://opensearch:9200"`.

#### 5. Integration

**File**: `tests/integration/test_startup_check.py` (new)

- `test_startup_check_passes_on_a_healthy_cluster`: `app =
  create_app(Settings())` (the URL comes from `docker-compose.test.yml`).
  Inside `async with app.router.lifespan_context(app):`, `caplog` has the
  `Startup check passed` record from `app.bootstrap.checks`. It runs the
  full `STEPS`, so the steps 0016–0020 add run against `nevis-test` here
  too. It imports nothing from `app.bootstrap`, so before Phase 2 it fails
  on the assertion, not on import.

### Tests → acceptance criteria

| Test | Criterion |
|---|---|
| `test_startup_check_passes_on_a_healthy_cluster` (integration) | AC1: healthy cluster, check passes |
| `test_wait_for_cluster_health_passes_at_once_on_a_ready_cluster` | AC1 (unit side); requirement "each step logs what it found" |
| `test_startup_fails_after_logged_retries_when_the_cluster_never_becomes_ready[red, unreachable]` | AC2: unreachable or `red` until the timeout, bounded and logged retries, error names OpenSearch |
| `test_wait_for_cluster_health_retries_until_the_cluster_is_ready` | AC2: every attempt logged; requirement "poll with backoff until `yellow` or `green`" |
| `test_retry_delays_double_up_to_the_maximum` | AC2: backoff, bounded delay |
| `test_a_health_request_that_hangs_is_bounded_by_the_timeout` | AC2: bounded, even for a hanging request |
| `test_an_unexpected_error_is_not_retried` | ADR-0008: retries only for transient faults |
| `test_wait_for_cluster_health_retries_a_server_error_until_the_cluster_is_ready` | AC2, ADR-0008: HTTP 5xx is transient and retried |
| `test_a_client_error_fails_at_once_without_retrying[400, 401, 403, 404]` | ADR-0008: a permanent HTTP error stops startup at once |
| `test_lifespan_closes_the_client_on_shutdown` | AC3 |
| `test_lifespan_closes_the_client_when_the_check_fails` | AC3, AC2 (the failure leaves the lifespan, so startup stops) |
| `test_lifespan_runs_the_check_with_a_client_for_the_configured_url` | Requirement: client from `OPENSEARCH_URL`, check run in the lifespan |
| `test_create_app_runs_the_default_steps` | Requirement: the lifespan in `create_app()` runs the check |
| `test_run_startup_check_runs_the_steps_in_order_and_logs_that_it_passed`, `test_run_startup_check_stops_at_the_first_failing_step`, `test_cluster_health_is_the_first_step` | Requirement: `app/bootstrap/` as an ordered list of steps |
| `test_rejects_an_invalid_url` (new values), `test_whitespace_and_trailing_slashes_are_removed_from_a_url` | 0014 round 1 finding 2; the client gets a valid URL |
| Existing component tests in `make check`, with no stack running | AC4 |
| Phase 3 command check | AC5 |
| `make check`, `make test-integration` in Phase 2 | AC6 |

### Commands (agent runs, records)

```bash
make test-unit
make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools'
make test-component
make test-integration
make lint
```

Expected:

- `make test-unit`: interrupted at collection with
  `ModuleNotFoundError: No module named 'app.bootstrap'` from
  `tests/unit/test_checks.py` and `tests/unit/test_main.py` (exit 2).
- The second run gets past collection. The new `test_config.py` cases fail
  (the bad port, query and fragment values are accepted, and the trailing
  slash is kept). The two modules still show collection errors, and the
  existing tests pass. (exit 1)
- `make test-component`: 3 passed (exit 0). Unchanged, with no stack.
- `make test-integration`: 2 passed, 1 failed. `test_startup_check_passes_on_a_healthy_cluster`
  fails its assertion, since no `Startup check passed` record exists
  (exit 1).
- `make lint` may fail only on `I001` for the missing first-party module,
  as in 0014. It's recorded either way.

### Success Criteria:

#### Automated Verification:

- [x] The red runs above are recorded with their output and exit codes.
- [x] No file under `app/` has changed yet (`git status --porcelain app/`
      is empty).

#### Before state for Phase 3 (agent runs, records)

- [x] Phase 3's commands, run now: the `api` log has no `Startup check`
      line, and with the unreachable override the `api` is still `running`.

---

## Phase 2: Bootstrap, Lifespan, Logging and URL Validation (implementation)

### Overview

Write the code until every Phase 1 test passes, then `make check` and
`make test-integration`.

### Changes Required:

#### 1. URL validation

**File**: `app/config.py`

```python
def _require_http_url(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.port == 0:
        raise ValueError("must be an http:// or https:// URL")
    if parts.query or parts.fragment:
        raise ValueError("must not have a query or fragment")
    return value.rstrip("/")


HttpUrlText = Annotated[
    str, StringConstraints(strip_whitespace=True), AfterValidator(_require_http_url)
]
```

Reading `parts.port` raises `ValueError` for a non-numeric or
out-of-range port, which pydantic reports at the variable. Port `0` is
rejected with it. Comparing to `0` avoids ruff's useless-expression rule
(B018) for a bare `parts.port`. The defaults and `.env.example` are
unchanged.

#### 2. Startup check

**File**: `app/bootstrap/__init__.py` (new, empty) and
`app/bootstrap/checks.py` (new)

```python
logger = logging.getLogger(__name__)

RETRY_DELAY_SECONDS = 0.5
MAX_RETRY_DELAY_SECONDS = 5.0
READY_STATUSES = frozenset({"yellow", "green"})


class StartupCheckError(RuntimeError): ...


@dataclass
class StartupContext:
    settings: Settings
    opensearch: AsyncOpenSearch


Step = Callable[[StartupContext], Awaitable[None]]


def retry_delays(first: float, maximum: float) -> Iterator[float]: ...


def is_transient(error: TransportError) -> bool: ...


async def wait_for_cluster_health(context: StartupContext) -> None:
    timeout = context.settings.opensearch_startup_timeout_seconds
    logger.info("Waiting up to %s s for OpenSearch to report yellow or green", timeout)
    delays = retry_delays(RETRY_DELAY_SECONDS, MAX_RETRY_DELAY_SECONDS)
    attempt, reason = 0, "no response"
    try:
        async with asyncio.timeout(timeout):
            while True:
                attempt += 1
                try:
                    status = (await context.opensearch.cluster.health())["status"]
                except TransportError as error:
                    if not is_transient(error):
                        raise StartupCheckError(...) from error
                    reason = f"{type(error).__name__}: {error}"
                else:
                    if status in READY_STATUSES:
                        logger.info("OpenSearch cluster is %s (attempt %d)", status, attempt)
                        return
                    reason = f"cluster status {status}"
                delay = next(delays)
                logger.warning(
                    "OpenSearch not ready (attempt %d, %s); retrying in %.1f s",
                    attempt, reason, delay,
                )
                await asyncio.sleep(delay)
    except TimeoutError as error:
        raise StartupCheckError(
            f"OpenSearch did not report yellow or green within {timeout} s "
            f"({attempt} attempts, last: {reason})"
        ) from error


STEPS: tuple[Step, ...] = (wait_for_cluster_health,)


async def run_startup_check(context: StartupContext, steps: Sequence[Step]) -> None:
    for step in steps:
        await step(context)
    logger.info("Startup check passed")
```

The sketch is a guide. The implementer keeps the behaviour the tests pin and
may simplify. The delay constants are read when the step runs, so the tests
can patch them.

#### 3. Lifespan

**File**: `app/main.py`

```python
def create_app(settings: Settings, steps: Sequence[Step] = STEPS) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with AsyncOpenSearch(hosts=[settings.opensearch_url]) as opensearch:
            await run_startup_check(StartupContext(settings, opensearch), steps)
            yield

    app = FastAPI(lifespan=lifespan)
    app.state.settings = settings
    return app
```

`AsyncOpenSearch` is imported into `app.main` by name, so the tests can
replace `main.AsyncOpenSearch`. Importing `app.main` still reads nothing from
the environment, and `test_importing_the_module_does_not_read_the_environment`
keeps passing.

#### 4. Logging

**File**: `app/asgi.py`

```python
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s: %(message)s")
app = create_app(Settings())
```

`asgi.py` is the composition root, the module only uvicorn and its own tests
import. The format lines up with uvicorn's `INFO:     ...` lines. There's no
unit test: pytest's log handlers make `basicConfig` a no-op in tests. Phase 3
checks it on the real container. 6.5's `app/logging/` replaces this later.

#### 5. README

**File**: `README.md`, a "Startup check" paragraph after "Configuration":

> Before it serves, the api checks the services it depends on. For now it
> waits up to `OPENSEARCH_STARTUP_TIMEOUT_SECONDS` for OpenSearch to report
> `yellow` or `green`, logging each attempt, and stops if it doesn't.
> `make up` returns once the `api` container is running, before the check
> finishes, so on first start watch `make logs` for `Startup check passed`.

### Success Criteria:

#### Automated Verification:

- [x] `make test-unit` passes (exit 0).
- [x] `make test-component` passes with no stack running (exit 0). AC4.
- [x] `make check` passes: lint, strict mypy, unit and component tests,
      coverage at least 90% (exit 0). AC6.
- [x] `make test-integration` passes, 3 tests (exit 0). AC1, AC6.

---

## Phase 3: `make up` and Fail-Fast Container Checks (commands)

### Overview

AC5 ("`make up` starts the api and its logs show the check passed") and
uvicorn exiting non-zero on a failed check have no unit test against the
real container. They're shown with commands, run in Phase 1 (before) and
after Phase 2. The override goes in WSL's `/tmp`, not the repo or `.env`.
`--no-deps` leaves `opensearch` and `ollama` alone.

### Commands

```bash
make up; echo "exit $?"
sleep 5
docker compose ps api --format '{{.Service}} {{.State}}'
docker compose logs api 2>&1 | grep -E 'app.bootstrap|Startup check|Application startup|Uvicorn running'

cat > /tmp/nevis-0015-unreachable.yml <<'EOF'
services:
  api:
    environment:
      OPENSEARCH_URL: http://nowhere.invalid:9200
      OPENSEARCH_STARTUP_TIMEOUT_SECONDS: "5"
EOF
docker compose -f docker-compose.yml -f /tmp/nevis-0015-unreachable.yml up -d --build --no-deps api; echo "exit $?"
sleep 15
docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
docker compose logs api 2>&1 | grep -E 'not ready|StartupCheckError|Application startup|Uvicorn running'

make up; echo "exit $?"
docker compose ps api --format '{{.Service}} {{.State}}'
docker compose logs api 2>&1 | tail -4
git status --porcelain
```

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [x] Before: `make up` exits 0, `api` is running, and its log has no
      `app.bootstrap` or `Startup check` line. With the unreachable
      override, `api` is still `running`: the URL isn't used.
- [x] After: `make up` exits 0, `api` is `running`, and its log shows
      `OpenSearch cluster is green` (or `yellow`) `(attempt 1)` and
      `Startup check passed`, before `Application startup complete`. AC5.
- [x] After: with the unreachable override, `api` is `exited` with a
      non-zero code (uvicorn uses 3 for a failed startup). The log shows
      numbered `OpenSearch not ready` warnings, `StartupCheckError:
      OpenSearch did not report yellow or green within 5.0 s`, and
      `Application startup failed`.
- [x] After: the final `make up` (positive control) exits 0 and `api` is
      `running` with the normal configuration.
- [x] `git status --porcelain` lists only the files in "Desired End State",
      this plan and the validation file.

#### Manual Verification:

- [x] The user sees the tests, the code and the recorded results in the PR
      walkthrough.

---

## Testing Strategy

### Unit Tests:

- The health step against a fake cluster: ready at once (`yellow`,
  `green`), ready after failures, never ready (`red`, unreachable), a hanging
  request, an unexpected error. All timings run in well under a second
  through patched delay constants and a 0.2 s timeout.
- The backoff sequence as a pure function.
- The runner: order, shared context, stop at the first failure, "passed" log.
- The lifespan: client from the configured URL, check run, client closed on
  shutdown and on failure, default steps used.
- URL validation: bad port, query, fragment, whitespace and trailing slash.

### Integration Tests:

- The full lifespan against `nevis-test`, in-process from `tools`. Later
  tickets' steps run here automatically.

### Command checks:

- `make up` logs the check passing; an unreachable URL stops the container
  non-zero, with the logged retries; the normal configuration runs again.

## Performance Considerations

On a healthy cluster the check costs one `_cluster/health` request at
startup. On first start the api now waits for the cluster, but compose
already starts it only after `opensearch` is healthy.

## Migration Notes

None. Every existing `.env` value stays valid, except a URL with a query,
fragment or bad port, which never worked against the client anyway.

## References

- Ticket: `meta/tickets/0015-opensearch-connection-and-startup-check-hook.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 6.1,
  6.2, 6.5, 6.6, 6.7)
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- 0014: `meta/prs/0014-settings-and-configuration-validation.md`,
  `meta/reviews/prs/0014-settings-and-configuration-validation-review-1.md`
  (findings 2 and 4)
- Pattern for the command checks: `meta/plans/2026-12-06-0014-settings-and-configuration-validation.md`, Phase 3
