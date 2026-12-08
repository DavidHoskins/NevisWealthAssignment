---
date: "2026-12-08T03:45:00+00:00"
type: plan
skill: create-plan
ticket: "0035"
status: approved
---

# 0035: OpenSearch Request Timeout and Retry Policy Implementation Plan

## Overview

The app's one OpenSearch client is built in one place, with an explicit
request timeout and no transport retries. Every retry the app makes is then
its own, bounded and logged (ADR-0008):

- **A factory.** `build_opensearch(settings)` in
  `app/bootstrap/opensearch.py` returns
  `AsyncOpenSearch(hosts=[settings.opensearch_url],
  timeout=settings.opensearch_request_timeout_seconds, max_retries=0,
  retry_on_timeout=False)`. The lifespan uses it, through a new
  `create_app` parameter, `opensearch_factory`, which defaults to it. Tests
  pass their own factory and no longer monkeypatch `main.AsyncOpenSearch`
  (0015 review, finding 10).
- **A setting.** `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`, a positive finite
  number, default `15` (0032: the slowest worst-case create, 3.93 s, × 3,
  rounded up to a multiple of 5).
- **The startup check keeps working.** Its waits already retry on their
  own (`poll_until`). With the new client, each attempt in them is one
  request, bounded by the request timeout. The one-shot calls between the
  waits now fail the start at once on a 5xx or a lost connection, where
  opensearch-py used to retry them silently (Key Discoveries).
- **`/health` doesn't change.** `HEALTH_CHECK_TIMEOUT_SECONDS` (5) bounds
  the whole OpenSearch check and is shorter than the request timeout, so it
  still decides. A failed answer is now down at once, not after up to three
  hidden tries.
- **Docs.** Design 1.2, 1.3, 6.1, 6.2, 6.7 and 8.3, `.env.example` and the
  README list the setting and say there are no transport retries.

Under CLAUDE.md rule 3, as amended for `/orchestrate`:

- **Phase 1 is tested first.** The agent writes the failing unit tests and
  the new integration test, runs them through `make` and keeps the output.
  No file under `app/` changes in that phase. The integration test is a
  guard: it passes on today's code and must still pass after Phase 2.
- **Phase 2** is the code, `.env.example` and the documentation, worked on
  until `make check` and `make test-integration` pass.
