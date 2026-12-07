---
date: "2026-12-07T11:00:00+00:00"
type: plan
skill: create-plan
ticket: "0016"
status: approved
---

# 0016: Cluster Settings and Embedding Model Implementation Plan

## Overview

Add startup steps 2 and 3 of design 1.2 to `app/bootstrap/checks.py`:

- **Step 2, `ensure_ml_node_setting`:** set
  `plugins.ml_commons.only_run_on_ml_node=false` if it's missing, leave it
  if it's already `false`, and stop startup if someone set it to `true`.
- **Step 3, `ensure_embedding_model`:** find MiniLM by its exact name;
  confirm it's the configured pretrained version by its content hash; use
  it if `DEPLOYED`, deploy it if registered, register and deploy it if
  missing, wait if ML Commons is already registering or deploying it.
  Every ML Commons task is polled until `COMPLETED`, within
  `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`. The model ID goes on
  `StartupContext` for 0017.

The cluster-health loop from 0015 becomes a shared `poll_until` helper,
since this ticket adds the second and third pollers (0015 review, item 23).
The unit fakes move to `tests/unit/fakes.py` (item 15).

Also in scope, decided by the user: **`make up` recreates the `api`
container**, so a code change is running after `make up` (0015's open
item). It's done first, so this ticket's own container checks run on fresh
code.

Under CLAUDE.md rule 3 (as amended for `/orchestrate`):

- **Phase 1 is configuration checked by commands:** the `make up` recipe,
  run before and after the change.
- **Phase 2 is tested first:** the agent writes the failing unit and
  integration tests and runs them through `make` before any production code,
  keeping the output. It also runs Phase 4's "before" commands.
- **Phase 3** is the code, until `make check` and `make test-integration`
  pass, and the documentation.
- **Phase 4 is checked by commands:** `make up` reuses the model 0009 left
  in the dev stack, and a wrong content hash stops the api.

Every command and its output, with `(exit N)`, goes in
`meta/validations/2026-12-07-0016-cluster-settings-and-embedding-model.md`.

## Current State Analysis

- `app/bootstrap/checks.py` (0015): `StartupContext(settings, opensearch)`
  (a mutable dataclass), `Step`, `StartupCheckError`, `retry_delays`,
  `is_transient`, `wait_for_cluster_health` (its own polling loop inside
  `asyncio.timeout`), `STEPS = (wait_for_cluster_health,)`,
  `run_startup_check`.
- `app/main.py`: the lifespan opens `AsyncOpenSearch`, builds
  `StartupContext(settings, opensearch)` and runs `steps`. No change needed.
- `app/config.py`: `embedding_model_name`, `embedding_model_version`
  (`1.0.2`) and `embedding_model_deploy_timeout_seconds` (`300`) already
  exist (0014) and are unused.
- `tests/unit/conftest.py`: `HANG`, `FakeCluster` (scripted
  `cluster.health`, `close`), the `fake_cluster` fixture. `test_checks.py`
  and `test_main.py` import `HANG`, `FakeCluster`, `FakeClusterFactory` from
  it. `test_main.py::test_create_app_runs_the_default_steps` runs the
  default `STEPS` against a fake that answers only `cluster.health`, so
  it breaks as soon as `STEPS` grows unless the fake answers steps 2 and 3.
- `tests/unit/test_config.py`: `DEFAULTS` must equal `Settings().model_dump()`
  and `.env.example` must list every setting with its default.
- `tests/integration/test_startup_check.py` runs the full `STEPS` through
  the lifespan against `nevis-test`, so after this ticket it registers and
  deploys MiniLM there (or finds it).
- `Makefile`: `up: docker compose up -d --build --wait`.
- The dev stack (`nevis`) has the setting (persistent `"false"`) and one
  MiniLM, `s1MdTKIBsNrceW0Dntz3`, `TORCH_SCRIPT`, hash `25e2858993cd…ab439`,
  `model_version` `1`, from 0009 (checked 2026-12-07).

### Key Discoveries

Checked on 2026-12-07 against the dev stack, the pretrained model listing
and a throwaway compose project (`nevis-probe16`, removed afterwards), with
scratch scripts outside the repo.

