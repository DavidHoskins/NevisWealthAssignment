---
date: "2026-12-07T17:00:00+00:00"
type: plan
skill: create-plan
ticket: "0020"
status: complete
---

# 0020: Ollama Summary Model Check Implementation Plan

## Overview

Add startup step 7 (design 1.2, row 7). The api checks that Ollama has
`SUMMARY_MODEL` in `GET /api/tags`. If the model is missing, the api pulls
it with `POST /api/pull`, logging the progress, within
`SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`, then checks the list again. An
unreachable Ollama, a refused or failed pull, or a timeout stops startup at
once with a clear error, with no retry. The lifespan creates an
`httpx.AsyncClient` for `OLLAMA_URL` next to the OpenSearch client and
closes both on shutdown.

Integration runs keep Ollama's models in a test-only external volume,
`nevis-test-ollama-models`. `make test-integration` creates it if it's
missing, and `down -v` keeps it, so the summary model (986 MB) is
downloaded on the first run only. The dev volume `nevis_ollama-models`
isn't touched.

Under CLAUDE.md rule 3 (as amended for `/orchestrate`):

- **Phase 1 is tested first.** The agent writes the failing unit and
  integration tests and runs them through `make` before any change under
  `app/`, `Makefile` or `docker-compose.test.yml`, keeping the output. It
  also runs Phase 3's "before" commands.
- **Phase 2** is the code, the test volume and the documentation, worked on
  until `make check` and `make test-integration` pass.
- **Phase 3 is checked by commands** (the test volume is configuration with
  no code to test):
  - a second `make test-integration` downloads nothing, and the test volume
    survives the teardown;
  - the dev volume is unchanged by the runs;
  - `make up` reuses the model 0009 left in the dev stack, with no pull.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-07-0020-ollama-summary-model-check.md`.

## Current State Analysis

- **`app/bootstrap/checks.py`** (about 440 lines) holds the framework and
  steps 1–6:
  - `StartupContext(settings, opensearch, embedding_model_id=None)`, a
    mutable dataclass. 0015 planned that 0020 adds the Ollama client to it;
    its round 1 review advised `X | None = None` fields so the existing
    `StartupContext(settings, opensearch)` calls keep working.
  - `poll_until` and `request` know only opensearch-py's `TransportError`
    and say "OpenSearch" in their messages (0016 review comment 18: change
    it when 0020 polls Ollama).
  - `STEPS` lists steps 1–6; `run_startup_check` runs them in order.
  - `ensure_pipeline` raises `StartupCheckError` when the model ID that
    step 3 sets is `None`: the precedent for a step that needs a context
    field.
- **Module split:** 0016 review comment 17 and 0018's "`checks.py` grows
  with each step" asked to split per resource "when the next step
  arrives". 0017 kept the steps in `checks.py` and moved the resource
  knowledge into pure sibling modules (`pipelines.py`, `indices.py`),
  because a step module that imports `StartupContext` from `checks.py`
  while `checks.py` imports it for `STEPS` is an import cycle.
- **`app/main.py`:** the lifespan opens `AsyncOpenSearch` with `async with`
  and runs `run_startup_check(StartupContext(settings, opensearch), steps)`.
- **`app/config.py`:** `ollama_url` (`http://ollama:11434`, validated, no
  trailing `/`), `summary_model` (`qwen2.5:1.5b`) and
  `summary_model_pull_timeout_seconds` (900) exist since 0014 and are in
  `.env.example`. Nothing reads them yet.
- **`pyproject.toml`:** `httpx~=0.29.0` is a runtime dependency and
  `respx~=0.23.1` a dev dependency, both in `uv.lock`. Nothing to add.
  `respx` isn't used by any test yet.
- **`docker-compose.yml`:** `ollama` (0.40.19, pinned by digest) mounts the
  named volume `ollama-models` at `/root/.ollama`; `api` starts after
  `ollama` is healthy (`ollama list`).
- **`docker-compose.test.yml`:** puts `tools` on both networks with the
  service URLs, and removes the published ports of `opensearch` and
  `ollama`. The test project therefore mounts `nevis-test_ollama-models`,
  which `down -v` deletes after every run.
- **`Makefile` `test-integration`:** `$(TEST_COMPOSE) up -d --wait
  opensearch ollama && $(TEST_COMPOSE) run --rm tools pytest -m
  integration; status=$$?; $(TEST_COMPOSE) down -v; exit $$status`.
- **Integration tests:** `test_embedding_model.py`, `test_pipelines.py` and
  `test_indices.py` each build `StartupContext(Settings(), opensearch)` in
  a `run_steps` helper and run the full `STEPS` (on purpose, 0016 comment
  20); `test_client_mapping.py` imports `run_steps` from `test_indices.py`.
  `test_startup_check.py` goes through `create_app`. `test_stack.py`
  already checks that `/api/tags` answers. The conftest has an
  `ollama_url` fixture.
