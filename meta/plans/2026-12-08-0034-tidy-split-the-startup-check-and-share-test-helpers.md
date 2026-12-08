---
date: "2026-12-08T02:40:00+00:00"
type: plan
skill: create-plan
ticket: "0034"
status: complete
---

# 0034: Tidy: Split the Startup Check and Share Test Helpers Implementation Plan

## Overview

A refactor before step 3's code arrives. Behaviour stays the same, apart
from the three changes the ticket asks for:

- **The startup check is split.** `app/bootstrap/checks.py` (541 lines)
  becomes:
  - `context.py`: `StartupContext`;
  - `runner.py`: `Step`, the errors, `run_startup_check`, `poll_until` and
    `request`;
  - `opensearch.py`: `READY_STATUSES`;
  - a `steps/` package with one module per resource, and `STEPS` in
    `steps/__init__.py`, in the order of design 1.2.
  `/health`, the API dependencies and step 3's code import only the
  context, runner, `opensearch.py` and `ollama.py` modules, never a step
  module.
- **`StartupContext.ollama` is required.** Step 7 and the `/health`
  Ollama check lose their `None` branches. The one message that names a
  step by number now names the resource.
- **The tests share one home for fakes and helpers:**
  - `tests/fakes.py` replaces `tests/unit/fakes.py`, with one `tags()`
    helper;
  - `tests/logs.py` holds one log helper;
  - the integration suite gets one `run_steps` and one startup-context
    fixture, plus `tests/integration/helpers.py`;
  - the 0016–0021 test tidies are done.
  The OpenSearch-only integration tests stop running step 7.
- **Compose:** the api's `start_period` goes from `20m` to `40m`. That
  covers the worst-case first start with the default timeouts. Design 8.3
  and the README say how it is derived.

Under CLAUDE.md rule 3, as amended for `/orchestrate`:

- **Phases 1 and 2 are covered by the existing suite.** Phase 1 changes
  only tests and test helpers. Phase 2 is a pure move. In both, `make
  check` and `make test-integration` pass before and after, with the same
  test counts.
- **Phase 3 is tested first.** It covers the required Ollama client and
  the reworded message. The agent writes the failing tests, runs them
  through `make` and keeps the output, all before any change under `app/`
  in that phase.
