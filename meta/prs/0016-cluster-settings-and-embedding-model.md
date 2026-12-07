---
date: "2026-12-07T13:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0016"
pr_title: "Cluster Settings and Embedding Model"
status: complete
---

# 0016: Cluster Settings and Embedding Model

## Summary

The startup check gains steps 2 and 3 of design 1.2.

- **Step 2, `ensure_ml_node_setting`:** sets
  `plugins.ml_commons.only_run_on_ml_node` to `false` (persistent) if it's
  missing, leaves it alone if it's already `false`, and stops startup if it
  is `true`, transient or persistent.
- **Step 3, `ensure_embedding_model`:** finds MiniLM by exact name. It
  registers it if missing, waits for a model that is `REGISTERING` or
  `DEPLOYING`, and deploys one that is `REGISTERED` or `UNDEPLOYED`. Before
  any deploy it confirms the model is the configured pretrained version by
  its content hash (`EMBEDDING_MODEL_CONTENT_HASH`) and format
  (`TORCH_SCRIPT`), since ML Commons' `model_version` is its own counter.
  Any other state, a wrong hash or format, a failed task, a timeout, or two
  models with the name stops startup with a clear error. The model ID is
  kept on `StartupContext` for later steps and never reaches the API.

Two supporting changes:

- **`make up` fix:** it now force-recreates the api container after
  building, fixing the stale container 0015 found.
- **`poll_until`:** one bounded, logged retry loop, shared by the health
  step and the task and model waits.

## Changes

### 1. `make up` recreates the api

`Makefile`, `README.md`, design 6.6

- **What:** `up` runs `docker compose build api`, then
  `docker compose up -d --wait --force-recreate api`, then
  `docker compose up -d --wait`. The README and the 6.6 targets table say
  so.
- **Why:** 0015's open item. `up -d --build --wait` rebuilt the image but
  sometimes kept the old container running, so code changes didn't take
  effect.
- **Effect:** every `make up` restarts the api, which reruns the startup
  check. OpenSearch and Ollama keep their containers and data. Re-running
  `make up` during the first start can register the model twice (see 5).

### 2. The shared poller and request wrapper

`app/bootstrap/checks.py`

- **What:**
  - `poll_until(check, subject, goal, within, level)` runs `check` under
    one `asyncio.timeout` and retries on `NotReady` or a transient
    `TransportError`, with 0015's backoff. A permanent HTTP error, or the
    timeout, raises `StartupCheckError` naming the subject.
  - `request(action, call)` turns an OpenSearch error on a one-off call
    into a chained `StartupCheckError` naming the action.
  - `wait_for_cluster_health` now runs on `poll_until`. Its ready line no
    longer shows the attempt number.
- **Why:** 0015 round 1, comment 23: extract the loop when 0016 adds the
  second poller. This ticket adds two more (tasks and models).
- **Effect:** 0017–0020 can poll with `poll_until` and wrap single calls
  in `request`. Both still only know OpenSearch errors; an Ollama poll in
  0020 would need a small change (round 1, suggestion 18).

### 3. Step 2: the ML node setting

`app/bootstrap/checks.py`

- **What:** `ensure_ml_node_setting` reads the flat cluster settings. The
  transient value is read before the persistent one. A missing setting is
  written as persistent `false`. `false` is logged and left alone, and any
  other value stops startup. `ML_NODE_SETTING` is a module constant.
- **Why:** design 1.2 row 2; ML Commons won't run tasks on a single node
  without it. An explicit `true` is treated as a deliberate choice that
  the app shouldn't overwrite (plan decision).
- **Effect:** the `nevis_app` role (8.5) will need permission to read and
  write this setting in deployment.

### 4. Step 3: the embedding model

`app/bootstrap/checks.py`, `app/config.py`, `.env.example`

- **What:**
  - `ensure_embedding_model` searches `name.keyword` (excluding chunk
    documents). It then follows the states above, through
    `register_model`, `deploy_model`, `wait_for_task` and `wait_for_model`
    (both bounded by `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`) and
    `confirm_model`.
  - The error for two models and the error for another state give the
    fix: the `_deploy` call for a failed deploy, and otherwise
    `removal_steps` (undeploy, then `DELETE`). `make clean` is offered only
    as a last resort that deletes all data.
  - On success it sets `context.embedding_model_id` and logs
    `Embedding model <id> is deployed`.
  - New setting `EMBEDDING_MODEL_CONTENT_HASH` (`Sha256`: stripped,
    lower-cased, 64 hex characters), defaulting to the 1.0.2
    `TORCH_SCRIPT` hash `25e28589…ab439`.