- **Unit tests:** `test_main.py` replaces `main.AsyncOpenSearch` with the
  fake cluster's client; `test_create_app_runs_the_default_steps` runs the
  real `STEPS`. `test_checks.py::test_the_steps_follow_the_design_order`
  pins `STEPS`.
- **Dev stack (`nevis`),** checked 2026-12-07 during the probes: `ollama
  list` shows `qwen2.5:1.5b  65ec06548149  986 MB  24 hours ago`; the
  volume `nevis_ollama-models` was created 2026-12-06T15:07:18Z; the hash
  of its file listing (`find /root/.ollama -printf "%p %s %T@\n" | sort |
  sha256sum`) was `128e7a28…1c16` before and after both probes.

### Key Discoveries

Probed on 2026-12-07 on a throwaway compose project, `nevis-probe20`
(`docker-compose.yml`, `docker-compose.test.yml` and a scratch override
mounting an external volume `nevis-probe20-ollama-models`, Ollama only),
with httpx from the `tools` image. The project was removed with `down -v`
and the volume with `docker volume rm`. Script and output in the session
scratchpad (`s20/probe.py`, `s20/probe1.sh`, `s20/probe2.sh`,
`s20/probe1.out`, `s20/probe2.out`).

- **`GET /api/tags`** answers `{"models": [...]}`, `{"models": []}` when
  empty. Each entry has `name` and `model` (equal, e.g. `qwen2.5:1.5b`),
  `modified_at`, `size`, `digest` and `details`. A model pulled without a
  tag is listed as `<name>:latest` (`all-minilm` → `all-minilm:latest`).
- **`POST /api/pull {"model": …}`** streams `application/x-ndjson`, one
  JSON object per line:
  - `{"status":"pulling manifest"}`;
  - per layer, many `{"status":"pulling 183715c43589","digest":"sha256:…","total":986048512,"completed":…}`
    (`completed` missing on the first lines of a layer);
  - `{"status":"verifying sha256 digest"}`, `{"status":"writing manifest"}`,
    sometimes `{"status":"removing unused layers"}`, then
    `{"status":"success"}`.
- **Failures:**
  - a name the registry doesn't have (`nevis-does-not-exist-xyz`,
    `qwen2.5:99b`) answers **HTTP 200**, then `{"status":"pulling
    manifest"}` and `{"error":"pull model manifest: file does not exist"}`,
    and the stream ends. The error is in the stream, not the status;
  - an invalid name (`Bad Name!!`) or no name answers **HTTP 400**
    `application/json` `{"error":"invalid model name"}`;
  - with `"stream": false`, a missing name answers HTTP 500 with the same
    error (not used);
  - an unknown host raises `httpx.ConnectError` (`Name or service not
    known`);
  - a pull cut off by the client (read timeout) leaves nothing listed.
- **Timing:** `qwen2.5:1.5b` pulled in **89.7 s** (1430 lines, the longest
  gap between lines 2.24 s). `all-minilm:22m` (46 MB) pulled in about
  6.7 s (87 lines, longest gap 1.13 s). httpx's default 5 s read timeout
  is close to these gaps, so the pull request gets no httpx timeout of its
  own and is bounded by `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS` as a whole.
- **Pulling a model whose blobs are already present downloads nothing.**
  After `POST /api/copy` of `all-minilm:22m` to `nevis-pin` and `DELETE
  /api/delete` of `all-minilm:22m`, pulling it again took 0.6 s (8 lines,
  each layer `completed == total` at once). The same holds for
  `qwen2.5:1.5b-instruct`, which has the same digest as `qwen2.5:1.5b`
  (0.6–0.7 s). Blob files kept their modification times. Deleting the last
  name for some blobs removes them. `DELETE /api/delete` of an unknown
  name answers 404.
- **The external volume:**
  - `up` with the volume missing fails (`external volume
    "nevis-probe20-ollama-models" not found`, exit 1);
  - `docker volume create` of an existing volume prints its name and exits
    0, so the Makefile can call it every run;
  - `docker compose config` shows the override replacing the base mount
    (`volumes: !override`), and no `nevis-probe20_ollama-models` volume was
    created;
  - `down -v` removed the project and kept the external volume.
- **The dev volume was untouched** by both probes (same listing hash before
  and after).

## Desired End State

- `app/bootstrap/ollama.py` (new, pure) knows Ollama's API: the paths, the
  model names in a `/api/tags` answer, whether a configured name is listed
  (a name without a tag matches `:latest`), and a one-line description of a
  pull progress line.
- `app/bootstrap/checks.py` has step 7, `ensure_summary_model`, last in
  `STEPS`; `StartupContext` has `ollama: httpx.AsyncClient | None = None`.
- `app/main.py` creates the Ollama client in the lifespan and closes it on
  shutdown and on a failed check.