- **Phase 4 is checked by commands.** `start_period` is configuration with
  no code. The commands run before the change (in Phase 1, before
  anything else) and after it.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-08-0034-tidy-split-the-startup-check-and-share-test-helpers.md`.

## Current State Analysis

- **`app/bootstrap/checks.py`** holds everything:
  - the shared pieces:
    - `StartupCheckError` and `NotReady`;
    - `StartupContext` (`ollama: httpx.AsyncClient | None = None`,
      `embedding_model_id: str | None = None`);
    - `Step`, `retry_delays`, `is_transient`, `poll_until`, `request` and
      `run_startup_check`;
    - the constants `RETRY_DELAY_SECONDS`, `MAX_RETRY_DELAY_SECONDS`,
      `READY_STATUSES` and `ALREADY_EXISTS`;
  - all seven steps and their helpers and constants;
  - `STEPS`.
  It logs as `app.bootstrap.checks`. Two branches exist only because
  `ollama` is optional or the steps are misordered:
  - `ensure_pipeline`: "The {label} needs the embedding model ID, which
    step 3 sets" (`checks.py:374`). It stays, reworded.
  - `ensure_summary_model`: "Step 7 needs the Ollama client, which the
    lifespan creates" (`checks.py:456`). It goes.
- **The resource modules** stay as they are:
  - `indices.py`: the mapping files, `MAPPINGS`, `APP_AUTO_CREATE_FORM`
    and `auto_create_index_value`;
  - `pipelines.py`: the pipeline files;
  - `ollama.py`: `TAGS_PATH`, `PULL_PATH`, `PULL_SUCCESS`,
    `listed_names`, `is_listed` and `describe`;
  - `versioned.py`.
- **Imports from outside `app/bootstrap`:**
  - `app/main.py`: `STEPS`, `StartupContext`, `Step` and
    `run_startup_check`;
  - `app/api/dependencies.py` and `app/api/routes/health.py`:
    `StartupContext`;
  - `app/services/health.py`: `READY_STATUSES`, `NotReady` and
    `StartupContext` from `checks`, and `TAGS_PATH`, `is_listed` and
    `listed_names` from `ollama`. `check_ollama` raises
    `NotReady("no Ollama client")` when `context.ollama is None`.
- **Tests:**
  - `tests/unit/fakes.py` holds `FakeCluster`, its sub-fakes, `Script`,
    `answer`, `HANG`, `FakeOllama` and `tags`. Its users are
    `tests/conftest.py` (`fake_cluster`), `tests/component/test_health.py`
    and four unit modules.
  - Three `tags` helpers:
    - `fakes.tags`: a dict with `name` and `model`;
    - `test_ollama.tags`: a dict with the full `/api/tags` fields;
    - `test_summary_model.tags`: an `httpx.Response`.
    `test_main.py` also builds a tags body inline.
  - **Log helpers:**
    - `records(caplog, level)` in `test_checks.py`;
    - `messages(caplog)` in `unit/test_summary_model.py` and in four
      integration modules (`test_indices`, `test_pipelines`,
      `test_embedding_model`, `test_summary_model`).
    All filter on `record.name == "app.bootstrap.checks"`, and
    `test_startup_check.py` asserts that logger name.
  - **Integration copies:**
    - `run_steps` is copied in `test_indices.py`, `test_pipelines.py`
      (returns the model ID), `test_embedding_model.py` (returns the
      context) and `test_radial_search.py`. Each runs the full `STEPS`,
      step 7 included.
    - `test_client_mapping.py` imports `alias_targets`, `client` and
      `run_steps` from `test_indices.py`.
    - `test_summary_model.py` builds its own contexts.
  - **Every unit `StartupContext` without an Ollama client:** most unit
    tests build `StartupContext(settings, cluster.client)`.
    `unit/test_summary_model.py::test_the_step_needs_the_ollama_client`
    and `unit/test_health.py::test_ollama_is_down_when[no-client]` test
    the `None` branches.
  - **Test counts on `base/after-0028`** (collected, 2026-12-08): unit
    474, component 84, integration 42.
- **`docker-compose.yml`:** `api.healthcheck.start_period: 20m`. Design
  8.3 gives 20 minutes, from the summary pull's 15-minute bound. The 0030
  review found that a first start with the default timeouts can take
  longer.

### Key Discoveries

Probed on 2026-12-08 in WSL Ubuntu with scripts in the session scratchpad
(`s34/`). Nothing in the repo was changed.

- **The mypy check works on a scratch file.** `mypy -c` clashes with
  `files = ["app", "tests"]` in `pyproject.toml` ("May only specify one
  of"). Files named on the command line replace the configured ones,
  though:

  ```
  docker compose run --rm -T -v "$S:/scratch:ro" tools mypy /scratch/no_ollama.py
  ```

  This runs strict mypy with the pydantic plugin on a file that builds
  `StartupContext(Settings(), AsyncOpenSearch())`. Today it gives `Success:
  no issues found in 1 source file` (exit 0).
- **`docker compose config api` prints its dependencies too.**
  `sed -n '/^  api:/,/^  [a-z]/p' | grep -A10 healthcheck` (0030's form)
  shows the api's block alone, ending `start_period: 20m0s`.
- **0017 finding 2 is already done.** 0018 added
  `test_request_fails_on_a_404_unless_missing_ok`. Its `False` case calls
  `request("read it", call)` with the default and expects `HTTP 404`.
  Nothing to add; the PR document lists it here.
- **0016 finding 22's defect is already fixed.** Every fake method now
  calls `fail_if_set`. The "three ways" left are how per-call replies are
  scripted:
  - `FakeCluster.health_script` is a `Script` built in the constructor;
  - `FakeMLCommons.task_replies` holds lists that become `scripts` when
    first read;
  - `FakeMLCommons.model_states` is a list that becomes `model_script`
    and overwrites the stored state on each read.
  0019's `model_states` finding is about the third.
- **The logger name is on every log line** (the `logger` field, design
  6.5). After the split, step lines log as their step module (for example
  `app.bootstrap.steps.indices`), and `Startup check passed` and the retry
  lines log as `app.bootstrap.runner`. Messages and levels don't change.
  The tests' log helper filters on the `app.bootstrap` prefix, so it works
  before and after the split.
- **`time.monotonic` can't be patched globally.** asyncio's loop clock is
  `time.monotonic`, and the pull runs inside `asyncio.timeout`. The
  stepped-clock test replaces the step module's `time` attribute with an
  object whose `monotonic` is the fake clock.
- **The worst-case first start with the default timeouts:**
  - 120 s for cluster health (`OPENSEARCH_STARTUP_TIMEOUT_SECONDS`);
  - three waits of up to 300 s each in step 3
    (`EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`). That is register task,
    deploy task and settle, or settle, deploy task and settle;
  - 900 s for the pull (`SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`).
  That is 1,920 s, or 32 minutes. Between the waits come single requests
  that only opensearch-py's own timeout bounds, plus uvicorn's start and
  the first check interval. `opensearch` and `ollama` are healthy before
  the api container starts (`depends_on: service_healthy`), so their waits
  fall outside the api's `start_period`. 40 minutes gives about 8 minutes
  of margin.

## Desired End State

- **`app/bootstrap/`:**
  - `context.py`: `StartupContext(settings, opensearch, ollama,
    embedding_model_id=None)`, with `ollama` required.
  - `runner.py`:
    - `Step`, `StartupCheckError` and `NotReady`;
    - `RETRY_DELAY_SECONDS`, `MAX_RETRY_DELAY_SECONDS` and
      `ALREADY_EXISTS`;
    - `retry_delays`, `is_transient`, `poll_until`, `request` and
      `run_startup_check`.
  - `opensearch.py`: `READY_STATUSES`.
  - `steps/__init__.py`: `STEPS`, in the order of 1.2.
  - `steps/cluster.py` (steps 1 and 2): `ML_NODE_SETTING`,
    `AUTO_CREATE_SETTING`, `wait_for_cluster_health`,
    `ensure_cluster_setting`, `ensure_ml_node_setting`,
    `auto_create_rewritable`, `ensure_auto_create_setting` and
    `ensure_cluster_settings`.
  - `steps/embedding_model.py` (step 3): `MODEL_FORMAT`,
    `SETTLING_STATES`, `DEPLOYABLE_STATES`, `RUNNING_TASK_STATES`,
    `ensure_embedding_model`, `redeploy_steps`, `removal_steps`,
    `confirm_model`, `wait_for_model`, `wait_for_task`, `register_model`
    and `deploy_model`.
  - `steps/pipelines.py` (steps 4 and 5): `ensure_pipeline`,
    `ensure_ingest_pipeline` and `ensure_search_pipeline`.
  - `steps/indices.py` (step 6): `NO_MIGRATIONS`, `ensure_index` and
    `ensure_indices`.
  - `steps/summary_model.py` (step 7): `PULL_LOG_INTERVAL_SECONDS`,
    `ensure_summary_model`, `ollama_models` and `pull_summary_model`.
  - `checks.py` is gone. The resource modules are unchanged.
- **Imports from outside `app/bootstrap`** go to `context`, `runner`,
  `opensearch` and `ollama`, plus `from app.bootstrap.steps import STEPS`
  in `app/main.py`. No `app.bootstrap.steps.<module>` import outside
  `app/bootstrap` (AC1).
- **`services/health.py`:** `check_ollama` has no `None` branch.
- **Tests:**
  - `tests/fakes.py` (moved, with one `tags()`), `tests/logs.py` (one log
    helper), and a `fake_ollama` fixture in `tests/conftest.py`.
  - The integration suite has `tests/integration/helpers.py` and the
    `startup_context` and `run_steps` fixtures in its conftest.
  - The unit tests of the old `checks.py` are split like the code (Phase
    2).
  - No test module imports from another test module or from `tests/unit/`
    (AC3).
  - Counts: unit 474, component 84, integration 42. That is the same total,
    after two removed and two added unit tests (Testing Strategy).
    Coverage stays at 100% (at least 90%).
- **`docker-compose.yml`:** `start_period: 40m`.
- **Docs:** design 6.1, 6.2 and 8.3, and the README's "Health" section,
  match.
- **Checks:** `make check` and `make test-integration` pass, and Phase 4's
  commands give the results stated.

## What We're NOT Doing

- **No other `StartupContext` change.** `embedding_model_id` stays
  optional, because step 3 sets it. The class keeps its name.
- **None of 0030's other suggestions:**
  - `CHECKS` and `Dependencies` stay defined twice (the run log keeps
    this out);
  - no `HEALTH_PATH` constant;
  - no `Cache-Control`;
  - no `document_problems` boundary tests;
  - no proxy-proof probe.
- **No function-level refactors in the steps.** These stay as they are,
  moved unchanged:
  - `ensure_embedding_model`'s size (0016 finding 16);
  - the throttle helper in `pull_summary_model` (0020);
  - `auto_create_rewritable`'s shape (0019);
  - `poll_until` handling only OpenSearch errors (0016 finding 18);
  - the `client` parameters of `ollama_models` and `pull_summary_model`;
  - every other message.
- **No logger name kept artificially.** Each module keeps
  `logging.getLogger(__name__)`, as the rest of the app does.
- **No change to opensearch-py's timeouts or retries** (0035).
- **No change to `FakeOllama`'s `status`/`body`/`error` attributes**,
  beyond `tags()`.
- **No change to `tests/unit/test_redaction.py`'s sample traceback,** which
  names `app/bootstrap/checks.py`. It is input text for the redaction
  filter, not an import.
- **No integration test for the model-ID pipeline mismatch or the
  `exists_ok` race** (0017 finding 15, 0018). They aren't on the ticket's
  list.
- **No simplify, review or ticket-closing steps** in this plan; the
  orchestrator runs those.

## Implementation Approach

Four phases, so each one is checked against a suite that already passes.

1. **Tests only.** Shared helpers, the tidies, and an Ollama client in
   every test context, against today's code. Green before and after.
2. **The split.** A pure move of `checks.py` into the new modules, with
   the tests' imports and patch targets updated and the unit tests split
   the same way. Green before and after, same counts.
3. **Test first.** The required Ollama client and the reworded message:
   red run, then the code.
4. **Commands.** `start_period`, before and after, and the docs.

### Sketches

`app/bootstrap/context.py`:

```python
@dataclass
class StartupContext:
    settings: Settings
    opensearch: AsyncOpenSearch
    ollama: httpx.AsyncClient
    embedding_model_id: str | None = None