- **Phase 3 is checked by commands** on the dev stack: the startup check
  and `/health` on the running api, the client the running api builds, and
  how many tries opensearch-py makes when OpenSearch is down. The test
  suites can't show these on the real stack. The commands run before the
  change (in Phase 1, before anything else) and after it.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md`.

## Current State Analysis

- **`app/main.py:39`** builds the client inline in the lifespan:
  `AsyncOpenSearch(hosts=[settings.opensearch_url])`. That is
  opensearch-py 3.2's defaults: `max_retries=3`, `retry_on_status=(502,
  503, 504)`, `retry_on_timeout=False`, a 10 s timeout. The same client
  goes into the `StartupContext` and serves `/health` and, from 0039, the
  repositories (design 6.2).
- **`app/config.py`** has `opensearch_startup_timeout_seconds`,
  `embedding_model_deploy_timeout_seconds`, `health_check_timeout_seconds`
  and `summary_model_pull_timeout_seconds`, all of the `Timeout` type
  (`float`, `gt=0`, no `inf` or `nan`). There is no request timeout.
- **`app/bootstrap/opensearch.py`** holds only `READY_STATUSES`. 0034 made
  it the home of OpenSearch knowledge shared outside the steps.
- **`app/bootstrap/runner.py`:**
  - `poll_until` (`:42-74`) runs each check inside one
    `asyncio.timeout(within)`. It retries `NotReady` and transient
    `TransportError`s (`is_transient`: a `ConnectionError`, which includes
    `ConnectionTimeout`, or a status of 500 or more) with backoff from 0.5
    s to 5 s, logging each retry. Any other `TransportError` stops the
    start.
  - `request` (`:77-89`) wraps the one-shot calls. Any `TransportError`,
    apart from the allowed 404 and "already exists", stops the start with
    `StartupCheckError`.
- **Who polls and who calls once:**
  - `poll_until`: cluster health (step 1), the ML task and the model
    settle waits (step 3).
  - `request`: the cluster settings (step 2), the model search, register
    and deploy calls (step 3), the pipelines (steps 4 and 5), the indices
    (step 6).
- **`app/services/health.py:38-49`** wraps each dependency check in
  `asyncio.timeout(HEALTH_CHECK_TIMEOUT_SECONDS)`. The OpenSearch check
  makes two requests in turn (cluster health, then the model). Any
  exception or the timeout is down, logged at WARNING with the reason.
- **Tests:**
  - `tests/unit/test_main.py:19-37` replaces `main.AsyncOpenSearch` with a
    recorder and asserts `client_arguments == [{"hosts": [url]}]`.
  - `tests/conftest.py`'s `fake_cluster` builds its own
    `AsyncOpenSearch(hosts=["http://opensearch.invalid:9200"])` and
    replaces its methods. It never sends a request.
  - `tests/integration/conftest.py:28-31`'s `opensearch` fixture builds
    `AsyncOpenSearch(hosts=[opensearch_url])` with the defaults. Every
    integration `run_steps` uses it.
  - `tests/integration/test_startup_check.py` has one test: the app's
    lifespan passes on the test cluster, whatever state earlier tests left.
  - Counts on `base/after-0028` (collected 2026-12-08): unit 474,
    component 84, integration 42.
- **Docs:** `.env.example`, design 6.7 and the README don't have the
  setting. Design 6.2 says the clients are "created once in the lifespan
  hook". The README's "Startup check" step 1 says "Only connection errors
  and HTTP 5xx are retried".

### Key Discoveries

Probed on 2026-12-08 in WSL Ubuntu, in the `tools` image (opensearch-py
3.2.0), with scripts in the session scratchpad (`s35/`). Nothing in the
repo was changed.

- **The client's policy can be read without a request.** `AsyncTransport`
  builds its connections lazily (0032), but the settings are on the
  transport at once:
  `AsyncOpenSearch(hosts=["http://search.example:9201"], max_retries=0,
  retry_on_timeout=False, timeout=7.5).transport` has `max_retries` 0,
  `retry_on_timeout` False, `kwargs` `{'timeout': 7.5}` and `hosts`
  `[{'host': 'search.example', 'port': 9201}]`. Unit tests assert these
  public attributes.
- **The retry loop** (`AsyncTransport.perform_request`): a
  `ConnectionTimeout` is retried only if `retry_on_timeout`; any other
  `ConnectionError` is always retried; a status in `retry_on_status` is
  retried; the error is raised when `attempt == max_retries`. With
  `max_retries=0` every error is raised on the first try.
- **One host means a `DummyConnectionPool`** (`Transport.set_connections`:
  `len(connections) == 1`). Its `mark_dead` does nothing, so a failed try
  doesn't take the only connection out of use. The startup polling's next
  attempt reuses it.
- **A loopback server shows the policy in a unit test.** A scratch pytest
  file, run with the project's pytest settings (`filterwarnings = error`,
  `asyncio_mode = auto`), used `aiohttp.web` and
  `aiohttp.test_utils.TestServer` on 127.0.0.1. aiohttp comes with
  `opensearch-py[async]`. All five cases passed in 0.71 s, with no
  warnings:

  | Case | Strict client (`max_retries=0`) | Default client |
  |---|---|---|
  | `503` once, then `200` | `TransportError` 503; server saw 1 request; 1 `opensearch` WARNING | `ok`; server saw 2 requests; 1 WARNING |
  | refused connection (a closed loopback port) | `ConnectionError` `'N/A'`; 1 WARNING | `ConnectionError` `'N/A'`; 4 WARNINGs |
  | answer after 1 s, timeout 0.1 s | `ConnectionTimeout`; server saw 1 request | not run |

  So "fails at once" shows as the error and one request; "logs no retry"
  shows as one `opensearch` WARNING, against four for the default client
  on a refused connection.
- **The startup check with the new client:**
  - **The waits behave the same.** A refused connection (OpenSearch still
    booting) comes back at once as `ConnectionError`. `poll_until` logs
    and backs off, as it does today after opensearch-py's three silent
    tries. A `502`, `503` or `504` comes back on the first try and is
    transient (`>= 500`). A hung request ends at 15 s (was 10 s) with
    `ConnectionTimeout`, which is transient, or earlier at the wait's own
    bound. The total wait is still bounded by the same settings
    (`OPENSEARCH_STARTUP_TIMEOUT_SECONDS`,
    `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`). Only the number of logged
    attempts can grow, since each attempt is one try now.
  - **The one-shot calls lose their hidden retries.** They run after
    cluster health is yellow or green. A `502`, `503` or `504`, or a lost
    connection, on one of them used to be retried up to three times
    without delay; now it stops the start with `StartupCheckError` naming
    the call. That is ADR-0008's rule: retries only where code makes them
    and logs them. Every step reads before it writes, so `make up` again
    resumes. The integration suite runs on a fresh test cluster each time
    (`make test-integration` ends with `down -v`), so its first
    `run_steps` is a real first start with the new client: it registers
    and deploys the model and creates everything.
  - **Each one-shot call can take 15 s, not 10 s, before it times out.**
    Design 8.3's 40-minute `start_period` has about 8 minutes of margin
    over the 32-minute worst case of the waits. The twenty or so calls
    between the waits answer in well under a second normally; even all of
    them hanging to their timeout (about 5 minutes) would fit. No compose
    change.
- **The health check and the request timeout:**
  - `HEALTH_CHECK_TIMEOUT_SECONDS` (5) bounds the OpenSearch check as a
    whole (two requests); the request timeout (15) bounds each request. At
    the defaults the health timeout is the shorter, so `/health` answers
    within about 5 s as now, with reason `no answer within 5.0 s`.
  - If someone sets the request timeout below the health timeout, a hung
    request ends as `ConnectionTimeout` first, and the reason says so.
    Either way it is down. The two settings bound different things, so no
    cross-field rule is added.
  - With no transport retries, a `503` or a refused connection makes the
    check down on the first try. Today it can be retried up to three times
    inside the 5 s.
- **The api's logs show the tries.** `configure_logging` keeps the
  `opensearch` logger at WARNING or above (`BODY_LOGGERS`), and
  opensearch-py logs every failed try there (`log_request_fail`). Each
  line carries the request's `request_id`, so one `/health` call can be
  told apart from the compose health check's calls.

## Desired End State

- **`app/config.py`:** `opensearch_request_timeout_seconds: Timeout = 15`,
  after `opensearch_startup_timeout_seconds`.
- **`app/bootstrap/opensearch.py`:** `READY_STATUSES` and
  `build_opensearch(settings)`, as sketched.
- **`app/main.py`:** `create_app(settings, steps=STEPS,
  routers=BUSINESS_ROUTERS, opensearch_factory=build_opensearch)`. The
  lifespan opens `opensearch_factory(settings)`. `main.py` no longer
  imports `AsyncOpenSearch` except for the type.
- **Tests:**
  - `tests/unit/test_opensearch.py` (new): the factory's settings, and its
    client against a loopback server.
  - `tests/unit/test_config.py`: the new default, the value from the
    environment, and the four invalid values.
  - `tests/unit/test_main.py`: a recording factory passed to `create_app`;
    no monkeypatch of `main`.
  - `tests/integration/conftest.py`: the `opensearch` fixture is
    `build_opensearch(Settings())`.
  - `tests/integration/test_startup_check.py`: a start on a cluster
    without the app's indices, pipelines and auto-create setting, then a
    second start.
  - Counts: unit 483 (474 + 9), component 84, integration 43 (42 + 1).
    Coverage stays at 100% (at least 90%).
- **`.env.example`:** `OPENSEARCH_REQUEST_TIMEOUT_SECONDS=15`, after
  `OPENSEARCH_STARTUP_TIMEOUT_SECONDS`.
- **Docs:** design 1.2, 1.3, 6.1, 6.2, 6.7 and 8.3, and the README's
  "Startup check" and "Health" sections, match.
- **Checks:** `make check` and `make test-integration` pass, and Phase 3's
  commands give the results stated.

## What We're NOT Doing

- **No retries anywhere new.** No retry of request-time calls in the
  client or the startup check's one-shot calls. Request-time retries belong
  to the code that knows the operation (the compensating delete, 0040).
- **No per-call timeouts.** The startup poll's health call doesn't get a
  shorter `request_timeout` (0015 review finding 13's suggestion): each
  attempt is now one try of at most 15 s, inside the wait's own bound.
  `/health` keeps its `asyncio.timeout`.
- **No cross-field rule** between `HEALTH_CHECK_TIMEOUT_SECONDS` and
  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (Key Discoveries).
- **No `retry_on_status` change.** With `max_retries=0` it has no effect.
- **No mapping of request-time errors to `503`.** That is 0037 and 0039.
- **No TLS or credentials in the factory.** The deployment step adds them
  (8.5).
- **No change to the Ollama client** (`httpx.AsyncClient`, built inline in
  the lifespan). Its timeouts are 0041's.
- **No change to `fake_cluster`** in `tests/conftest.py`. Its client never
  sends a request, so its policy doesn't matter.
- **No `start_period` change** (Key Discoveries).
- **No ADR-0008 wording change.** The run log's proposed wording about
  backoff delays in code is not this ticket's.
- **No simplify, review or ticket-closing steps** in this plan; the
  orchestrator runs those.

## Implementation Approach

Three phases:

1. **Tests first.** The baseline and Phase 3's "before" commands, then the
   unit tests (red) and the integration guard (green on today's code).
2. **The code and the docs.** The setting, the factory, `create_app`, the
   integration fixture, `.env.example`, the design and the README.
3. **Commands on the dev stack,** after the change.

### Sketches

`app/bootstrap/opensearch.py`:

```python
from opensearchpy import AsyncOpenSearch