- `docker-compose.test.yml` mounts the external volume
  `nevis-test-ollama-models` for `ollama`; `make test-integration` creates
  it first.
- README, Makefile help and design describe step 7 and the test volume,
  including how to remove it.
- `make check` (100% coverage today, at least 90%) and `make
  test-integration` pass; a second integration run downloads nothing; the
  dev stack starts with `Found summary model qwen2.5:1.5b in Ollama`.

## What We're NOT Doing

- **Summaries (3.3):** `POST /api/generate`, the `Summarizer` protocol,
  `app/summarizer/`, the `SUMMARY_*` generation settings, and request-time
  `503`/`502`/`504` handling.
- **Exposing the Ollama client to routes** (0015 review comment 22). The
  lifespan still yields nothing; the summaries step decides that.
- **Retrying Ollama** at startup. Row 7 says unreachable fails at once;
  compose starts the api only after `ollama` is healthy.
- **Generalising `poll_until` and `request` to httpx** (0016 comment 18).
  Step 7 makes one list call and one streamed pull, so it has no polling
  loop; its errors are wrapped in place.
- **Moving steps 1–6 out of `checks.py`.** Step 7 follows 0017's pattern
  (pure resource module, step in `checks.py`); a framework/steps split is
  a separate refactor.
- **Checking the model's digest or size.** The name is the contract, as in
  row 7.
- **Lines that aren't JSON in the pull stream.** Not seen in the probes;
  the `json` error would stop startup with a traceback.
- **A `make` target to remove the test volume** or prune old models from
  it. The README gives `docker volume rm nevis-test-ollama-models`.
- **An `api` health check, `/health`, readiness** (epic out of scope).

## Implementation Approach

### Step 7

`app/bootstrap/ollama.py` (pure, no imports from `checks.py`, like
`pipelines.py`):

```python
from typing import Any

TAGS_PATH = "/api/tags"
PULL_PATH = "/api/pull"
PULL_SUCCESS = "success"
MEGABYTE = 1_000_000


def listed_names(tags: dict[str, Any]) -> set[str]:
    return {str(model["name"]) for model in tags.get("models", [])}


def is_listed(model: str, names: set[str]) -> bool:
    untagged = ":" not in model.rpartition("/")[2]
    return model in names or (untagged and f"{model}:latest" in names)


def describe(progress: dict[str, Any]) -> str:
    status = str(progress.get("status", ""))
    total, completed = progress.get("total"), progress.get("completed")
    if not total or completed is None:
        return status
    return f"{status}: {completed / MEGABYTE:.0f} of {total / MEGABYTE:.0f} MB ({completed / total:.0%})"
```

`app/bootstrap/checks.py`:

```python
PULL_LOG_INTERVAL_SECONDS = 10.0


@dataclass
class StartupContext:
    settings: Settings
    opensearch: AsyncOpenSearch
    ollama: httpx.AsyncClient | None = None
    embedding_model_id: str | None = None


async def ensure_summary_model(context: StartupContext) -> None:
    client = context.ollama
    if client is None:
        raise StartupCheckError("Step 7 needs the Ollama client, which the lifespan creates")
    model = context.settings.summary_model
    if is_listed(model, await ollama_models(context, client)):
        logger.info("Found summary model %s in Ollama", model)
        return
    await pull_summary_model(context, client, model)
    if not is_listed(model, await ollama_models(context, client)):
        raise StartupCheckError(
            f"Ollama reported pulling {model} but doesn't list it. Check SUMMARY_MODEL."
        )
    logger.info("Pulled summary model %s", model)


async def ollama_models(context: StartupContext, client: httpx.AsyncClient) -> set[str]:
    try:
        response = await client.get(TAGS_PATH)
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise StartupCheckError(
            f"Ollama at {context.settings.ollama_url} failed to list its models: "
            f"{type(error).__name__}: {error}"
        ) from error
    return listed_names(response.json())


async def pull_summary_model(
    context: StartupContext, client: httpx.AsyncClient, model: str
) -> None:
    within = context.settings.summary_model_pull_timeout_seconds
    logger.info("Pulling summary model %s into Ollama (up to %s s)", model, within)
    last = "no response"
    try:
        async with (
            asyncio.timeout(within),
            client.stream("POST", PULL_PATH, json={"model": model}, timeout=None) as response,
        ):
            if response.is_error:
                await response.aread()
                raise StartupCheckError(
                    f"Ollama refused to pull {model}: HTTP {response.status_code}: "
                    f"{response.text}. Check SUMMARY_MODEL."
                )
            status, logged_at = None, time.monotonic()
            async for line in response.aiter_lines():
                if not line:
                    continue
                progress = json.loads(line)
                if "error" in progress:
                    raise StartupCheckError(
                        f"Ollama failed to pull {model}: {progress['error']}. Check SUMMARY_MODEL."
                    )
                last = describe(progress)
                now = time.monotonic()
                if progress.get("status") != status or now - logged_at >= PULL_LOG_INTERVAL_SECONDS:
                    logger.info("Pulling %s: %s", model, last)
                    status, logged_at = progress.get("status"), now
                if progress.get("status") == PULL_SUCCESS:
                    return
    except TimeoutError as error:
        raise StartupCheckError(
            f"Ollama did not finish pulling {model} within {within} s (last: {last})"
        ) from error
    except httpx.HTTPError as error:
        raise StartupCheckError(
            f"Ollama failed to pull {model}: {type(error).__name__}: {error} (last: {last})"
        ) from error
    raise StartupCheckError(f"Ollama stopped pulling {model} before it reported success (last: {last})")
```