```

`app/bootstrap/steps/__init__.py`:

```python
STEPS: tuple[Step, ...] = (
    wait_for_cluster_health,
    ensure_cluster_settings,
    ensure_embedding_model,
    ensure_ingest_pipeline,
    ensure_search_pipeline,
    ensure_indices,
    ensure_summary_model,
)
```

`app/main.py`:

```python
from app.bootstrap.context import StartupContext
from app.bootstrap.runner import Step, run_startup_check
from app.bootstrap.steps import STEPS
```

`app/services/health.py`:

```python
from app.bootstrap.context import StartupContext
from app.bootstrap.ollama import TAGS_PATH, is_listed, listed_names
from app.bootstrap.opensearch import READY_STATUSES
from app.bootstrap.runner import NotReady
```

`steps/pipelines.py`, the reworded message:

```python
raise StartupCheckError(
    f"The {label} needs the embedding model ID, which the embedding model step sets"
)
```

`tests/logs.py`:

```python
BOOTSTRAP = "app.bootstrap"


def messages(
    caplog: pytest.LogCaptureFixture, level: int | None = None, logger: str = BOOTSTRAP
) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if (record.name == logger or record.name.startswith(f"{logger}."))
        and (level is None or record.levelno == level)
    ]
```

`tests/integration/helpers.py` and conftest:

```python
OPENSEARCH_STEPS = tuple(step for step in STEPS if step is not ensure_summary_model)
MakeContext = Callable[..., StartupContext]
RunSteps = Callable[[], Awaitable[StartupContext]]