- **Why:**
  - The hash answers the ticket's first open question.
  - The second open question is answered by failing on two models, not
    picking one.
  - Nothing is deleted automatically (ADR-0008).
- **Effect:**
  - `StartupContext.embedding_model_id` is what 0017's ingest pipeline and
    the search pipeline will use.
  - Changing the model now means changing name, version and hash together,
    then `make clean` (README).
  - The first start downloads about 90 MB and takes about 40 s longer.

### 5. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **README:** the startup-check section lists the three steps, what
    stops each, and how to change the model. The errors for two models and
    for another state give the fix; a failed task or a timeout reports what
    failed. A new warning says not to re-run `make up` until
    `Startup check passed` appears.
  - **Design 1.2:**
    - row 2 adds the `true` case, and row 3 states the hash check and every
      state;
    - "Concurrent starts" records the two-model outcome;
    - a new "Interrupted first start" explains the gap and why tasks and
      the model group can't close it, and covers a model left
      `REGISTERING` by an OpenSearch restart.
  - **Design 6.6:** the `make up` row. **6.7:** adds
    `EMBEDDING_MODEL_CONTENT_HASH`, and says the deploy timeout also bounds
    the settle wait.
  - **Design 8.7:** two known limitations: the brief `DEPLOYED` window
    after an OpenSearch restart, and the duplicate or stuck registration.
- **Why:** row 3 still said "decided in 0016" (AC7), and the two review
  rounds found the gaps the new text records.
- **Effect:** none on code.

### 6. Tests

`tests/unit/fakes.py` (new), `tests/unit/conftest.py`,
`tests/unit/test_checks.py`, `tests/unit/test_config.py`,
`tests/unit/test_main.py`, `tests/integration/test_embedding_model.py`
(new)

- **What:**
  - **Fakes:** move from `conftest.py` into `fakes.py` (0015 round 1,
    comment 15). `FakeCluster` gains settings reads and writes and a
    `FakeMLCommons` with scripted models, tasks and states. The fakes stay
    patched onto a real `AsyncOpenSearch`.
  - **Unit tests, with fakes:**
    - the step order, and a model ID set only by step 3;
    - `poll_until` and its log level;
    - every setting case;
    - deployed, registered, missing, deploying and registering models;
    - a failed task, a task that never completes or hangs, and a server
      error while polling;
    - a model that never settles, another state, or a wrong hash or
      format (found or newly registered);
    - two models, the exact lookup, and OpenSearch errors.
  - **Config tests:** the hash validator.
  - **`test_main`:** the default steps write nothing on a ready fake
    cluster.
  - **Integration (`nevis-test`):** an empty cluster gets the setting and
    one deployed model with the configured hash. A second run changes no
    model or task and keeps the same model ID.
- **Effect:** 100 unit, 3 component and 5 integration tests, with 100%
  coverage. 0017+ can reuse the fakes.

### 7. Plan, validation and reviews

- **Plan** `meta/plans/2026-12-07-0016-cluster-settings-and-embedding-model.md`:
  `complete`, with its last item ticked.
- **Validation** `meta/validations/2026-12-07-0016-cluster-settings-and-embedding-model.md`:
  every command and its output.
- **Reviews:** the two files under `meta/reviews/prs/`.
- **Ticket** 0016: `done`, all criteria ticked.

## Tests and validation

All commands ran in WSL Ubuntu through `make` (or `docker compose` for
container checks). They are recorded with their exit codes in the
validation file, except this walkthrough's run, shown below.

**`make up` before and after (Phase 1).** With the old recipe, a second
`make up` after changing a probe file built a new image (`9675cdcb…`) but
left the container on the old one (`49234050…`), showing the old
timestamp. That reproduces 0015's stale container on Compose v2.38.2.
With the new recipe:

- the container's image equals the tagged image after each run;
- the probe shows the new value, then is gone once removed;
- `opensearch` and `ollama` keep their container IDs and start times;
- from a stopped stack, `make up` starts all three.