`STEPS` gets `ensure_summary_model` last. The sketch fixes the behaviour;
names and wording may change if the tests stay as planned. Logging: each
new status once (about nine lines for `qwen2.5:1.5b`), plus a progress line
at most every `PULL_LOG_INTERVAL_SECONDS` while one layer downloads (about
nine more for 90 s). The constant is read when the step runs, so tests can
patch it, as with `RETRY_DELAY_SECONDS`.

`app/main.py`:

```python
async with (
    AsyncOpenSearch(hosts=[settings.opensearch_url]) as opensearch,
    httpx.AsyncClient(base_url=settings.ollama_url) as ollama,
):
    await run_startup_check(StartupContext(settings, opensearch, ollama), steps)
    yield
```

The client keeps httpx's default timeout (5 s) for `/api/tags`; only the
pull opts out.

### The test volume

`docker-compose.test.yml`:

```yaml
  ollama:
    ports: !reset []
    volumes: !override
      - test-ollama-models:/root/.ollama

volumes:
  test-ollama-models:
    external: true
    name: nevis-test-ollama-models
```

`Makefile`:

```make
TEST_OLLAMA_VOLUME := nevis-test-ollama-models

test-integration:
	docker volume create $(TEST_OLLAMA_VOLUME) >/dev/null
	$(TEST_COMPOSE) up -d --wait opensearch ollama && \
	…unchanged…
```

The name is written in both files; Phase 3 checks they agree (`config`
shows it, and the run works). The help line becomes "Integration tests
against a separate stack; Ollama models are kept in
nevis-test-ollama-models".

### The "missing model" integration test

The test volume keeps every model, so the configured model is only
missing on the very first run. The test needs a missing model on every
run. Options probed:

1. **Delete and re-pull a tiny second model (`all-minilm:22m`, 46 MB)
   each run:** a real download, about 7 s and 46 MB every run.
2. **The same, with a local copy keeping its blobs** (chosen). Before the
   test, `all-minilm:22m` is deleted; step 7 runs with
   `Settings(summary_model="all-minilm:22m")`, which finds it missing,
   pulls it and lists it. After the test, `POST /api/copy` copies it to
   `nevis-test-pull-cache`, so the next run's delete keeps the blobs. The
   first run downloads 46 MB once; later runs pull in about 0.6 s through
   the same stream (manifest, layers, verify, write, `success`).
3. **Re-pull a second tag of the summary model (`qwen2.5:1.5b-instruct`,
   same digest):** no extra download, but it depends on the registry
   keeping both tags on one digest, and on the summary model being present
   first.
4. **Delete and re-pull `qwen2.5:1.5b`:** 986 MB every run, which the test
   volume exists to avoid.

Option 2 keeps the run fast and self-contained. It still talks to the
registry for the manifest, as every pull does.

## Phase 1: Failing tests (test first)

### Overview

Write the tests below, then run them through `make` and keep the output,
before any change under `app/`, `Makefile` or `docker-compose.test.yml`
(`git status --porcelain app/ Makefile docker-compose.test.yml` empty).
Also run Phase 3's "before" commands.

### Changes Required

#### 1. Unit tests: `tests/unit/test_ollama.py` (new)

Pure functions of `app/bootstrap/ollama.py`:

- `test_listed_names_reads_the_name_of_each_model` (from the probed
  `/api/tags` shape; `{"models": []}` gives an empty set).
- `test_is_listed` (parametrised): `qwen2.5:1.5b` in `{qwen2.5:1.5b}` →
  true; in `{qwen2.5:0.5b}` → false; `llama3.2` in `{llama3.2:latest}` →
  true; `llama3.2:3b` in `{llama3.2:latest}` → false;
  `localhost:5000/team/model` in `{localhost:5000/team/model:latest}` →
  true.
- `test_describe_gives_megabytes_and_percent_for_a_layer`: `pulling
  183715c43589: 493 of 986 MB (50%)`.
- `test_describe_gives_the_status_alone_without_progress`: `pulling
  manifest`, and a layer line without `completed`.

#### 2. Unit tests: `tests/unit/test_summary_model.py` (new)