@pytest.fixture
def startup_context(opensearch: AsyncOpenSearch, ollama: httpx.AsyncClient) -> MakeContext:
    def build(settings: Settings | None = None) -> StartupContext:
        return StartupContext(settings or Settings(), opensearch, ollama)

    return build


@pytest.fixture
def run_steps(startup_context: MakeContext) -> RunSteps:
    async def run() -> StartupContext:
        context = startup_context()
        await run_startup_check(context, OPENSEARCH_STEPS)
        return context

    return run
```

`docker-compose.yml`, under `api.healthcheck`:

```yaml
      start_period: 40m
```

The sketches fix the behaviour. Names, wording and code may change if the
tests stay as planned.

### Routine decisions

- **Module names:**
  - `context.py` is its own module, not part of the runner. Step 3's
    repositories and services, `/health` and the API dependencies need
    the context only, not the poller.
  - `opensearch.py` sits beside `ollama.py` as the home of OpenSearch API
    knowledge shared outside the steps. Today that is only
    `READY_STATUSES`.
  - The steps live in a `steps/` package, because flat names would clash
    with the resource modules `indices.py` and `pipelines.py`.
  - `STEPS` lives in `steps/__init__.py`. `runner.py` can't hold it,
    because the steps import the runner.
- **Two resources share a module:**
  - steps 1 and 2 both act on the cluster (`steps/cluster.py`);
  - steps 4 and 5 share `ensure_pipeline` (`steps/pipelines.py`).
- **`main.py` imports `STEPS` from the `steps` package.** That is the
  order, not a step's internals. AC1's grep is for
  `app.bootstrap.steps.<module>` outside `app/bootstrap`. `app/main.py`'s
  import is listed in the validation, so the reader can see it is the only
  one.
- **Logger names follow the modules** (Key Discoveries). The JSON
  `logger` field of the startup lines changes; nothing reads it.
- **The reworded message** names the resource and keeps the rest:
  "…which the embedding model step sets". The test that named "step 3"
  becomes `test_the_context_has_no_model_id_until_the_embedding_model_step_sets_it`.
- **The required Ollama client is tested twice:**
  - At runtime, by a unit test: building the context without one raises
    `TypeError` naming `ollama`. The call goes through a name typed `Any`,
    so mypy accepts the test file without a `type: ignore`.
  - By mypy, through Phase 3's command (AC2).
- **The unit tests of the old `checks.py` are split like the code:**
  - `tests/unit/test_runner.py`, `tests/unit/test_context.py`;
  - `tests/unit/steps/__init__.py`;
  - `tests/unit/steps/test_order.py` (`STEPS`), `test_cluster.py`,
    `test_embedding_model.py`, `test_pipelines.py`, `test_indices.py`;
  - `tests/unit/steps/test_summary_model.py`, moved from
    `tests/unit/test_summary_model.py`.
  `test_checks.py` would otherwise be named after a module that no longer
  exists, and every import line changes anyway. `tests/unit/steps/` is a
  package, so its `test_indices.py` and `test_pipelines.py` don't clash
  with the resource tests in `tests/unit/`. The marker hook reads the
  first path part, which is still `unit`.
- **Shared test modules:**
  - `tests/fakes.py`, `tests/logs.py`, and `tests/integration/helpers.py`
    (`OPENSEARCH_STEPS`, `MakeContext`, `RunSteps`, `alias_targets`,
    `client`);
  - a `fake_ollama` fixture in `tests/conftest.py`: a `FakeOllama` listing
    the default `SUMMARY_MODEL`, whose client is closed after the test.
    It serves every unit test that builds a context, and the
    unit and component `/health` tests' own `ollama` fixtures.
  `tests/component/conftest.py`'s `Lines` stays where it is. A conftest is
  not a test module.
- **One `tags(*names)`** in `tests/fakes.py` returns the full `/api/tags`
  body: `name`, `model`, `modified_at`, `size`, `digest` and `details`, as
  `test_ollama.py` has it. It is used as follows:
  - `FakeOllama` dumps it;
  - `unit/steps/test_summary_model.py` sends it with
    `httpx.Response(200, json=tags(...))`;
  - `test_main.py`'s inline body becomes `tags(settings.summary_model)`.
- **The OpenSearch-only integration tests run every step but step 7**
  (`OPENSEARCH_STEPS`), as the 0020 review asked. That covers
  `test_indices`, `test_pipelines`, `test_embedding_model`,
  `test_radial_search` and `test_client_mapping`. The full order still
  runs in `test_startup_check.py` and `test_health.py` through
  `create_app`. That is where 0016's "the app's real order" point now
  holds.
- **The fakes' per-call replies are scripted one way.** Tests assign a
  `Script`:
  - `cluster.health_script = Script([...])`, as the `/health` tests do
    already;
  - `cluster.ml.task_scripts[task_type] = Script([...])`, replacing
    `task_replies` and its lazy `scripts`;
  - `cluster.ml.model_script = Script([...], repeat_last=False)`,
    replacing `model_states`.
  `errors[method]` stays for "every call fails". A scripted model state
  now only overrides that read: it no longer overwrites the stored state.
  With `repeat_last=False`, the script falls back to the stored state
  once its replies run out (0019's suggestion). So a test lists only the
  reads it cares about: the deploy task's completion sets `DEPLOYED`, and
  the next read after the script sees it. Tests that need a state forever
  (never settles) keep the default `repeat_last=True`.
- **The two timeouts get different values in the unit tests** (0016
  finding 9): `opensearch_startup_timeout_seconds=0.2` and
  `embedding_model_deploy_timeout_seconds=0.3`. Every model or task
  timeout assertion matches `0\.3 s`, which shows each wait reads its own
  setting.
- **`start_period: 40m`** (Key Discoveries). The README says: raise it if
  you raise the timeouts.

## Phase 1: Shared test helpers and the test tidies (tests only)

### Overview

Before anything else, record the baseline and Phase 4's "before"
commands. Then change only files under `tests/`. Today's code must still
pass everything: these tests tighten checks of behaviour that exists. No
file under `app/` changes in this phase.

### Changes Required

#### 1. Baseline (validation, "Before")

- `git status --porcelain` is empty, and the branch is
  `ticket/0034-tidy-split-the-startup-check-and-share-test-helpers`.
- The test counts: `docker compose run --rm -T tools pytest -m <suite>
  --collect-only -q | tail -1` for `unit`, `component` and `integration`
  gives 474, 84 and 42.
- `make check` (with coverage) and `make test-integration` pass.
- Phase 3's mypy command and Phase 4's commands, "before".

#### 2. `tests/fakes.py` (moved from `tests/unit/fakes.py`)

- `git mv tests/unit/fakes.py tests/fakes.py`. Every `from
  tests.unit.fakes` becomes `from tests.fakes`: `tests/conftest.py`,
  `tests/component/test_health.py`, `unit/test_checks.py`,
  `unit/test_health.py`, `unit/test_main.py` and
  `unit/test_summary_model.py`.
- `tags(*names)` returns the full body, as in Routine decisions.
  `test_ollama.py`'s and `test_summary_model.py`'s own `tags` go, and so
  does `test_main.py`'s inline body.
- `FakeMLCommons`:
  - `task_replies` and `scripts` become `task_scripts: dict[str, Script]`.
    A task type without a script answers `COMPLETED`.
  - `model_states` becomes `model_script: Script | None`. A scripted read
    no longer writes the stored state.
- `Script(replies, *, repeat_last=True)`. With `repeat_last=False`, `next`
  gives a sentinel once the replies run out, and `get_model` then reads
  the stored state.

#### 3. `tests/conftest.py`

- It imports from `tests.fakes`.
- New `fake_ollama` fixture (Routine decisions).

#### 4. `tests/logs.py` (new)

- `BOOTSTRAP` and `messages(caplog, level=None, logger=BOOTSTRAP)`, as
  sketched.
- They replace `records` in `test_checks.py`, `messages` in
  `unit/test_summary_model.py`, and the four integration `messages`.
- The `logs` fixtures and the `caplog.set_level` calls take `BOOTSTRAP`
  in place of `"app.bootstrap.checks"`. `test_checks.py`'s `delays`
  filters through the same prefix.

#### 5. Unit tests (on today's module paths)

- **An Ollama client in every context.** Each `StartupContext(...)` in
  `test_checks.py` gets `fake_ollama.client` (through a local fixture or
  helper). `unit/test_health.py` and `component/test_health.py` build
  their `ollama` fixture from `fake_ollama`.
- **0016 finding 9:** `short_timeout` uses 0.2 and 0.3. Every model or
  task timeout `match` changes to `0\.3 s`.
- **0016 round 2, finding 8:**
  `test_a_model_that_never_settles_stops_startup_after_the_timeout`
  matches `rf"{FOUND_ID} did not finish registering or deploying within
  0\.3 s"` and asserts it took less than 1 s.