- **The model document doesn't record the pretrained version.** Its fields
  are `name`, `model_version` (`"1"`, ML Commons' own counter),
  `model_format`, `model_content_hash_value`, `model_content_size_in_bytes`,
  `model_config`, `model_group_id`, state and times. The model group holds
  only the name. But **`model_content_hash_value` is the SHA-256 published
  in the pretrained model's `config.json`**, one per version and format:

  | Version | Format | `model_content_hash_value` |
  |---|---|---|
  | 1.0.1 | TORCH_SCRIPT | `c15f0d2e62d872be5b5bc6c84d2e0f4921541e29fefbef51d59cc10a8ae30e0f` |
  | 1.0.1 | ONNX | `61ebca09b70c3061726fcd439dde0ad64ede6c5698cb30b594cb11b02603d64b` |
  | 1.0.2 | TORCH_SCRIPT | `25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439` |
  | 1.0.2 | ONNX | `89b6737ca1745a89eafdf37cc7de2a3aae05aca9aac32ac50a3349add67206bb` |

  (from `https://artifacts.opensearch.org/models/ml-models/huggingface/sentence-transformers/all-MiniLM-L6-v2/<version>/<format>/config.json`).
  The dev stack's 0009 model has the 1.0.2 `TORCH_SCRIPT` hash.
- **After OpenSearch restarts, ML Commons redeploys the model by itself.**
  Timeline after `docker compose restart opensearch`: the cluster is `green`
  and the model reads `DEPLOYED` (stale: not yet loaded) for about 8 s, then
  `DEPLOYING` (`auto_redeploy_retry_times` 1) for about 7 s, then
  `DEPLOYED`. `make up` from a stopped stack starts the api right in that
  window, so step 3 regularly sees `DEPLOYING`.
- **Deploying a model that is already `DEPLOYING` fails:** the deploy task
  ends `FAILED` with `"Duplicate deploy model task"`. So step 3 waits for a
  `DEPLOYING` (or `REGISTERING`) model to settle, polling `GET
  _plugins/_ml/models/<id>`, instead of deploying it.
- **Two models with one name happen:** two register calls a second apart
  both completed, giving two models with the configured name in the same
  model group, `model_version` `1` and `2`, both `REGISTERED`.
- **Without the setting, registering hangs** on a single node: the task
  hadn't completed after 120 s. Step 2 must come first (it does, in 1.2).
- **Lookup query:** `name` is `text` with a `name.keyword` subfield, so the
  exact match is `term` on `name.keyword`. The model's weight chunks are
  documents in the same index with the same name and a `chunk_number` (10
  for MiniLM), so the query excludes `chunk_number` (as in the 0013 and 0022
  notes). On a fresh cluster, before any model exists, the same search
  answers `200` with no hits (not `404`), and `_cluster/settings` is empty.
- **Undeploy, delete and register again works:** `_undeploy` answers at once
  (`"undeployed"`), `DELETE` removes the model, `null` clears the setting,
  and a new register of the same name completes in the same model group
  (`model_version` `2`, same hash). The integration fixture relies on this.
- **Client API:** opensearch-py 3.2 has `client.plugins.ml` with
  `search_models(body=)`, `register_model(body=)`, `deploy_model(model_id=)`,
  `get_task(task_id=)`, `get_model(model_id=)`, `undeploy_model`,
  `delete_model`; and `client.cluster.get_settings(params=)`,
  `put_settings(body=)`. The settings API returns values as strings
  (`"false"`).
- **`make up` doesn't recreate the api after a code change** (0015's
  validation, Compose v2.38.2). `docker compose --dry-run up -d --wait
  --force-recreate api` recreates only `nevis-api-1`; `opensearch` and
  `ollama` are only started, not recreated, so their data and the loaded
  model stay. Reproduced on 2026-12-07: after a change in `app/`, `make up`
  exited 0, the container ran image `f8440a7c…` while the tag pointed at
  `7f5d5df0…`, and the new file was missing in the container.