With `respx` (`respx.mock(base_url="http://ollama.invalid:11434")`), an
`httpx.AsyncClient` for that URL in the context, and
`Settings(summary_model_pull_timeout_seconds=0.2)` where a timeout is
tested. Stream replies are NDJSON bytes; a hanging or dropping stream is a
small `httpx.AsyncByteStream` in the test module that yields its lines,
then waits forever or raises `httpx.ReadError`.

- `test_a_listed_model_is_not_pulled`: tags list `qwen2.5:1.5b` → the pull
  route is never called; the log has `Found summary model qwen2.5:1.5b in
  Ollama`. (AC1)
- `test_a_model_listed_as_latest_is_not_pulled`: `summary_model="llama3.2"`,
  tags list `llama3.2:latest`. (AC1)
- `test_a_missing_model_is_pulled_then_listed`: tags without, then with;
  the pull streams the probed `qwen2.5:1.5b` sequence → one pull with body
  `{"model": "qwen2.5:1.5b"}`, tags read twice, logs `Pulling summary model
  qwen2.5:1.5b into Ollama (up to 900.0 s)` and `Pulled summary model
  qwen2.5:1.5b`.
- `test_each_new_pull_status_is_logged_once` (interval patched to 1000 s):
  one `Pulling qwen2.5:1.5b: …` line per distinct status, in order.
- `test_layer_progress_is_logged_at_intervals` (interval patched to 0):
  every progress line is logged, with `of 986 MB`.
- `test_the_pull_request_has_no_timeout_of_its_own`: the recorded request's
  `extensions["timeout"]` values are all `None`.
- `test_an_unreachable_ollama_stops_startup_at_once`: tags raise
  `httpx.ConnectError` → `StartupCheckError` naming `OLLAMA_URL` and
  `ConnectError`; the route was called once (no retry). (AC3)
- `test_an_http_error_from_the_model_list_stops_startup`: tags answer 500.
  (AC3)
- `test_an_error_line_in_the_pull_stops_startup`: `pulling manifest`, then
  `{"error":"pull model manifest: file does not exist"}` → the error names
  the model, the error and `SUMMARY_MODEL`. (AC3)
- `test_a_refused_pull_stops_startup`: 400 `{"error":"invalid model
  name"}` → the error has `HTTP 400` and `invalid model name`. (AC3)
- `test_a_pull_that_drops_the_connection_stops_startup`: a stream that
  raises `httpx.ReadError` after a layer line → the error has `ReadError`
  and the last progress. (AC3)
- `test_a_pull_that_ends_without_success_stops_startup`: the stream ends
  after `verifying sha256 digest`. (AC3)
- `test_a_pull_that_does_not_finish_in_time_stops_startup`: a stream that
  yields a layer line, then hangs → `StartupCheckError` with `within 0.2 s`
  and the last progress, in under 1 s. (AC3)
- `test_a_pulled_model_that_is_still_not_listed_stops_startup`.
- `test_the_step_needs_the_ollama_client`: `ollama=None` →
  `StartupCheckError`.

#### 3. Unit tests: `tests/unit/test_checks.py`

- `test_the_steps_follow_the_design_order`: `ensure_summary_model` last.

#### 4. Unit tests: `tests/unit/test_main.py`

- `test_lifespan_runs_the_check_with_a_client_for_the_configured_url`:
  also `context.ollama` is an `httpx.AsyncClient` with `base_url ==
  httpx.URL(f"{settings.ollama_url}/")`.
- `test_lifespan_closes_the_client_on_shutdown` and
  `…_when_the_check_fails`: record the context; also
  `context.ollama.is_closed` after the lifespan, and not before.
- `test_create_app_runs_the_default_steps`: inside `respx.mock(base_url=
  settings.ollama_url)` with `/api/tags` listing `qwen2.5:1.5b`; also the
  tags route was called and nothing else (respx fails any unmocked call, so
  no pull). (AC1)

#### 5. Integration fixtures: `tests/integration/conftest.py`

- `ollama`: `async with httpx.AsyncClient(base_url=ollama_url) as client`.
- `run_steps` in `test_embedding_model.py`, `test_pipelines.py` and
  `test_indices.py` takes the `ollama` client too and builds
  `StartupContext(Settings(), opensearch, ollama)`; their tests (and
  `test_client_mapping.py`) pass the fixture. They keep running the full
  `STEPS`, so step 7 runs there too, and the first test of a fresh volume
  pulls `qwen2.5:1.5b`.

#### 6. Integration tests: `tests/integration/test_summary_model.py` (new)

Against `nevis-test`'s Ollama, calling `ensure_summary_model` with a
`StartupContext` built from the fixtures:

- `test_the_configured_model_is_listed_and_a_second_run_pulls_nothing`:
  run the step with `Settings()`; `qwen2.5:1.5b` is in `/api/tags`; record
  its `modified_at`; run again: the log has `Found summary model
  qwen2.5:1.5b in Ollama` and no `Pulling` line, and `modified_at` is
  unchanged (a re-pull rewrites it, seen in the probe). (AC1 on the real
  service, supports AC4)