- **0016 finding 22 and 0019's `model_states`:** the tests move to the
  scripting of item 2. The fallback is shown by
  `test_a_deployed_task_is_followed_by_a_wait_until_the_model_reads_deployed`,
  which scripts `["DEPLOYING", "DEPLOYING"]` with `repeat_last=False` and
  no trailing `DEPLOYED`. It still asserts three reads and the
  `is deployed` line.
- **0017 finding 10:** `PIPELINE_CASES`' `kind` becomes `fake_attribute`,
  and `OTHER_KIND` and `pipelines()` follow.
- **0018, `find_mappings`:**
  `test_find_mappings_reads_name_and_version_from_each_file_name` gets
  more names that must be skipped. Beside `notes.txt`, it adds
  `Documents.v1.json`, `documents.v0.json`, `documents.v01.json`,
  `documents.json`, `documents.v1.json.bak`, `documents_v1.json` and
  `documents.v1.yaml`. The result stays the two matching mappings.
- **0019, `DEPLOY_FAILED` after deploy:**
  `test_a_model_left_in_another_state_after_its_deploy_task_stops_startup`
  matches `rf"{FOUND_ID} is DEPLOY_FAILED after its deploy task completed"`.
- **0020, the throttle:** new
  `test_pull_progress_is_logged_every_interval_on_a_stepped_clock` in
  `unit/test_summary_model.py`:
  - `PULL_LOG_INTERVAL_SECONDS` is 10. The module's `time` is replaced
    with an object whose `monotonic` advances 4 s per call.
  - The pull streams the manifest line, then eight progress lines of one
    layer, then `success`.
  - It asserts exactly which progress lines are logged. That is the first
    of the layer (a new status), then one at least 10 s after the last
    logged line each time. This pins both the interval and the reset of
    `logged_at`.