- **Containers die between WSL calls.** Twice during this research every
  container exited with code 255 a short while after the `wsl` call that
  started them ended (the VM's uptime showed it had restarted). So each
  phase's command block runs as **one** script in one `wsl` call, starting
  with `make up`, and nothing assumes the stack survived from an earlier
  call.

### 0015 review comments left for 0016+

| Item | Decision |
|---|---|
| 11. Steps share data through a mutable context | **In scope.** `StartupContext` gains `embedding_model_id: str \| None = None`, set by step 3. A frozen context returned by each step would change `Step`, the runner and every test for one field; 0015 chose a mutable dataclass for exactly this. 0017 reads the field and fails if it's `None`. |
| 23. The polling loop isn't shared | **In scope.** `poll_until` is extracted from `wait_for_cluster_health`, which keeps its messages and its tests unchanged. Steps 2–3 use it for the task and model waits. |
| 15. Tests import helpers from `conftest.py` | **In scope.** Fakes move to `tests/unit/fakes.py`; `conftest.py` keeps the fixtures. |
| 10/13. Client request timeouts and transport retries | **Not here.** The startup polls are bounded by `asyncio.timeout`; the one-shot requests of steps 2–3 keep opensearch-py's defaults (10 s per request, 3 retries on connection errors and 502/503/504). The request-time policy stays with the first repository ticket. |
| 24. SIGTERM during long startup steps | **Not acted on.** Register and deploy run as tasks inside OpenSearch, not in the api. If the api is stopped mid-step (Compose sends SIGKILL after 10 s), the task carries on, and the next start finds the model `REGISTERING`, `REGISTERED` or `DEPLOYING` and continues from there. Nothing is left half-done on the api side. |
| Round 2, 4. HTTP 429 fails fast | **Unchanged.** Not seen in any spike; revisit if it shows up. |

## Decisions on the ticket's open questions

### 1. How a found model is confirmed to be the configured pretrained version

**Decision: by its content hash.** A new setting,
`EMBEDDING_MODEL_CONTENT_HASH`, defaults to the 1.0.2 `TORCH_SCRIPT` hash
(`25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439`), the
value in the pretrained model's `config.json`. A model is accepted only if
its `model_format` is `TORCH_SCRIPT` and its `model_content_hash_value`
equals the setting. Otherwise startup fails, naming the model ID, the hash
found and the hash expected, and how to fix it (set the matching hash for
`EMBEDDING_MODEL_VERSION`, or remove the model with `make clean`).

- The check runs on a found model and again on a model it has just
  registered, before deploying. ML Commons takes the hash from the artifact
  it downloads, so a `VERSION`/`HASH` pair that doesn't match fails on the
  first start instead of passing silently forever.
- Changing the model means changing `NAME`, `VERSION` and `CONTENT_HASH`
  together (README and 6.7 say so); the mapping's vector dimension is
  separate (2.2) and a model change needs a reindex anyway (ADR-0004).

Options considered:

| Option | Verdict |
|---|---|
| **Content hash as a setting** | **Chosen.** Exact (one hash per version and format), already stored by ML Commons for every pretrained model, works on the model 0009 registered (AC "make up reuses the model"), no network call at startup |
| Trust the name only, document that the version isn't checked | Rejected: a 1.0.1 or ONNX model with the same name would be used silently (ADR-0008) |
| Write the version into the model's `description` when registering and check it | Rejected: the 0009 model has no such tag, so the dev stack would need `make clean`; and a tag written by the app proves less than the artifact's hash |
| Fetch the expected hash from `artifacts.opensearch.org` at startup | Rejected: an internet dependency on every start, for the api container |
| A table of known hashes in code | Rejected: `EMBEDDING_MODEL_VERSION` would only be configurable to versions the code knows |

### 2. Two models with the configured name

**Decision: fail.** If the lookup finds more than one model with the
configured name, startup stops with an error listing each model's ID, state
and hash, and says to delete the extras (or `make clean`). Nothing is
registered or deployed.

Why: it's an unexpected state (1.2, ADR-0008). "Use the deployed one" is a
silent choice: the other copy may be the right version, it may be
deploying, and two deployed copies double the model's memory on a 2 GB-heap
node. One replica runs here, so two models mean a manual registration or a
crash mid-start (1.2 "Concurrent starts" already accepts that a race is
possible with several replicas and that production provisions the model in
advance). The probe above shows how easily two concurrent registers produce
the state. The lookup asks for up to 10 hits, so the error can list them.

### Step 2 with the setting at `true`

Design 1.2 row 2 has no failure case ("—"). The ticket covers only
"missing" and "already at the expected value". **Decision: an explicit
`true` (transient or persistent, transient read first since it wins) stops
startup with an error naming the setting.** Someone chose it, the app
doesn't overwrite cluster settings it didn't create, and on a single node
the model can't run with it. Row 2's failure column is updated.

## Desired End State

```
Makefile                                   up: build api, recreate api, start the rest
app/config.py                              + embedding_model_content_hash
app/bootstrap/checks.py                    + NotReady, poll_until, ensure_ml_node_setting,
                                           ensure_embedding_model, StartupContext.embedding_model_id;
                                           wait_for_cluster_health uses poll_until; STEPS has 3 steps
.env.example                               + EMBEDDING_MODEL_CONTENT_HASH
tests/unit/fakes.py                        new: HANG, FakeCluster (health, settings, ML Commons)
tests/unit/conftest.py                     fixtures only, importing from fakes.py
tests/unit/test_checks.py                  + poll_until, step 2 and step 3 tests; STEPS order test
tests/unit/test_main.py                    imports from fakes.py; default-steps test touches nothing
tests/unit/test_config.py                  + the hash default and its validation
tests/integration/test_embedding_model.py  new: empty cluster, then a second run
README.md                                  Startup check: steps 2–3, model change, make up recreates the api
meta/research/2026-12-01-search-api-architecture.md   1.2 rows 2–3 and "Concurrent starts", 6.6, 6.7, 8.7
```

- On an empty cluster, the api sets the setting, registers MiniLM 1.0.2
  (`TORCH_SCRIPT`), confirms its hash, deploys it, keeps its ID on the
  context and logs `Startup check passed`.
- On a second start it writes nothing: the setting is found, the model is
  found `DEPLOYED` (or waited for while ML Commons redeploys it) and its ID
  reused.
- A `FAILED` task, a timeout, another hash or format, a model in a failed
  state, two models with the name, or the setting at `true` stop startup
  with a `StartupCheckError` that says what was found and what to do.
- `make up` after a code change runs the new code; `opensearch` and
  `ollama` aren't recreated.
- `make check` and `make test-integration` pass.

## What We're NOT Doing

- Steps 4–7 (pipelines, indices, Ollama: 0017–0020). The model ID is only
  stored for 0017.
- `search.allow_expensive_queries`: not set by the startup check (0013).
- Verifying the model is loaded in memory (the profile API) or running a
  test `_predict`. The stale `DEPLOYED` window after an OpenSearch restart
  (about 8 s) is accepted and listed in 8.7: embedding calls in it fail at
  request time with `503` (1.3), and ML Commons finishes the redeploy on its
  own.
- Cleaning up extra or wrong models. The check reports them; deleting
  models is a person's call.
- Client timeouts, transport retries, SIGTERM handling, 429 (see the table
  above).
- Security: the `nevis_app` permissions for these calls are listed in 8.5
  already and tested by `make test-deploy-smoke` in the deployment ticket.
- An `api` health check, `/health`, JSON logging (later tickets).
- Changing `docker-compose*.yml` or `make test-integration`.

## Implementation Approach

`poll_until` keeps 0015's loop and moves the subject-specific parts to
arguments:

```python
class NotReady(Exception):
    pass


async def poll_until(
    check: Callable[[], Awaitable[T]],
    *,
    subject: str,
    goal: str,
    timeout: float,
    level: int = logging.WARNING,
) -> T:
    delays = retry_delays(RETRY_DELAY_SECONDS, MAX_RETRY_DELAY_SECONDS)
    attempt, reason = 0, "no response"
    try:
        async with asyncio.timeout(timeout):
            while True:
                attempt += 1
                try:
                    return await check()
                except NotReady as error:
                    reason = str(error)
                except TransportError as error:
                    if not is_transient(error):
                        raise StartupCheckError(
                            f"{subject}: OpenSearch answered with HTTP {error.status_code}: {error}"
                        ) from error
                    reason = f"{type(error).__name__}: {error}"
                delay = next(delays)
                logger.log(level, "%s not ready (attempt %d, %s); retrying in %.1f s",
                           subject, attempt, reason, delay)
                await asyncio.sleep(delay)
    except TimeoutError as error:
        raise StartupCheckError(
            f"{subject} did not {goal} within {timeout} s ({attempt} attempts, last: {reason})"
        ) from error
```

`wait_for_cluster_health` keeps its first and last `INFO` lines and calls
`poll_until(..., subject="OpenSearch", goal="report yellow or green",
timeout=..., level=WARNING)` with a check that raises `NotReady("cluster
status red")`. Its warning text, delays and timeout message stay as in
0015, so its tests pass unchanged (the permanent-error message still names
OpenSearch and the status, which is what they match).

One-shot requests in steps 2–3 (read and write the setting, search,
register, deploy, get the registered model) go through a small wrapper that
turns a `TransportError` into `StartupCheckError(f"OpenSearch failed to
{action}: HTTP {status}: {error}")`, chained. They aren't retried by the
step: the cluster is `green` by then, and opensearch-py already retries
connection errors and 502–504.

Step 3, in order:

1. Search: `term` on `name.keyword`, `must_not` `exists` `chunk_number`,
   `size` 10, `_source` `name`, `model_state`, `model_format`,
   `model_content_hash_value`.
2. More than one hit → fail (decision 2).
3. One hit in `REGISTERING` or `DEPLOYING` → `poll_until` on `get_model`
   until the state is something else (`level=INFO`, subject `Embedding model
   <id>`, goal `finish registering or deploying`).
4. One hit → confirm format and hash (decision 1). No hit → register
   `{"name", "version", "model_format": "TORCH_SCRIPT"}`, poll the task to
   `COMPLETED`, read its `model_id`, `get_model`, confirm format and hash;
   the state is now `REGISTERED`.
5. `DEPLOYED` → log `Embedding model <id> is deployed`. `REGISTERED` or
   `UNDEPLOYED` → deploy, poll the task to `COMPLETED`. Any other state
   (`DEPLOY_FAILED`, `PARTIALLY_DEPLOYED`, …) → fail, naming it.
6. `context.embedding_model_id = model_id`; log it.

Task polling (`wait_for_task`): `COMPLETED` returns the task; `CREATED` and
`RUNNING` raise `NotReady(f"task {state}")`; any other state (`FAILED`,
`CANCELLED`, `COMPLETED_WITH_ERROR`) raises `StartupCheckError` with the
task type, model name, state and the task's `error`. Each wait (register
task, deploy task, settling model) gets the full
`EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`, as 6.7 words it ("longest wait
for model register/deploy tasks"); the description becomes "each". Model
and task waits log at `INFO`: a 20 s register is progress, not a fault.

Log lines name the model ID, which is internal to OpenSearch, not personal
data, and never reaches the API (1.2).

---

## Phase 1: `make up` Recreates the api (configuration, checked by commands)

### Overview

`docker compose up -d --build --wait` rebuilt the `api` image after a code
change but left the old container running (0015). Build the image, then
force-recreate only `api` (its dependencies are started if needed, not
recreated), then start anything else. The before and after blocks each run
as one script in one `wsl` call (see Key Discoveries).

### Before (agent runs, records)

The probe is a temporary file in `app/`, which the runtime image copies
(`COPY app ./app`). WSL `bash`, from the repo:

```bash
make up; echo "exit $?"
docker compose ps --format '{{.Service}} {{.State}}'
docker inspect nevis-opensearch-1 nevis-ollama-1 --format '{{.Name}} {{.Id}} {{.State.StartedAt}}'
date +%s > app/stale_probe.txt; cat app/stale_probe.txt
make up; echo "exit $?"
docker inspect nevis-api-1 --format 'container image {{.Image}}'
docker image inspect nevis-search-api:runtime --format 'tagged image    {{.Id}}'
docker compose exec -T api cat /app/app/stale_probe.txt; echo "exit $?"
```

Expected: the second `make up` exits 0, the container's image differs from
the tagged image, and the `cat` fails (`No such file`, non-zero): the old
code is still running. If Compose does recreate it this time, record that
as it is and go on; the change is still made.

### Change

**File**: `Makefile`

```make
up:
	docker compose build api
	docker compose up -d --wait --force-recreate api
	docker compose up -d --wait
```

`make help` and the README's targets table keep their wording ("Build the
api image and start the stack…"); the README's "Running the stack" line
gains "recreates the api container, so code changes take effect". Design
6.6's `make up` row: "Build `api`, recreate its container and start the
stack (opensearch, ollama, api), waiting until opensearch and ollama are
healthy / stop it".

### After (agent runs, records)

```bash
date +%s > app/stale_probe.txt; cat app/stale_probe.txt
make up; echo "exit $?"
docker inspect nevis-api-1 --format 'container image {{.Image}}'
docker image inspect nevis-search-api:runtime --format 'tagged image    {{.Id}}'
docker compose exec -T api cat /app/app/stale_probe.txt; echo "exit $?"
docker inspect nevis-opensearch-1 nevis-ollama-1 --format '{{.Name}} {{.Id}} {{.State.StartedAt}}'
docker compose logs api 2>&1 | tail -3
rm app/stale_probe.txt
make up; echo "exit $?"
docker compose exec -T api ls /app/app/stale_probe.txt; echo "exit $?"
make down; echo "exit $?"
make up; echo "exit $?"
docker compose ps --format '{{.Service}} {{.State}}'
git status --porcelain
```

### Success Criteria

#### Automated Verification (agent runs, results recorded):

- [ ] Before: the running container's image isn't the new image, and the
      probe file is missing from it (or the deviation is recorded).
- [ ] After: the container's image equals the tagged image and `cat`
      prints the new timestamp. `opensearch` and `ollama` keep the same
      container IDs and `StartedAt` as before the run.
- [ ] After removing the probe, `make up` recreates the api again and the
      file is gone.
- [ ] From a stopped stack (`make down`), `make up` exits 0 with all three
      services `running`.
- [ ] `git status --porcelain` shows no `app/stale_probe.txt`.

---

## Phase 2: Failing Tests (tested first)

### Overview

Write every test below, run them through `make`, and record the failures
before any production code changes. Run Phase 4's "before" commands too.

### Changes Required

#### 1. Fakes

**File**: `tests/unit/fakes.py` (new); `tests/unit/conftest.py` keeps only
fixtures.

`FakeCluster` grows into a fake of the three APIs the steps call, still
patched onto a real `AsyncOpenSearch` (0015's approach: typed code, no
network):

- `cluster.health`: scripted replies, as now.
- `cluster.get_settings` / `put_settings`: a `settings` dict
  (`{"persistent": {...}, "transient": {...}}`, flat keys) and a list of
  `put_settings` bodies.
- `plugins.ml`: a `FakeMLCommons` with a `models` dict (ID → `name`,
  `model_state`, `model_format`, `model_content_hash_value`), lists of
  `register` bodies, `deploy` model IDs and `search` bodies, and scripted
  task replies per task type (a sequence of states, an exception, or
  `HANG`; last one repeats; default `["COMPLETED"]`). A completed register
  task adds a `REGISTERED` model with `registered_hash` (default: the
  configured hash); a completed deploy task sets the model `DEPLOYED`.
  `get_model` can be scripted with a state sequence (for `DEPLOYING` →
  `DEPLOYED`). `search_models` returns the `models` dict as hits (the query
  itself is asserted on the recorded body, and proved against the real
  cluster in the integration test).
- The default fake has the setting at `"false"` and one `DEPLOYED` model
  with the configured name, format and hash, so the default `STEPS` run
  without writing anything.

The `fake_cluster(*health_replies)` factory keeps its signature; tests set
`settings`, `ml.models` and task scripts on the returned fake. The
implementer may shape the fake differently as long as the tests below read
as described.

#### 2. Settings

**File**: `tests/unit/test_config.py`

- `DEFAULTS` gains `"embedding_model_content_hash":
  "25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"`,
  so `test_defaults_follow_the_design` and
  `test_env_example_lists_every_setting_with_its_default` fail until the
  setting and `.env.example` line exist.
- `test_rejects_a_content_hash_that_is_not_sha256`, parametrized `""`,
  `"abc"`, 63 hex characters, 64 characters with a `g`: one error at the
  variable (`assert_rejected`).
- `test_a_content_hash_is_stripped_and_lower_cased`: `" 25E28…439 "` loads
  as the lower-case hash.

#### 3. Poller and steps

**File**: `tests/unit/test_checks.py`. Same conventions as 0015: delays
patched to 0.01/0.04 s, `Settings(opensearch_startup_timeout_seconds=0.2,
embedding_model_deploy_timeout_seconds=0.2)`, logs from
`app.bootstrap.checks`.

`poll_until`:

- `test_poll_until_returns_the_value_once_ready_logging_each_retry_at_the_given_level`:
  a check raising `NotReady("RUNNING")` twice then returning `42`, with
  `level=INFO`: returns `42`, two `INFO` records naming the subject,
  attempts 1 and 2 and `RUNNING`, no `WARNING`.
- The 0015 `wait_for_cluster_health` tests stay unchanged and keep passing:
  they prove the extraction kept the health step's behaviour.

Step 2, `ensure_ml_node_setting`:

- `test_the_ml_setting_is_set_when_missing`: no value → one
  `put_settings` with `{"persistent":
  {"plugins.ml_commons.only_run_on_ml_node": False}}`, an `INFO` record
  saying it was set.
- `test_the_ml_setting_already_false_is_not_written`, parametrized
  persistent / transient `"false"`: no `put_settings`, an `INFO` record
  saying it was found. **AC5.**
- `test_the_ml_setting_set_to_true_stops_startup`, parametrized persistent
  / transient `"true"` (and transient `"true"` over persistent `"false"`):
  `StartupCheckError` naming the setting; no `put_settings`.
- `test_an_opensearch_error_while_reading_the_setting_stops_startup`:
  `get_settings` raises `TransportError(500, …)` → `StartupCheckError`
  naming the action and 500, chained.

Step 3, `ensure_embedding_model`:

- `test_a_deployed_model_is_used_as_it_is`: one `DEPLOYED` model → no
  register, no deploy; `context.embedding_model_id` is its ID; an `INFO`
  record names it. **AC2 (unit side).**
- `test_a_registered_model_is_deployed_not_registered_again`,
  parametrized `REGISTERED` / `UNDEPLOYED`: one deploy of that ID, no
  register, the deploy task polled to `COMPLETED`, the ID on the context.
  **AC3.**
- `test_a_missing_model_is_registered_then_deployed`: no model → one
  register with exactly `{"name": <name>, "version": "1.0.2",
  "model_format": "TORCH_SCRIPT"}`, the task polled (`RUNNING`,
  `COMPLETED`), then one deploy of the new ID, polled; the ID on the
  context; `INFO` records for registering and deploying. **AC1 (unit
  side).**
- `test_a_model_that_is_deploying_is_waited_for_not_deployed_again`:
  `get_model` scripted `DEPLOYING`, `DEPLOYING`, `DEPLOYED` → no deploy, no
  register, ID on the context. (Discovery: deploying it would fail with
  "Duplicate deploy model task".)
- `test_a_model_that_is_registering_is_waited_for_then_deployed`:
  `REGISTERING`, `REGISTERED` → one deploy, no register.
- `test_a_failed_task_stops_startup`, parametrized register / deploy: the
  task ends `FAILED` with an `error` → `StartupCheckError` naming the task
  type, `FAILED` and the error text; after a failed register, no deploy.
  **AC4.**
- `test_a_task_that_never_completes_stops_startup_after_the_timeout`,
  parametrized register / deploy, task `RUNNING` forever →
  `StartupCheckError` naming the timeout setting's value; within 1 s.
  **AC4.**
- `test_a_task_request_that_hangs_is_bounded_by_the_timeout`: `get_task`
  `HANG` → `StartupCheckError` within 1 s. **AC4.**
- `test_task_polling_retries_a_server_error`: `get_task` raises
  `TransportError(503, …)`, then `COMPLETED` → passes.
- `test_a_model_that_never_settles_stops_startup_after_the_timeout`:
  `DEPLOYING` forever → `StartupCheckError`.
- `test_a_model_in_another_state_stops_startup`, parametrized
  `DEPLOY_FAILED`, `PARTIALLY_DEPLOYED`: `StartupCheckError` naming the
  state and the ID; no register, no deploy. (Epic AC: model `FAILED`.)
- `test_a_found_model_of_another_version_or_format_stops_startup`,
  parametrized: the 1.0.1 `TORCH_SCRIPT` hash; the 1.0.2 `ONNX` hash with
  format `ONNX` → `StartupCheckError` naming the ID, the hash found, the
  expected hash and `EMBEDDING_MODEL_CONTENT_HASH`; no deploy. **Open
  question 1.**
- `test_a_newly_registered_model_with_another_hash_stops_startup_before_deploying`:
  `registered_hash` set to the 1.0.1 hash → `StartupCheckError`; one
  register, no deploy. **Open question 1.**
- `test_two_models_with_the_configured_name_stop_startup`: two models →
  `StartupCheckError` listing both IDs; no register, no deploy. **Open
  question 2.**
- `test_the_model_is_looked_up_by_exact_name_without_chunks`: the recorded
  search body has `term` `name.keyword` = the configured name and `must_not`
  `exists` `chunk_number`.
- `test_an_opensearch_error_while_registering_stops_startup`:
  `register_model` raises `RequestError(400, …)` → `StartupCheckError`
  naming registering and 400, chained.

Runner:

- Replace `test_cluster_health_is_the_first_step` with
  `test_the_steps_follow_the_design_order`: `STEPS ==
  (wait_for_cluster_health, ensure_ml_node_setting,
  ensure_embedding_model)`.
- `test_the_context_has_no_model_id_until_step_3_sets_it`:
  `StartupContext(settings, client).embedding_model_id is None`.

#### 4. Lifespan

**File**: `tests/unit/test_main.py`

- Imports move to `tests.unit.fakes`.
- `test_create_app_runs_the_default_steps`: with the default fake, health
  is called once, nothing is written (`put_settings`, register and deploy
  lists empty). It fails today only on the import.

#### 5. Integration

**File**: `tests/integration/test_embedding_model.py` (new). It runs before
`test_startup_check.py` (file order), so the later full-lifespan test finds
the model and adds no registration. Each test opens a real
`AsyncOpenSearch(hosts=[Settings().opensearch_url])` with `async with` and
calls the three steps directly (not `STEPS`, which later tickets extend
with Ollama and index steps).

- Fixture `without_the_embedding_model`: undeploys and deletes every model
  with the configured name, and clears the setting (`put_settings` with
  `null`), so the test starts from an empty cluster even if `nevis-test`
  was reused. On a fresh `make test-integration` it finds nothing to do.
- `test_an_empty_cluster_gets_the_setting_and_a_deployed_model`
  (uses the fixture): after the three steps, the persistent setting is
  `"false"`; exactly one model has the configured name, `DEPLOYED`, with the
  configured hash; `context.embedding_model_id` is its ID; the logs show it
  was registered and deployed. **AC1.**
- `test_a_second_run_registers_and_deploys_nothing`: runs the steps once
  (so it passes alone too), takes the model IDs with the name and the IDs of
  all ML tasks (`search_tasks`, `size` 100), runs the steps again with a new
  context, then compares: same model IDs (count 1), same task IDs, same
  `embedding_model_id`; the second run's logs say the setting and model were
  found. **AC2.**

Expect about 40 s of register and deploy, plus the 90 MB download, on each
`make test-integration` (fresh volume). The whole suite takes about a
minute longer.

### Tests → acceptance criteria

| Test | Criterion |
|---|---|
| `test_an_empty_cluster_gets_the_setting_and_a_deployed_model` (integration) | AC1 |
| `test_a_missing_model_is_registered_then_deployed`, `test_the_ml_setting_is_set_when_missing` | AC1, unit side |
| `test_a_second_run_registers_and_deploys_nothing` (integration) | AC2 |
| `test_a_deployed_model_is_used_as_it_is`, `test_a_model_that_is_deploying_is_waited_for_not_deployed_again` | AC2, unit side; the redeploy after a restart |
| `test_a_registered_model_is_deployed_not_registered_again[REGISTERED, UNDEPLOYED]`, `test_a_model_that_is_registering_is_waited_for_then_deployed` | AC3 |
| `test_a_failed_task_stops_startup[register, deploy]`, `test_a_task_that_never_completes_stops_startup_after_the_timeout[register, deploy]`, `test_a_task_request_that_hangs_is_bounded_by_the_timeout`, `test_a_model_that_never_settles_stops_startup_after_the_timeout` | AC4 |
| `test_task_polling_retries_a_server_error`, `test_poll_until_returns_the_value_once_ready_logging_each_retry_at_the_given_level` | requirement "poll each task"; ADR-0008 bounded, logged retries |
| `test_the_ml_setting_already_false_is_not_written[persistent, transient]` | AC5 |
| `test_the_ml_setting_set_to_true_stops_startup` | decision on row 2 |
| `test_a_found_model_of_another_version_or_format_stops_startup`, `test_a_newly_registered_model_with_another_hash_stops_startup_before_deploying`, hash tests in `test_config.py` | open question 1; AC7's design statement |
| `test_two_models_with_the_configured_name_stop_startup` | open question 2 |
| `test_a_model_in_another_state_stops_startup` | epic AC "model `FAILED`" |
| `test_the_model_is_looked_up_by_exact_name_without_chunks` | requirement "look the model up by `EMBEDDING_MODEL_NAME`" |
| `test_an_opensearch_error_while_reading_the_setting_stops_startup`, `test_an_opensearch_error_while_registering_stops_startup` | ADR-0008 clear error |
| `test_the_context_has_no_model_id_until_step_3_sets_it`, the ID assertions above | requirement "model ID kept for later steps" |
| `test_the_steps_follow_the_design_order` | 1.2 order |
| `test_create_app_runs_the_default_steps` | the lifespan runs the new steps |
| Phase 4 commands | AC6 (`make up` reuses the 0009 model) |
| Phase 3 design edit | AC7 |

### Commands (agent runs, records)

```bash
make test-unit
make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools'
make test-integration
make lint
```

Expected:

- `make test-unit`: interrupted at collection with
  `ModuleNotFoundError: No module named 'tests.unit.fakes'` or
  `ImportError: cannot import name 'ensure_ml_node_setting'` (exit 2).
- The second run: `test_config.py`'s new and changed tests fail (no
  setting, `.env.example` lacks it); the collection errors remain; every
  other existing test passes (exit 1).