from app.config import Settings

READY_STATUSES = frozenset({"yellow", "green"})


def build_opensearch(settings: Settings) -> AsyncOpenSearch:
    return AsyncOpenSearch(
        hosts=[settings.opensearch_url],
        timeout=settings.opensearch_request_timeout_seconds,
        max_retries=0,
        retry_on_timeout=False,
    )
```

`app/config.py`, in `Settings`:

```python
    opensearch_startup_timeout_seconds: Timeout = 120
    opensearch_request_timeout_seconds: Timeout = 15
```

`app/main.py`:

```python
def create_app(
    settings: Settings,
    steps: Sequence[Step] = STEPS,
    routers: Sequence[APIRouter] = BUSINESS_ROUTERS,
    opensearch_factory: Callable[[Settings], AsyncOpenSearch] = build_opensearch,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with (
            opensearch_factory(settings) as opensearch,
            httpx.AsyncClient(base_url=settings.ollama_url) as ollama,
        ):
            ...
```

`tests/unit/test_opensearch.py`, the shape of the loopback tests:

```python
async def test_a_503_fails_at_once_after_one_request(
    settings_for: SettingsFor, caplog: pytest.LogCaptureFixture
) -> None:
    seen: list[str] = []

    async def answer(request: web.Request) -> web.Response:
        seen.append(request.path)
        if len(seen) == 1:
            return web.json_response(UNAVAILABLE, status=503)
        return web.json_response({"status": "green"})

    caplog.set_level(logging.WARNING, logger="opensearch")
    async with serve(answer) as url, build_opensearch(settings_for(url)) as client:
        with pytest.raises(TransportError) as caught:
            await client.cluster.health()

    assert caught.value.status_code == 503
    assert seen == ["/_cluster/health"]
    assert len(opensearch_warnings(caplog)) == 1
```

The sketches fix the behaviour. Names, wording and code may change if the
tests stay as planned.

### Routine decisions

- **The factory lives in `app/bootstrap/opensearch.py`**, beside
  `READY_STATUSES`. 0034 made that module the home of OpenSearch knowledge
  shared outside the steps, and code outside `app/bootstrap` may import it
  (design 6.2). A new top-level module for one function was the
  alternative.
- **`create_app` takes the factory as a parameter**, as it takes `steps`
  and `routers`. Tests pass a recording factory; nothing patches `main`.
  Patching `main.build_opensearch` was the alternative; the ticket asks for
  a seam instead.
- **`retry_on_timeout=False` is passed explicitly**, though it is the
  default, so the factory states the whole policy (ticket).
- **The policy tests use a loopback server in `tests/unit/`.** The ticket
  puts them in the unit suite. The marker text says "no I/O", but only a
  real HTTP answer goes through opensearch-py's retry loop and its own log
  line; patching the connection would skip the log line. The server is
  in-process on 127.0.0.1 and the tests take well under a second.
  `aiohttp` is imported directly in the test; it is the async client's own
  transport, so no dependency is added.
- **No control case with the default client in the suite.** Each policy
  test fails against the default policy anyway: the `503` case succeeds on
  the second request, and the refused case logs four lines. The Key
  Discoveries table records the defaults.
- **The integration fixture uses the factory**, so every integration
  `run_steps` runs with the app's policy, including the first start on the
  fresh test cluster.
- **"Empty cluster" in the integration test** means without the app's
  indices, pipelines and `action.auto_create_index` (the existing
  `without_the_*` fixtures). The embedding model stays: removing it means
  a new register and deploy of several minutes, and the suite's first
  `run_steps` already does that on the fresh test cluster with the
  factory's client. The test goes through `create_app` with its default
  factory, so it starts the app exactly as uvicorn does, summary model
  step included.
- **Phase 3 stops OpenSearch on the dev stack** to count opensearch-py's
  tries for one `/health` call. It is restored with `make up`, as 0032
  did. The model redeploys after the restart; `make up` waits for the
  api's startup check, which waits for it.

## Phase 1: Baseline and the tests (tests first)

### Overview

Record the baseline and Phase 3's "before" commands. Then write the tests
and run them through `make`. No file under `app/` changes in this phase.

### Changes Required

#### 1. Baseline (validation, "Before")

- `git status --porcelain` is empty, and the branch is
  `ticket/0035-opensearch-request-timeout-and-retry-policy`.
- The counts: `docker compose run --rm -T tools pytest -m <suite>
  --collect-only -q | tail -1` for `unit`, `component` and `integration`
  gives 474, 84 and 42.
- `make check` (with coverage) and `make test-integration` pass.
- Phase 3's commands, "before".

#### 2. `tests/unit/test_config.py`

- `DEFAULTS` gains `"opensearch_request_timeout_seconds": 15`.
- `test_values_come_from_the_environment` sets
  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS=7.5` and asserts it.
- `test_rejects_a_timeout_that_is_not_positive_and_finite` gains
  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (four cases: `0`, `-1`, `inf`,
  `nan`). `assert_rejected` checks that the error names the variable (AC2).
- `test_env_example_lists_every_setting_with_its_default` needs no edit;
  it fails until `.env.example` has the line.

#### 3. `tests/unit/test_opensearch.py` (new)

All through `build_opensearch` from `app.bootstrap.opensearch`, with
settings built from the `environment` fixture plus `OPENSEARCH_URL` and
`OPENSEARCH_REQUEST_TIMEOUT_SECONDS` set per test:

- `test_the_client_has_no_retries_the_configured_timeout_and_url`: with
  `http://search.example:9201` and `7.5`, the transport has `max_retries`
  0, `retry_on_timeout` False, `kwargs["timeout"]` 7.5 and `hosts`
  `[{"host": "search.example", "port": 9201}]` (AC1).
- `test_a_503_fails_at_once_after_one_request`: a loopback server answers
  `503` to the first request and `200` after. `cluster.health()` raises
  `TransportError` with `status_code` 503; the server saw one request; the
  `opensearch` logger has one WARNING record (AC3).
- `test_a_refused_connection_fails_at_once_and_is_logged_once`: a closed
  loopback port (bound, then closed). `ConnectionError` that isn't a
  `ConnectionTimeout`; one `opensearch` WARNING record.
- `test_a_request_slower_than_the_timeout_ends_after_one_try`: the server
  answers after 1 s, the timeout is 0.1 s. `ConnectionTimeout`; the server
  saw one request.

A small async context manager in the module starts an `aiohttp.web`
application under `TestServer` on 127.0.0.1 and yields its URL without
the trailing slash.

#### 4. `tests/unit/test_main.py`

- The `client_arguments` fixture and the `monkeypatch` of
  `main.AsyncOpenSearch` go. The `cluster` fixture returns the fake
  cluster, and a `factory` fixture returns a function that records the
  settings it is given and returns `cluster.client`. Each test passes
  `opensearch_factory=factory` to `create_app`.
- `test_lifespan_runs_the_check_with_a_client_for_the_configured_url`
  becomes `test_lifespan_runs_the_check_with_the_client_the_factory_builds`:
  the factory was called once, with the app's settings, and the context
  holds its client.
- New `test_create_app_builds_the_client_with_build_opensearch_by_default`:
  `inspect.signature(main.create_app).parameters["opensearch_factory"].default`
  is `build_opensearch`.

#### 5. `tests/integration/test_startup_check.py`

New `test_startup_check_passes_on_an_empty_cluster_and_on_a_second_start`,
with the `without_the_indices`, `without_the_pipelines` and
`without_the_auto_create_setting` fixtures:

- The first `create_app(Settings())` lifespan passes. Its log has
  `Startup check passed`, `Set cluster setting action.auto_create_index`,
  the two `Created … pipeline` lines and three `Created index` lines.
- A second app's lifespan passes too. Its log has `Startup check passed`
  and no `Created` or `Set cluster setting` line.

The log lines are read with `tests/logs.py`'s `messages`, cleared between
the two starts.

### Success Criteria

#### Automated Verification

- [x] `git status --porcelain app/` is empty at the end of the phase.
- [x] **Red run** (validation, Phase 1):
  - `make test-unit` fails exactly these: `test_defaults_follow_the_design`,
    `test_values_come_from_the_environment`, the four new
    `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` cases,
    `test_env_example_lists_every_setting_with_its_default`, the four
    tests of `test_opensearch.py` (the factory doesn't exist), and every
    `test_main.py` test that passes `opensearch_factory` or reads the
    default. Every other unit test passes. *(As run: `test_main.py` and
    `test_opensearch.py` errored at collection rather than failing, and
    `make test-unit` exited 2; the rest was shown with
    `--continue-on-collection-errors`. See validation, Phase 1.)*
  - `make lint` passes.
  - `make typecheck` fails only on the names that don't exist yet:
    `build_opensearch`, `opensearch_request_timeout_seconds` and the
    `opensearch_factory` argument.
  - `make test-component` passes (84). *(As run: `make test-component`
    exited 2 on the same collection errors; the 84 passed with
    `--continue-on-collection-errors`, exit 1. See validation, Phase 1.)*
- [x] **The guard:** `make test-integration` passes on today's code with
      the new test (43). The fixture still builds its own client in this
      phase; it switches to the factory in Phase 2. *(As run: the recipe
      was run by hand with `--continue-on-collection-errors`; 43 passed,
      exit 1 from the two collection errors. See validation, Phase 1.)*

---

## Phase 2: The setting, the factory and the docs

### Overview

Make Phase 1's tests pass, switch the integration fixture to the factory,
and bring `.env.example`, the design and the README up to date.

### Changes Required

#### 1. Code

- **`app/config.py`:** the setting, as sketched.
- **`app/bootstrap/opensearch.py`:** `build_opensearch`, as sketched.
- **`app/main.py`:** the `opensearch_factory` parameter and its use, as
  sketched.

#### 2. `tests/integration/conftest.py`

The `opensearch` fixture becomes `async with
build_opensearch(Settings()) as client`. The `opensearch_url` fixture goes
if nothing else uses it.

#### 3. `.env.example`

`OPENSEARCH_REQUEST_TIMEOUT_SECONDS=15` after
`OPENSEARCH_STARTUP_TIMEOUT_SECONDS=120`.

#### 4. Design (`meta/research/2026-12-01-search-api-architecture.md`)

- **1.2:** a bullet after the table: the startup check uses the app's one
  client, which has no transport retries. Its waits (steps 1 and 3) retry
  on their own, with backoff and a log line per attempt, each attempt one
  request bounded by `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`. A one-shot call
  that fails stops the start; `make up` again resumes, since every step
  reads first.
- **1.3:** OpenSearch requests are bounded by
  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` and never retried by the client. A
  retried `_create` whose first try was applied would answer `409` to its
  own request, and a timed-out write may still be applied (0032), so only
  the code that knows the operation retries.
- **6.1:** `opensearch.py`: "the client factory (`build_opensearch`) and
  the cluster statuses that count as ready".
- **6.2:** "Everything is async": the OpenSearch client is built by
  `build_opensearch(settings)` with `max_retries=0` and the request
  timeout; the lifespan creates both clients once.
- **6.7:** a row after `OPENSEARCH_STARTUP_TIMEOUT_SECONDS`:
  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` | `15` | "Timeout for each
  OpenSearch request, at startup and during requests. No transport
  retries. 0032: the slowest worst-case create took 3.93 s; × 3, rounded
  up to a multiple of 5".
- **8.3:** "plus margin for the requests between the waits" gains "(each
  bounded by `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`)".

#### 5. README

- **"Startup check", step 1:** each attempt is one request, bounded by
  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (default 15); the OpenSearch client
  never retries on its own, so the attempts logged are all the attempts
  made.
- **"Health":** each OpenSearch request is also bounded by
  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`; `HEALTH_CHECK_TIMEOUT_SECONDS`,
  the shorter at the defaults, bounds the whole check. An error from
  OpenSearch is down at once; it isn't retried.

### Success Criteria

#### Automated Verification

- [x] `make check` passes, coverage 100% (at least 90%).
- [x] `make test-integration` passes.
- [x] Counts: unit 483, component 84, integration 43.
- [x] `grep -rn "AsyncOpenSearch(" app` finds only
      `app/bootstrap/opensearch.py`.
- [x] `grep -rn "monkeypatch.setattr(main" tests` finds nothing.
- [x] `grep -n OPENSEARCH_REQUEST_TIMEOUT_SECONDS .env.example README.md
      meta/research/2026-12-01-search-api-architecture.md` lists the
      `.env.example` line, the README's two sections and the design's 1.2,
      1.3, 6.7 and 8.3.

---

## Phase 3: The running stack (checked by commands)

### Overview

Each block is one WSL script, run from `/mnt/f/Nevis - Backend Home
Assignment` with `pipefail` and stderr merged, using `MSYS_NO_PATHCONV=1
wsl -d Ubuntu -- bash <script>`. The scripts live in the session
scratchpad. The WSL VM stops after about 60 s idle, so each block starts
with `make up`. No command reads or prints `.env`. Each block runs
**before** (Phase 1, item 1) and **after** Phase 2. The log filters run
with `python3` in WSL, as 0032's did, or with `grep` on the JSON fields.

### Commands

#### 1. Startup and health

- `make up`, then the api's `Startup check passed` line from `docker
  compose logs api`, and `curl -s -w "\nHTTP %{http_code}\n"
  http://127.0.0.1:8000/health`.
- Expected before and after: the line is there, and `/health` gives `200`
  with both up.

#### 2. The client the running api builds

- Before: `grep -n "AsyncOpenSearch" app/main.py` (the inline
  construction), and `docker compose exec -T api python -c` printing the
  transport's `max_retries`, `retry_on_timeout`, `kwargs` and `hosts` of
  `AsyncOpenSearch(hosts=[Settings().opensearch_url])`, as `main.py` builds
  it today. Expected: `max_retries` 3, `retry_on_timeout` False, no
  `timeout` in `kwargs` (the 10 s default), and `[{'host': 'opensearch',
  'port': 9200}]`.
- After: the same print for `build_opensearch(Settings())`. Expected: `0
  False {'timeout': 15.0} [{'host': 'opensearch', 'port': 9200}]`.

#### 3. Tries when OpenSearch is down

- `docker compose stop opensearch`, then `curl -s -w "\nHTTP
  %{http_code}\n" -H "X-Request-ID: probe-0035-before"
  http://127.0.0.1:8000/health` (`probe-0035-after` after).
- From `docker compose logs api`, count the lines with that `request_id`
  and `logger` `opensearch`, and print the `Dependency down` line for it.
- Expected: `503` with `opensearch` down both times. Before: 4
  `opensearch` lines (one try and three retries of the cluster health
  call). After: 1. If the "before" count isn't 4, record it and why.
- Restore: `make up` (it starts OpenSearch and waits for the api), then
  `/health` gives `200`.

### Success Criteria

#### Automated Verification

- [x] Each block ran before and after, with output and `(exit N)` in the
      validation.
- [x] The "after" results are as expected: the startup check passes,
      `/health` is `200`; the running api's client has `max_retries` 0 and
      timeout 15; one `opensearch` line for one `/health` call with
      OpenSearch stopped.
- [x] The stack ends healthy (`make ps`).

#### Manual Verification

- [x] None beyond the recorded commands.

---

## Testing Strategy

### Unit Tests

- The setting: default, from the environment, the four invalid values
  (named in the error).
- The factory: its settings; one try on a `503`, on a refused connection
  and on a timeout, with one `opensearch` log line.
- `create_app`: builds the client with the factory it is given, and
  `build_opensearch` by default.

### Integration Tests

- Every startup run in the suite uses the factory's client, including the
  first start on the fresh test cluster.
- A start without the app's indices, pipelines and auto-create setting,
  then a second start (AC4).

### Manual Testing Steps

- Phase 3's commands.

## Performance Considerations

- Fewer requests on failure: a `502`, `503` or `504` is sent once, not
  four times (0032).
- A hung request now ends at 15 s, not 10 s. At startup the waits' own
  bounds don't change; at request time the slowest create measured is
  3.93 s.

## Migration Notes

- None. A new setting with a default; existing `.env` files keep working.

## References

- Ticket: `meta/tickets/0035-opensearch-request-timeout-and-retry-policy.md`
- Epic: `meta/tickets/0031-step-3-write-flows.md`
- Notes: `meta/notes/2026-12-08-0032-opensearch-write-path-behaviour.md`
  (question 6, "The timeout default: 15 s")
- Review: `meta/reviews/prs/0015-opensearch-connection-and-startup-check-hook-review-1.md`
  (findings 10 and 13)
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 1.3,
  6.1, 6.2, 6.7, 8.3, 8.5)
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Run log: `meta/notes/unattended-run-log.md`
- Code: `app/main.py:39`, `app/bootstrap/runner.py:42-89`,
  `app/services/health.py:38-49`, `tests/unit/test_main.py:19-37`,
  `tests/integration/conftest.py:28-31`