#### 6. Integration tests

- **`tests/integration/helpers.py`** (new): `OPENSEARCH_STEPS`,
  `MakeContext`, `RunSteps`, and `alias_targets` and `client`, moved from
  `test_indices.py`.
- **`tests/integration/conftest.py`:** the `startup_context` and
  `run_steps` fixtures, as sketched.
- **The `run_steps` copies go.** In `test_indices.py`,
  `test_pipelines.py`, `test_embedding_model.py` and
  `test_radial_search.py`, the tests take the `run_steps` fixture.
  `test_pipelines.py` reads the model ID from the returned context.
- **`test_client_mapping.py`** takes `run_steps` and imports
  `alias_targets` and `client` from `tests.integration.helpers`.
- **`test_summary_model.py`** uses
  `startup_context(Settings(summary_model=...))`.
- **0018, the stray write:**
  `test_an_empty_cluster_gets_the_auto_create_setting_and_a_stray_write_is_rejected`
  no longer deletes `documents-v1`. It writes to `documents-v999`, a name
  the setting denies, and asserts a `404` naming
  `action.auto_create_index`, and that `documents-v999` doesn't exist.
- **0018, the setting's name:** `test_indices.py`'s `AUTO_CREATE` literal
  is replaced by the app's `AUTO_CREATE_SETTING`, which the conftest
  already uses. `ML_NODE_SETTING` is imported the same way.
- **0020, the teardown:** `without_the_tiny_model` copies the model back
  only if `TINY_MODEL` is listed.
- **0021, the alias guard:** `test_radial_search.py` uses
  `alias_targets`.

### Success Criteria

#### Automated Verification

- [x] `git status --porcelain app/` is empty at the end of the phase.
- [x] `make check` passes, coverage 100% (at least 90%).
- [x] `make test-integration` passes.
- [x] The counts are unit 475 (474 plus the stepped-clock test), component
      84 and integration 42.
- [x] `grep -rn "tests.unit.fakes\|from tests.integration.test_" tests`
      finds nothing. (Run with `--include=*.py`: the first run matched
      stale `__pycache__` bytecode; see validation, Phase 1.)

---

## Phase 2: Split `checks.py` (a pure move)

### Overview

Move the code into the modules of Desired End State without changing it,
and point the imports and the tests at the new modules. The suite from
Phase 1 passes before and after, with the same counts.

### Changes Required

#### 1. `app/bootstrap/`

- New `context.py`, `runner.py`, `opensearch.py`, `steps/__init__.py`
  and `steps/{cluster,embedding_model,pipelines,indices,summary_model}.py`.
  Each function, constant and message moves unchanged.
- `checks.py` is deleted.
- Each module has its own `logger = logging.getLogger(__name__)` where it
  logs.

#### 2. Importers

- `app/main.py`, `app/api/dependencies.py`, `app/api/routes/health.py`
  and `app/services/health.py` import as sketched.

#### 3. Tests

- **The new files.** `test_checks.py` is split into the files listed in
  Routine decisions. `unit/test_summary_model.py` moves to
  `unit/steps/test_summary_model.py` (`git mv`). No test is changed,
  apart from its imports and patch targets.
- **Patch targets:**
  - `short_delays` patches `runner.RETRY_DELAY_SECONDS` and
    `runner.MAX_RETRY_DELAY_SECONDS`;
  - the throttle tests patch `steps.summary_model`;
  - `test_main.py` patches `main.AsyncOpenSearch`, unchanged.
- **Imports:**
  - `tests/fakes.py` imports `ML_NODE_SETTING` from `steps.cluster`;
  - `tests/integration/conftest.py` imports `AUTO_CREATE_SETTING` from
    `steps.cluster`;
  - `tests/integration/helpers.py` imports `STEPS`, `run_startup_check`
    and `ensure_summary_model` from their new homes.
- **`test_startup_check.py`** asserts `("app.bootstrap.runner",
  logging.INFO, "Startup check passed")`, with `caplog.set_level` on
  `BOOTSTRAP`.

#### 4. Docs

- **Design 6.1:** the `bootstrap/` tree:
  - `context.py`: the startup context, kept on the app for request
    handlers and step 3's code;
  - `runner.py`: runs the steps in order; the polling and request
    helpers and the errors;
  - `opensearch.py`: the cluster statuses that count as ready;
  - `steps/`: one module per resource of 1.2, with `STEPS` in its
    `__init__.py`;
  - the resource modules as now.
  The `tests/` line adds `fakes.py, logs.py: shared fakes and the log
  helper`.
- **Design 6.2:** one sentence. Code outside `app/bootstrap` imports
  `context`, `runner`, `opensearch` and `ollama`, never a step module;
  `main.py` imports `STEPS`.

### Success Criteria

#### Automated Verification