- `make test-integration`: pytest collects all of `tests/` before `-m`, so
  it stops at the same collection error (as in 0015), and is re-run with
  `--continue-on-collection-errors` the same way:
  `test_embedding_model.py` errors on the import, the three existing tests
  pass (exit 1 or 2; recorded either way).
- `make lint` may fail only on `I001` for the missing imports (as in 0014,
  0015); recorded either way.

### Success Criteria

#### Automated Verification:

- [ ] The red runs above are recorded with their output and exit codes.
- [ ] `git status --porcelain app/` is empty (no production code yet).

#### Before state for Phase 4 (agent runs, records)

- [ ] Phase 4's commands, run now: the `api` log has no `setting` or
      `Embedding model` line, and the wrong-hash override leaves the `api`
      running.

---

## Phase 3: Steps 2 and 3, Settings and Documentation (implementation)

### Overview

Write the code until every Phase 2 test passes, then `make check` and
`make test-integration`. Then the documentation.

### Changes Required

#### 1. Setting

**File**: `app/config.py`

```python
Sha256 = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[0-9a-f]{64}$")
]

class Settings(BaseSettings):
    ...
    embedding_model_content_hash: Sha256 = (
        "25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"
    )
```

**File**: `.env.example`: `EMBEDDING_MODEL_CONTENT_HASH=25e28…439` after
`EMBEDDING_MODEL_VERSION`.