- `test_a_missing_model_is_pulled_and_then_listed`: fixture
  `without_the_tiny_model` deletes `all-minilm:22m` (404 is fine) and,
  after the test, copies it to `nevis-test-pull-cache`. With
  `Settings(summary_model="all-minilm:22m")`: not listed before; after the
  step, listed; the log has `Pulling summary model all-minilm:22m`, at
  least one `Pulling all-minilm:22m: pulling` line, and `Pulled summary
  model all-minilm:22m`. (AC2)
- `test_a_model_the_registry_does_not_have_stops_startup`:
  `summary_model="nevis-test-missing:latest"` → `StartupCheckError`
  matching `file does not exist`; the name isn't listed afterwards. (AC3 on
  the real service)

### Success Criteria

#### Automated Verification

- [ ] Lint passes on the new tests (`make lint`). `make typecheck` is
      expected to fail only on the names this ticket adds. (Not met as
      written: ruff's I001 flagged `test_ollama.py`'s import of the missing
      `app.bootstrap.ollama`, sorted as third-party until it exists, and
      mypy also caught a missing `PULL` annotation, fixed in the test.
      Both pass in Phase 2's `make check`.)
- [x] `make test-unit` stops at collection on `test_ollama.py`
      (`ModuleNotFoundError: No module named 'app.bootstrap.ollama'`) and
      on `test_checks.py` and `test_summary_model.py` (`ImportError: cannot
      import name 'ensure_summary_model'`), exit 2.
- [x] With `--continue-on-collection-errors` (through `make test-unit
      TOOLS='docker compose run --rm -e
      PYTEST_ADDOPTS=--continue-on-collection-errors tools'`, as in 0017):
      the same collection errors; in `test_main.py` the changed tests fail
      (`StartupContext` has no `ollama`, and the default-steps test's tags
      route is never called); every other unit test passes.
- [x] `make test-integration` with the same option (a scratch compose
      override setting `PYTEST_ADDOPTS` for `tools`, passed through
      `TEST_COMPOSE`, as in 0017): `test_summary_model.py` fails at
      collection; every test that calls `run_steps` fails with a
      `TypeError` on `StartupContext`; `test_stack.py` and
      `test_startup_check.py` pass. Exit 2.

---

## Phase 2: Implementation, test volume and documentation

### Overview

Write the code until `make check` passes, add the test volume, and run
`make test-integration` until it passes. The first passing integration run
is the test volume's first run, so record the volume state around it.

### Changes Required

#### 1. `app/bootstrap/ollama.py` (new)

As in Implementation Approach.

#### 2. `app/bootstrap/checks.py`

`import httpx`, `json`, `time`; the `ollama` field on `StartupContext`;
`PULL_LOG_INTERVAL_SECONDS`; `ensure_summary_model`, `ollama_models`,
`pull_summary_model`; `ensure_summary_model` last in `STEPS`.

#### 3. `app/main.py`

The Ollama client in the lifespan's `async with`, passed to
`StartupContext`.

#### 4. `docker-compose.test.yml` and `Makefile`

As in Implementation Approach, including the help line.

#### 5. `README.md`

- Developer workflow table, `make test-integration`: Ollama's models are
  kept in the volume `nevis-test-ollama-models`, so the summary model
  (about 1 GB) is downloaded on the first run only.
- Under the table: the volume isn't removed by `make clean` or by the
  test teardown; remove it with `docker volume rm nevis-test-ollama-models`
  (the next run creates it and downloads again). It also keeps the 46 MB
  `all-minilm:22m` test model and its copy `nevis-test-pull-cache`.
- Startup check, new item 7: it checks Ollama for `SUMMARY_MODEL`; if
  missing it pulls it (986 MB, about 90 s here), logging each stage and the
  progress every 10 s; it stops at once if Ollama can't be reached or
  answers with an error, if the pull fails or ends without success, if
  the model still isn't listed, or after
  `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`. A name without a tag matches
  `:latest`. To change the model, change `SUMMARY_MODEL` and run `make up`;
  the old model stays in the volume until `make clean`.
- The "On first start, watch `make logs`" paragraph also covers the model
  download.

#### 6. `meta/research/2026-12-01-search-api-architecture.md`

- 1.2 row 7: "Exists → continue (by name in `/api/tags`; a name without a
  tag matches `:latest`)"; "Missing → pull with `POST /api/pull`, logging
  each stage and the progress every 10 s, bounded by
  `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`, then check the list again";
  "Unexpected → unreachable or an HTTP error (fails at once, no retry), a
  pull error in the stream (HTTP 200 with an `error` line), a refused pull
  (400), a pull that ends without `success`, the model not listed after
  the pull, or the timeout".