**Red run (Phase 2).** Before any change under `app/`:

- `make test-unit` stopped at collection (`NotReady` and
  `ensure_embedding_model` don't exist yet).
- With `--continue-on-collection-errors`: the 7 new and changed config
  tests failed and 47 passed. The three existing integration tests passed,
  and the new module failed to import.
- `make lint` failed on a `SIM300` in the new step-order test, which was
  rewritten before Phase 3.

**Green runs.**

| When | Unit | `make check` | `make test-integration` |
|---|---|---|---|
| Phase 3 | 100 passed | 103 passed, 100% | 5 passed |
| Round 1 fixes | 3 failed, 97 passed (red), then green | 103 passed, 100% | 5 passed |
| This walkthrough, after the last commit | | 103 passed, 100%, exit 0 | 5 passed, exit 0 |

Lint and strict mypy (24 source files) passed in every `make check`.
This walkthrough's run, after the round 2 text edits (answers round 2,
suggestion 11):

```
$ make check 2>&1 | tail -40
All checks passed!
24 files already formatted
Success: no issues found in 24 source files
TOTAL     197      0     36      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
====================== 103 passed, 5 deselected in 9.72s =======================
exit=0

$ make test-integration 2>&1 | tail -40
tests/integration/test_embedding_model.py ..                             [ 40%]
tests/integration/test_stack.py ..                                       [ 80%]
tests/integration/test_startup_check.py .                                [100%]
====================== 5 passed, 103 deselected in 44.09s ======================
exit=0
```

**Integration (AC1, AC2).** Every run starts `nevis-test` from empty
volumes:

- the first test registers and deploys MiniLM, with the setting written;
- the second run adds no model or task and keeps the model ID.

**Dev stack reuse (AC6, Phase 4).** Before the change, the api log had only
step 1. After it, `make up` logged:

- the cluster `green`;
- the setting already `false`;
- `Embedding model s1MdTKIBsNrceW0Dntz3 is deployed` (the model 0009
  registered);
- `Startup check passed`.

The model search (`_version`, `_seq_no`) and the task IDs were the same
before and after.

**Wrong hash.** With the 1.0.1 hash in a throwaway override, the api
exited 3 with:

> Embedding model s1MdTKIBsNrceW0Dntz3 is TORCH_SCRIPT with content hash
> 25e2…, expected TORCH_SCRIPT with c15f…

The error also named `EMBEDDING_MODEL_CONTENT_HASH`. Before the change,
the same override left the api running. A plain `make up` restored it.

**Probe of ML task fields (round 1, major 1).** On a throwaway cluster, a
register call was watched every 0.2 s:

- The model group exists at 0.55 s, and the model document at about 2.2 s
  (`REGISTERING`).
- Until it completes, the `REGISTER_MODEL` task holds only type, state,
  `TEXT_EMBEDDING`, worker node and timestamps. Tasks for two different
  models look the same.
- After a node restart mid-register, both tasks stay `CREATED` and the
  model stays `REGISTERING` for good.

## Review

Two rounds, over the correctness, test-coverage, code-quality, standards,
architecture, documentation and safety lenses.

### Round 1: COMMENT, 1 major, 13 minor, 10 suggestions

`meta/reviews/prs/0016-cluster-settings-and-embedding-model-review-1.md`

**Major 1:** an interrupted first registration can leave two models.
Resolved by documentation (`4e892cf`). The probe shows an in-flight
register task can't be tied to the configured model, and a dead task looks
like a live one, so no code can wait on it safely. The gap is in design
1.2 ("Interrupted first start") and 8.7. Round 2 judged this sound.

Fixed (`4e892cf`, `6099c47`):

- **Minor 2:** the two-models error now leads with the targeted undeploy
  and `DELETE`, with `make clean` as a last resort that names the data it
  deletes.
- **Minor 3:** the other-state error suggests `_deploy` first. The
  timeout hint is documented (round 2, minor 3).
- **Minors 12, 13:** the README and 6.7 say the deploy timeout also bounds
  the settle wait, and the README lists a model in another state.
- **Minor 14:** the validation narrative explains the second SIM300 run.
- **`removal_steps`** gives both errors one undeploy-then-`DELETE` order.

Left as comments:

- **4. A model stuck in `REGISTERING`.** Confirmed by the probe, and now
  documented with its fix (round 2, minor 3).