#### 2. Startup steps

**File**: `app/bootstrap/checks.py`, as in the Implementation Approach:
`NotReady`, `poll_until`, `wait_for_cluster_health` on top of it, the
request wrapper, `ensure_ml_node_setting`, `ensure_embedding_model` with
`wait_for_task`, `StartupContext.embedding_model_id: str | None = None`,

```python
STEPS: tuple[Step, ...] = (wait_for_cluster_health, ensure_ml_node_setting, ensure_embedding_model)
```

Constants: `ML_NODE_SETTING = "plugins.ml_commons.only_run_on_ml_node"`,
`MODEL_FORMAT = "TORCH_SCRIPT"`. The `opensearch-py` methods return `Any`,
so responses are read with explicit `str(...)`/dict access and strict mypy
stays clean without casts where possible. The sketch is a guide; the
implementer keeps what the tests pin and may simplify.

Error messages say what to do, for example:

- `Found 2 models named huggingface/…: <id> (DEPLOYED), <id> (REGISTERED).
  Expected one: delete the extras, or reset the stack with make clean.`
- `Embedding model <id> has content hash c15f…, expected 25e2…
  (EMBEDDING_MODEL_CONTENT_HASH for version 1.0.2, TORCH_SCRIPT). Set the
  hash that matches EMBEDDING_MODEL_VERSION, or remove the model.`