- [x] `test -e app/bootstrap/checks.py` fails, and `grep -rn
      "bootstrap.checks\|bootstrap import checks" app tests` finds only
      `tests/unit/test_redaction.py`'s sample text.
- [x] `grep -rnE "app\.bootstrap\.steps\.[a-z_]+" app --include=*.py |
      grep -v "^app/bootstrap/"` finds nothing. `grep -rn "app.bootstrap"
      app --include=*.py | grep -v "^app/bootstrap/"` lists only
      `context`, `runner`, `opensearch`, `ollama` and `main.py`'s `steps
      import STEPS`. (AC1)
- [x] `make check` passes, coverage 100%.
- [x] `make test-integration` passes.
- [x] The counts are the same as at the end of Phase 1.

---

## Phase 3: The required Ollama client and the reworded message (test first)

### Overview

Write the failing tests and run them through `make` before any change
under `app/` in this phase. The work is uncommitted and Phase 2's new
modules are untracked, so `git diff` can't show this. Instead, the
validation records `sha256sum` of every file under `app/` just before
the red run and again after the code change. Only the four Phase 3 files
differ. Then change the code.

### Changes Required

#### 1. Tests (red)

- **`tests/unit/test_context.py`:**
  - New `test_the_context_needs_an_ollama_client`: building a
    `StartupContext` from settings and an OpenSearch client alone raises
    `TypeError` naming `ollama`.
  - `test_the_context_has_no_model_id_until_step_3_sets_it` is renamed
    `…_until_the_embedding_model_step_sets_it`.
- **`tests/unit/steps/test_pipelines.py`:**
  `test_a_pipeline_step_without_the_model_id_stops_startup` matches
  `"which the embedding model step sets"`, not `"step 3"`.
- **Removed:**
  - `unit/steps/test_summary_model.py::test_the_step_needs_the_ollama_client`;
  - the `no-client` case of `unit/test_health.py::test_ollama_is_down_when`,
    with its `no_ollama_client` change.
- **`test_main.py`:** the `assert context.ollama is not None` lines go.

#### 2. Code (green)

- **`context.py`:** `ollama: httpx.AsyncClient` with no default, before
  `embedding_model_id`.
- **`steps/summary_model.py`:** `ensure_summary_model` takes `client =
  context.ollama` with no `None` check.
- **`services/health.py`:** `check_ollama` loses its `None` check.
- **`steps/pipelines.py`:** the reworded message.

### Success Criteria

#### Automated Verification

- [x] **Red run** (validation, Phase 3; `test_main.py`'s asserts were
      removed with the green code, not the red tests, so that
      `make typecheck` passes; see the deviation there):
  - `make test-unit`: exactly
    `test_the_context_needs_an_ollama_client` and the two
    `test_a_pipeline_step_without_the_model_id_stops_startup` cases fail;
    every other unit test passes.
  - `make typecheck` and `make lint` pass.
  - `make test-component` passes.
- [x] **The mypy command, "after":** the scratch file built from
      `app.bootstrap.context` gives `Missing positional argument
      "ollama"` (exit 1). "Before" (Phase 1) it gave `Success` (exit 0)
      with `app.bootstrap.checks`. (AC2)
- [x] `grep -rn "is None" app/bootstrap/steps/summary_model.py
      app/services/health.py` shows no `ollama` check.
- [x] `make check` passes, coverage 100%.
- [x] `make test-integration` passes.
- [x] The counts are unit 474 (475 − 2 + 1), component 84, integration 42.
      (AC4)

---

## Phase 4: `start_period` and its documentation (checked by commands)

### Overview

Each block is one WSL script, run from `/mnt/f/Nevis - Backend Home
Assignment` with `pipefail` and stderr merged, using `MSYS_NO_PATHCONV=1
wsl -d Ubuntu -- bash <script>`. The scripts live in the session
scratchpad. The WSL VM stops after about 60 s idle, so each block that
needs the stack starts with `make up`. No command reads or prints `.env`.
Each command runs **before** (Phase 1, item 1) and **after** this phase.

### Changes Required

#### 1. `docker-compose.yml`

`start_period: 40m`.

#### 2. Design 8.3

The api check's `start_period` sentence becomes 40 minutes, with the
derivation:

- 120 s for cluster health;
- up to three 300 s waits for the embedding model;
- the 900 s pull;
- 32 minutes in all, plus margin for the requests between the waits and
  the api's own start.

`opensearch` and `ollama` are healthy before the api starts, so their
waits don't count. If the timeouts are raised, `start_period` must be
raised with them.

#### 3. `README.md`, "Health"

The paragraph on the compose health check gets two sentences. The check
allows the api 40 minutes to start, the worst case of the default
timeouts (`OPENSEARCH_STARTUP_TIMEOUT_SECONDS`, three waits of
`EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`, and
`SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`). Whoever raises those raises
`start_period` in `docker-compose.yml` too. A normal first start takes a
few minutes, and the api is healthy at the first passing check.

### Commands

1. **The compose file:** `docker compose config api | sed -n '/^  api:/,/^
   [a-z]/p' | grep -A10 healthcheck`. Before: `start_period: 20m0s`.
   After: `start_period: 40m0s`, with the rest of the block unchanged.
   (AC5)