- 1.2, "The model is pulled at startup": about 90 s for 986 MB here
  (0020).
- 6.1 layout: `ollama.py  # Ollama's API: model names in /api/tags, pull
  progress lines`.
- 6.6 `make test-integration` row: Ollama's models stay in the external
  volume `nevis-test-ollama-models`, created if missing and kept by the
  teardown.
- 7.3 Bootstrap: "the summary model: a missing one is pulled and then
  listed; a name the registry doesn't have stops startup".

### Success Criteria

#### Automated Verification

- [x] `make check` passes: lint, typecheck, unit and component tests,
      coverage at least 90% (expected 100%).
- [x] Before the first integration run: `docker volume ls --filter
      name=nevis-test --format '{{.Name}}'` prints nothing.
- [x] `make test-integration` passes (exit 0); record its duration (`time`).
      It includes the 986 MB and 46 MB downloads, so expect about 100 s
      more than 0019's 79 s.
- [x] After it: `docker volume ls --filter name=nevis-test` prints only
      `nevis-test-ollama-models`; the blob listing
      (`docker run --rm -v nevis-test-ollama-models:/root/.ollama
      --entrypoint find ollama/ollama:0.40.19 /root/.ollama/models/blobs
      -type f -printf '%f %s %T@\n' | sort`, saved as `blobs-1`) has the
      986 MB `sha256-183715c4…` blob; `/root/.ollama/models/manifests` has
      `qwen2.5/1.5b`, `all-minilm/22m` and `nevis-test-pull-cache/latest`.
      (Run: 253 s. The copy `nevis-test-pull-cache/latest` is only under
      `manifests-v2/ollama.com/library/`, not as a regular file, so the
      `-type f` listing of `manifests` misses it; `/api/tags` lists it.)

---

## Phase 3: Command checks (test volume and dev stack)

### Overview

Show that a second integration run downloads nothing and keeps the volume,
that the dev volume is unchanged by the runs, and that the dev stack
reuses its model. One WSL script starting with `make up`, from
`/mnt/f/Nevis - Backend Home Assignment`, run with `MSYS_NO_PATHCONV=1
wsl -d Ubuntu -- bash <script>`, with `pipefail`.

Helpers (as in 0018/0019):

```bash
wait_api() { for i in $(seq 90); do docker compose logs api 2>&1 | grep -qE 'Startup check passed|Application startup failed' && return 0; sleep 2; done; return 1; }
devhash() { docker compose exec -T ollama sh -c 'find /root/.ollama -printf "%p %s %T@\n" | sort | sha256sum'; }
blobs() { docker run --rm -v nevis-test-ollama-models:/root/.ollama --entrypoint find ollama/ollama:0.40.19 /root/.ollama/models/blobs -type f -printf '%f %s %T@\n' | sort; }
```

### Commands

1. **Before (in Phase 1, no change yet):** `make up`; `wait_api`; the api
   log lines for `Startup check passed` (no `summary model` line yet);
   `docker compose exec -T ollama ollama list`; `curl -s
   http://127.0.0.1:11434/api/tags` (record `modified_at`);
   `docker volume inspect nevis_ollama-models --format '{{.CreatedAt}}'`;
   `devhash` (expected `128e7a28…1c16`); `docker volume ls --filter
   name=nevis-test` (expected empty).