- `Cluster setting plugins.ml_commons.only_run_on_ml_node is true; this
  single-node cluster needs false. Change or remove it.`

#### 3. README

`Startup check` section: the api now also sets the ML Commons setting if
it's missing, and finds, registers and deploys the embedding model
(about 40 s and a 90 MB download on first start; `make logs` shows each
task). It confirms the model by `EMBEDDING_MODEL_CONTENT_HASH`; to change
the model, change name, version and hash together (the hash is in the
model's `config.json` in the pretrained list), then `make clean`. It stops
on a failed task, a timeout, a wrong hash, or two models with the name.
After an OpenSearch restart, ML Commons redeploys the model itself and the
api waits for it. "Running the stack": `make up` recreates the api
container, so code changes take effect.

#### 4. Design

**File**: `meta/research/2026-12-01-search-api-architecture.md`
(AC7; under `/orchestrate` the edits are listed in the end summary)

- **1.2 row 2**, failure column: `set to true (transient or persistent):
  fail, the app doesn't overwrite it`.
- **1.2 row 3**, replacing the note "how the configured pretrained version
  is confirmed is decided in 0016…":
  - Resource: `Embedding model, looked up by exact name. It must be
    TORCH_SCRIPT with model_content_hash_value equal to
    EMBEDDING_MODEL_CONTENT_HASH (the hash in the pretrained model's
    config.json for EMBEDDING_MODEL_VERSION), since ML Commons'
    model_version is its own counter`.
  - Missing: `register (name, version, TORCH_SCRIPT), confirm the hash,
    deploy, polling each task`.
  - Exists: `DEPLOYED → use it; REGISTERED or UNDEPLOYED → deploy;
    REGISTERING or DEPLOYING (ML Commons redeploys by itself after a
    restart) → wait until it settles`.
  - Fail: `register/deploy task FAILED, or a timeout; another hash or
    format; any other state; more than one model with the name`.
- **1.2 "Concurrent starts"**: a race that registers twice leaves two
  models with the name, and the next start fails until one is deleted
  (decided in 0016).
- **6.6**: the `make up` row (Phase 1).
- **6.7**: a row `EMBEDDING_MODEL_CONTENT_HASH` | `25e28…439` | `SHA-256
  of the pretrained model for EMBEDDING_MODEL_VERSION (TORCH_SCRIPT), from
  its config.json; confirms a found model is that version`. The
  `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` purpose becomes "Longest wait for
  each model register/deploy task".
- **8.7**: `For a few seconds after OpenSearch restarts, ML Commons
  reports the model DEPLOYED before it redeploys it; the startup check
  accepts it, and an embedding request in that window fails with 503.`

### Success Criteria

#### Automated Verification:

- [ ] `make test-unit` passes (exit 0).
- [ ] `make check` passes: lint, strict mypy, unit and component tests,
      coverage at least 90% (exit 0).
- [ ] `make test-integration` passes: the two new tests and the three
      existing ones (exit 0). AC1, AC2.
- [ ] `grep -n "decided in 0016" meta/research/2026-12-01-search-api-architecture.md`
      finds only the "Concurrent starts" line, not row 3. AC7.

---

## Phase 4: `make up` Reuses the Dev Model; a Wrong Hash Stops the api (commands)

### Overview

AC6 and the container-level failure path have no unit test. Run before
(in Phase 2) and after Phase 3, each time as one script. The dev stack must
be up and the model settled before the snapshot (the `sleep 30` lets ML
Commons finish its own redeploy if the first `make up` started OpenSearch;
its task then predates the snapshot), so the only change in the run is the api: the
fixed `make up` doesn't restart OpenSearch, so ML Commons creates no
redeploy task.

### Commands

```bash
OS=http://127.0.0.1:9200
make up; echo "exit $?"
sleep 30
until curl -s $OS/_plugins/_ml/models/s1MdTKIBsNrceW0Dntz3 | grep -q '"model_state":"DEPLOYED"'; do sleep 2; done
curl -s "$OS/_cluster/settings?flat_settings=true"
MODELS='{"size":10,"query":{"bool":{"filter":[{"term":{"name.keyword":"huggingface/sentence-transformers/all-MiniLM-L6-v2"}}],"must_not":{"exists":{"field":"chunk_number"}}}},"_source":["model_state","model_content_hash_value"]}'
TASKS='{"size":100,"query":{"match_all":{}},"_source":false}'
curl -s -XPOST $OS/_plugins/_ml/models/_search -H 'Content-Type: application/json' -d "$MODELS" > /tmp/models-before.json
curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H 'Content-Type: application/json' -d "$TASKS" | python3 -c 'import json,sys; print(sorted(h["_id"] for h in json.load(sys.stdin)["hits"]["hits"]))' > /tmp/tasks-before.txt
make up; echo "exit $?"
sleep 10
docker compose ps api --format '{{.Service}} {{.State}}'
docker compose logs api 2>&1 | grep -E 'app.bootstrap|Application startup'
curl -s -XPOST $OS/_plugins/_ml/models/_search -H 'Content-Type: application/json' -d "$MODELS" | diff - /tmp/models-before.json && echo "models unchanged"
curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H 'Content-Type: application/json' -d "$TASKS" | python3 -c 'import json,sys; print(sorted(h["_id"] for h in json.load(sys.stdin)["hits"]["hits"]))' | diff - /tmp/tasks-before.txt && echo "tasks unchanged"

cat > /tmp/nevis-0016-wrong-hash.yml <<'YML'
services:
  api:
    environment:
      EMBEDDING_MODEL_CONTENT_HASH: c15f0d2e62d872be5b5bc6c84d2e0f4921541e29fefbef51d59cc10a8ae30e0f
YML
docker compose -f docker-compose.yml -f /tmp/nevis-0016-wrong-hash.yml up -d --no-deps --force-recreate api; echo "exit $?"
sleep 15
docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
docker compose logs api 2>&1 | grep -E 'StartupCheckError|Application startup'
rm /tmp/nevis-0016-wrong-hash.yml /tmp/models-before.json /tmp/tasks-before.txt
make up; echo "exit $?"
sleep 10
docker compose ps api --format '{{.Service}} {{.State}}'
docker compose logs api 2>&1 | grep -E 'Startup check passed'
git status --porcelain
```

The wrong hash is MiniLM 1.0.1's, as if `EMBEDDING_MODEL_VERSION` had been
changed to `1.0.1` with its hash, against a cluster that holds 1.0.2.

### Success Criteria

#### Automated Verification (agent runs, results recorded):

- [ ] Before (Phase 2): `make up` exits 0, the api log has no step 2 or
      step 3 line, and with the wrong-hash override the api is still
      `running`.
- [ ] After: `make up` exits 0; the api log shows the cluster `green`, the
      setting found at `false`, `Embedding model s1MdTKIBsNrceW0Dntz3 is
      deployed` (the 0009 model), and `Startup check passed` before
      `Application startup complete`. Models and tasks unchanged. **AC6.**
- [ ] After: with the override, the api is `exited` with code 3; the log
      shows `StartupCheckError` naming `s1MdTKIBsNrceW0Dntz3`, both hashes
      and `EMBEDDING_MODEL_CONTENT_HASH`, then `Application startup failed`.
- [ ] After: the final `make up` brings the api back to `running` with the
      check passed. The dev stack is left that way.
- [ ] `git status --porcelain` lists only the files in "Desired End State",
      this plan and the validation file.

#### Manual Verification:

- [ ] The user sees the decisions on the two open questions and the design
      edits in the end-of-ticket summary.

---

## Testing Strategy

### Unit tests

- `poll_until` once, and the 0015 health tests as its regression suite.
- Step 2: missing, found (persistent and transient), `true`, request error.
- Step 3 against the fake ML Commons: every model state the design names,
  task success, failure, timeout and hang, the hash and two-model
  decisions, the lookup query, request errors. All within well under a
  second each.
- Settings: the hash default, validation and `.env.example`.

### Integration tests

- Against `nevis-test`: an empty cluster gets everything; a second run
  changes nothing (models and tasks compared). The existing full-lifespan
  test then runs on the deployed model.

### Command checks

- `make up` recreates only the api (Phase 1).
- `make up` reuses the dev model and changes nothing in ML Commons; a
  wrong hash stops the api with exit 3 (Phase 4).

## Performance Considerations

- First start on an empty cluster: about 20 s to register (plus the
  download) and 18 s to deploy (0009). Later starts: three or four small
  requests, plus up to ~15 s if ML Commons is redeploying after an
  OpenSearch restart.
- `make test-integration` grows by about a minute (fresh volume each run).
- `make up` now runs three Compose commands; the api is recreated on every
  run (a few seconds), even without a code change.

## Migration Notes

- `.env` files without `EMBEDDING_MODEL_CONTENT_HASH` get the default
  (1.0.2, `TORCH_SCRIPT`), which matches the default version.
- The dev stack's 0009 model is reused as it is (Phase 4).
- `make up` behaves the same except that the api container is always
  recreated.

## References

- Ticket: `meta/tickets/0016-cluster-settings-and-embedding-model.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 6.6,
  6.7, 8.1, 8.5, 8.7)
- Decisions: `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Notes: `meta/notes/2026-12-06-0009-first-make-up-checks.md` (register,
  deploy, `wait_task`), the 0012, 0013 and 0022 notes (model lookup by name
  without chunks)
- 0015: `meta/prs/0015-opensearch-connection-and-startup-check-hook.md`
  (open item, review comments), both review files under `meta/reviews/prs/`,
  `meta/validations/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md`
  (stale api container)