2. **The stack still comes up healthy:** `make up`, then `make ps`. Before
   and after, the api is `(healthy)`, and `docker compose logs
   --no-log-prefix api | grep -c 'Startup check passed'` is at least 1.
   After, the `Startup check passed` line's `logger` is
   `app.bootstrap.runner`, read from that log line.
3. **The mypy command** (Phase 3) is recorded with this phase's commands,
   before and after.

### Success Criteria

#### Automated Verification

- [x] Each command above is recorded, before and after, with its output
      and `(exit N)`, in the validation file, and gives the results
      stated. Any deviation is written up there and pointed to from this
      box.
- [x] `make check` and `make test-integration` pass after the docs change.
      (AC6)

#### Manual Verification

- None: every check is a recorded command or test.

---

## Testing Strategy

### Unit Tests

- Every existing test of the startup steps, runner, health checks and
  lifespan, moved with the code and run on an Ollama client.
- Tightened:
  - the timeouts are told apart;
  - the never-settles test matches the timeout message;
  - the post-deploy state test matches the post-deploy error;
  - `find_mappings` skips seven more misnamed files;
  - the model script falls back to the stored state.
- Added: the stepped-clock throttle test (Phase 1) and the required Ollama
  client (Phase 3).
- Removed with their branches: the step 7 "needs the Ollama client" test
  and `/health`'s `no-client` case.

### Component Tests

- Unchanged, apart from imports and the shared `fake_ollama`.

### Integration Tests

- The same 42 tests. The OpenSearch-only ones run every step but step 7.
  The stray-write test no longer deletes an index. The pull fixture's
  teardown no longer fails after a failed test.

### Acceptance criteria → checks

| Acceptance criterion | Checks |
|---|---|
| AC1: no module outside `app/bootstrap` imports from a step module (`grep`) | Phase 2's greps, recorded in the validation |
| AC2: `StartupContext` can't be built without an Ollama client (mypy) | Phase 3's mypy command, before and after; `test_context.py::test_the_context_needs_an_ollama_client` |
| AC3: no test module imports from another test module or from `tests/unit/` outside the unit suite | Phase 1's grep, repeated at the end: `grep -rnE "from tests\.(unit\|component\|integration)\.test_\|from tests\.unit" tests` finds nothing |
| AC4: test counts unchanged apart from the tidies, coverage at least 90% | Counts at baseline and after each phase; `make check` |
| AC5: `docker compose config` shows the new `start_period`, before and after | Phase 4, command 1 |
| AC6: `make check` and `make test-integration` pass | Every phase's success criteria |
| Requirement: messages name the resource, not the step number | Phase 3's pipeline test |
| Requirement: `check_ollama` and step 7 lose their `None` branches | Phase 3's grep and removed tests |
| Requirement: one `tags()`, one log helper, one `run_steps` / context fixture | Phase 1, items 2, 4 and 6 |
| Requirement: OpenSearch-only tests don't need step 7 | `OPENSEARCH_STEPS` in `tests/integration/helpers.py` |
| Requirement: README and design 6.1 match | Phase 2 item 4, Phase 4 items 2 and 3 |

## Performance Considerations

- The OpenSearch-only integration tests no longer call Ollama's
  `/api/tags`. Saves a few milliseconds per test.
- A longer `start_period` doesn't slow a normal start. The api is healthy
  at its first passing check.

## Migration Notes

- No data or configuration migration. An existing `.env` is unaffected.
- The `logger` field of the startup log lines changes from
  `app.bootstrap.checks` to the step and runner modules.
- Rollback: revert the commits. There is no state.

## References

- Ticket: `meta/tickets/0034-tidy-split-the-startup-check-and-share-test-helpers.md`
- Epic: `meta/tickets/0031-step-3-write-flows.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2,
  6.1, 6.2, 6.5, 8.3, open questions: build order)
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- PR documents and reviews:
  - `meta/prs/0016-cluster-settings-and-embedding-model.md` (findings 9,
    16, 17, 20, 22; round 2, finding 8);
  - `meta/prs/0017-ingest-and-search-pipelines.md` (findings 2, 10, 12);
  - `meta/prs/0018-index-bootstrap-with-aliases-documents-and-client-emails.md`;
  - `meta/prs/0019-client-mapping-and-analyzers.md`;
  - `meta/prs/0020-ollama-summary-model-check.md` (and its simplify
    follow-ups);
  - `meta/prs/0021-radial-search-integration-test.md`;
  - `meta/prs/0030-health-endpoint-and-api-health-check.md` and
    `meta/reviews/prs/0030-health-endpoint-and-api-health-check-review-1.md`.
- Earlier plans: `meta/plans/2026-12-07-0030-health-endpoint-and-api-health-check.md`
  (Phase 3 command form, red-run conventions)
- Notes: `meta/notes/unattended-run-log.md`
- Code:
  - `app/bootstrap/checks.py`, `app/bootstrap/ollama.py`, `app/main.py`,
    `app/api/dependencies.py`, `app/api/routes/health.py`,
    `app/services/health.py`, `docker-compose.yml`;
  - `tests/unit/fakes.py`, `tests/conftest.py`,
    `tests/integration/conftest.py`;
  - `tests/unit/test_checks.py`, `tests/unit/test_summary_model.py`,
    `tests/unit/test_ollama.py`, `tests/unit/test_health.py`,
    `tests/unit/test_main.py`, `tests/component/test_health.py`;
  - `tests/integration/test_*.py`.