- **5. No settle wait after a new registration.** The probe shows the
  document is `REGISTERED` when the task completes.
- **6. The retry message escapes `%` into the format string.** Works and
  is tested. 6.5 decides the log format.
- **7. `wait_for_task` names the embedding model.** It is the only ML task
  for now; generalise it when another step polls tasks.
- **8. The helper name `request`.** Kept; it's module-local, and its
  wording names the action.
- **9. Both timeouts set to 0.2 s in tests.** Each wait reads its setting
  in one place; split the values in a later test tidy.
- **10. The format check isn't tested on its own.** A format change also
  changes the hash; the check is a cheap guard.
- **11. The integration test bypasses the `opensearch_url` fixture.** Move
  the client fixture to the integration conftest when 0017 needs it.
- **15. `DEPLOY_FAILED` is final.** It matches the approved "other state:
  fail" design, and the error now suggests `_deploy`.
- **16. `ensure_embedding_model` does several things.** It is still short;
  split it with 17.
- **17. `checks.py` holds every resource.** Move each resource's step to
  its own module when 0017–0020 add theirs.
- **18. `poll_until` knows only OpenSearch errors.** Change it when 0020
  polls Ollama.
- **19. `--no-deps` on the recreate.** Phase 1 showed OpenSearch and
  Ollama keep their containers on this Compose.
- **20. The integration test runs the full `STEPS`.** This is on purpose
  (`c2d1c11`): it runs the app's real order, as 0015's test does.
- **21. The model query is copied into the integration test.** It is kept
  independent on purpose.
- **22. The fakes script errors and replies three ways.** Test-only; tidy
  when 0017 extends them.
- **23. Only two `request()` error paths are tested.** They share one
  wrapper, which is fully covered.
- **24. The fakes hard-code the model name and hash.** They are test
  constants that match the defaults on purpose.

### Round 2: COMMENT, no critical or major, 8 minor, 3 suggestions

`meta/reviews/prs/0016-cluster-settings-and-embedding-model-review-2.md`

The round 1 fixes were confirmed correct and test-first.

Fixed in this walkthrough (text only):

- **Minors 1, 2, 6, 7:**
  - 1.2 and 8.7 now name the real trigger: a start that searches before
    the model document exists, about 2 s after the register call, most
    likely `make up` re-run during the first start;
  - a register timeout doesn't cause it;
  - it's the start after the re-registration that stops;
  - the model group was ruled out because it survives a model delete;
  - the README warns not to re-run `make up` during the first start.
- **Minor 3:** 1.2 and 8.7 record that an OpenSearch restart mid-register
  leaves the model `REGISTERING` for good; later starts time out, and the
  fix is the targeted undeploy and delete.
- **Minor 4:** the README no longer says every error gives the fix.
- **Suggestion 11:** the `make check` and `make test-integration` run
  above, after the last commit.

Left as comments:

- **3 (code half). No hint on the settle-timeout error.** The case and its
  fix are documented in 1.2, 8.7 and the README's failure text. A code
  change would need a new test cycle.
- **5. "Keep one" doesn't say which.** Rare. 1.2 explains the case, and the
  error lists each model's state and hash.
- **8. The never-settles test matches only the model ID.** It still fails
  if the wait is removed; tighten it in a later test tidy.
- **9. The wrong-hash error doesn't use `removal_steps`.** Its main advice
  is to fix the hash setting, not remove the model.
- **10. No test checks the `make clean` warning.** The ordering test
  already pins where `make clean` appears.

## Commits on the branch

| Commit | Message |
|---|---|
| `ef3f6b1` | Add plan for ticket 0016: cluster settings and embedding model |
| `38c306b` | Make make up recreate the api container after a rebuild |
| `4b04b97` | Add failing tests for the ML setting and embedding model steps (ticket 0016) |
| `b14a5da` | Add the ML Commons setting and embedding model startup steps (ticket 0016) |
| `c2d1c11` | Reuse the app's step list and setting name in 0016 tests |
| `4e892cf` | Address round 1 review of ticket 0016 |
| `6099c47` | Share the model removal steps between the two 0016 error messages |

This walkthrough's commit adds this document and the round 2 review, makes
the round 2 text fixes, and closes the ticket and the plan.