2. **The test volume, second run (after Phase 2):**
   - `make up`; `devhash` (unchanged from 1); `blobs > blobs-2a` equals
     Phase 2's `blobs-1`;
   - `time make test-integration` → exit 0, and noticeably faster than
     the first run (no 90 s download);
   - `blobs > blobs-2b`; `diff blobs-1 blobs-2b` prints nothing (no blob
     written again, including `all-minilm:22m`'s);
   - `docker volume ls --filter name=nevis-test` → only
     `nevis-test-ollama-models` (it survived `down -v`, and no
     `nevis-test_ollama-models` exists);
   - `docker compose -p nevis-test -f docker-compose.yml -f
     docker-compose.test.yml config --volumes` and the `ollama` service's
     mount in `config` show the external `nevis-test-ollama-models`.
3. **The dev volume:** `devhash` equals command 1's;
   `docker volume inspect nevis_ollama-models --format '{{.CreatedAt}}'`
   unchanged.
4. **The dev stack reuses its model:** `make up`; `wait_api`; the api log
   has `Found summary model qwen2.5:1.5b in Ollama` and `Startup check
   passed`, and no `Pulling` line; `/api/tags` `modified_at` and `ollama
   list` are unchanged from command 1; `devhash` unchanged.
5. **A second `make up`:** the same lines again; `devhash` unchanged.

### Success Criteria

#### Automated Verification

- [x] Each command above is recorded with its output and `(exit N)` in the
      validation file, with the results as stated. (`devhash` changes on
      each Ollama restart, so `devmodels`, the models directory alone, is
      compared; the first second run hit an ML Commons memory breaker in
      the embedding step, and its repeat passed with nothing downloaded.)

#### Manual Verification

- None: every check is a recorded command.

---

## Testing Strategy

### Unit Tests

- The pure Ollama helpers: names from `/api/tags`, matching with and
  without a tag, progress descriptions.
- Step 7 against `respx`: present → no pull; missing → pull, logged,
  listed; every failure (unreachable, list error, error line, refused
  pull, dropped connection, no `success`, timeout, not listed after) stops
  startup at once with the cause in the message; the pull has no httpx
  timeout; the step needs the client.
- The lifespan creates, passes and closes the Ollama client; the default
  steps make only the tags call when the model is listed.

### Integration Tests

- On `nevis-test`'s Ollama: the configured model is present after the step
  and a second run doesn't pull; a missing model is pulled with logged
  progress and then listed; a name the registry doesn't have stops
  startup.
- Every existing full-`STEPS` test now runs step 7 too.

### Acceptance criteria → tests

| Acceptance criterion | Tests and checks |
|---|---|
| AC1: model present → nothing pulled (unit) | `test_summary_model.py::test_a_listed_model_is_not_pulled`, `::test_a_model_listed_as_latest_is_not_pulled`; `test_main.py::test_create_app_runs_the_default_steps`; integration `test_the_configured_model_is_listed_and_a_second_run_pulls_nothing` |
| AC2: model missing → pulled, then listed (integration) | `tests/integration/test_summary_model.py::test_a_missing_model_is_pulled_and_then_listed`; unit `test_a_missing_model_is_pulled_then_listed` |
| AC3: unreachable, pull error or timeout → clear error (unit) | `test_an_unreachable_ollama_stops_startup_at_once`, `test_an_http_error_from_the_model_list_stops_startup`, `test_an_error_line_in_the_pull_stops_startup`, `test_a_refused_pull_stops_startup`, `test_a_pull_that_drops_the_connection_stops_startup`, `test_a_pull_that_ends_without_success_stops_startup`, `test_a_pull_that_does_not_finish_in_time_stops_startup`, `test_a_pulled_model_that_is_still_not_listed_stops_startup`; integration `test_a_model_the_registry_does_not_have_stops_startup` |
| AC4: a second `make test-integration` doesn't download again; the volume survives | Phase 2 volume checks; Phase 3 command 2 |
| AC5: dev `nevis_ollama-models` unchanged by a run | Phase 3 commands 1–3 (`devhash`, `CreatedAt`) |
| AC6: `make up` reuses 0009's model | Phase 3 commands 4–5 |
| AC7: README says how to remove the test volume | Phase 2 change 5 |
| AC8: `make check` and `make test-integration` pass | Phase 2 success criteria |
| Requirement: client created in the lifespan, closed on shutdown | `test_main.py` lifespan tests |
| Requirement: progress logged at intervals | `test_each_new_pull_status_is_logged_once`, `test_layer_progress_is_logged_at_intervals`; integration AC2 test's log check |
| Tests written first | Phase 1 red runs in the validation file |

## Performance Considerations

- Every start makes one `GET /api/tags` (milliseconds).
- A first start after `make clean` downloads 986 MB, about 90 s here, on
  top of the embedding model's 40 s.
- The first integration run on a machine downloads 986 MB + 46 MB; later
  runs add about 1 s (the tiny model's manifest-only pull and the tags
  calls). The test volume uses about 1 GB of disk until removed.

## Migration Notes

- **The dev stack needs no step:** its volume has `qwen2.5:1.5b` since
  0009, so the first start after this change logs `Found summary model …`.
- **Developers' existing test runs** used throwaway volumes; the first run
  after this change creates `nevis-test-ollama-models` and downloads once.
- **Rollback:** an older build ignores the external volume (its compose
  file mounts a project volume again); the volume stays until removed by
  hand.

## References

- Ticket: `meta/tickets/0020-ollama-summary-model-check.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2 row 7,
  1.6, 3.3, 6.1, 6.6, 6.7, 7.3)
- Decisions: `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- 0009 note (the dev model): `meta/notes/2026-12-06-0009-first-make-up-checks.md`
- Review comments followed: 0015 round 1 comments 22 (client for routes,
  deferred) and on `X | None = None` fields; 0016 round 1 comments 17
  (module per resource) and 18 (`poll_until` and Ollama); 0017's pure
  module pattern (`meta/prs/0017-ingest-and-search-pipelines.md`); the red
  run with `--continue-on-collection-errors`
  (`meta/validations/2026-12-07-0017-ingest-and-search-pipelines.md`).
- Code: `app/bootstrap/checks.py` (`StartupContext`, `STEPS`,
  `ensure_pipeline`), `app/main.py`, `app/config.py`, `Makefile`
  (`test-integration`), `docker-compose.yml`, `docker-compose.test.yml`.
