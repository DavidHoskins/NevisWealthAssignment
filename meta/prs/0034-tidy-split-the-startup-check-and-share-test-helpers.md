---
date: "2026-12-08T19:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0034"
pr_title: "Tidy: Split the Startup Check and Share Test Helpers"
status: complete
---

# 0034: Tidy: Split the Startup Check and Share Test Helpers

**Stacked branch.**
`ticket/0034-tidy-split-the-startup-check-and-share-test-helpers` is based
on `base/after-0028`, not `master`, and merges into `base/after-0028`.
Tickets 0026 and 0028 are unmerged pending the user (see
`meta/notes/unattended-run-log.md`). This is the tidy ticket of epic 0031
(step 3), before any step 3 code.

## Summary

- **`app/bootstrap/checks.py` is split** into `context.py`, `runner.py`,
  `opensearch.py` and a `steps/` package with one module per resource.
  Every function, constant and message moved unchanged, apart from the two
  changes below.
- **`StartupContext.ollama` is required**, so step 7 and `check_ollama`
  lose their `None` branches; mypy rejects a context without an Ollama
  client.
- **One reworded message:** the pipeline step's missing-model-ID error
  says "which the embedding model step sets", not "step 3".
- **No bootstrap internals outside `app/bootstrap`:** `/health` imports the
  context, `READY_STATUSES` and `NotReady` from non-step modules. Only
  `main.py` imports `STEPS`, from the `steps` package.
- **Tests share one home for their helpers:** `tests/fakes.py`,
  `tests/logs.py`, a unit conftest, and one integration `run_steps` /
  `startup_context` fixture. The 0016–0021 test tidies are done.
- **`start_period: 40m`** for the api's compose health check, covering
  the 32-minute worst case of the default timeouts plus margin.
- **Deviations from the plan:** `test_main.py`'s two asserts were removed
  with the green code rather than the red tests (otherwise the red
  `make typecheck` fails); simplify moved the context factory alias to
  `tests/fakes.py` as `ContextFactory` instead of `MakeContext` in
  `tests/integration/helpers.py`.

## Changes

### 1. The startup check, split by resource

`app/bootstrap/checks.py` (deleted), `app/bootstrap/context.py`,
`runner.py`, `opensearch.py`, `steps/__init__.py`,
`steps/{cluster,embedding_model,pipelines,indices,summary_model}.py`
(new)

- **What:** the new layout:

  ```
  app/bootstrap/
  ├── context.py         StartupContext
  ├── runner.py          Step, run_startup_check, poll_until, request,
  │                      retry_delays, StartupCheckError, NotReady
  ├── opensearch.py      READY_STATUSES
  ├── steps/
  │   ├── __init__.py    STEPS, in the order of design 1.2
  │   ├── cluster.py     cluster health and settings (ML_NODE_SETTING,
  │   │                  AUTO_CREATE_SETTING)
  │   ├── embedding_model.py
  │   ├── pipelines.py
  │   ├── indices.py
  │   └── summary_model.py
  ├── indices.py, ollama.py, pipelines.py   (unchanged)
  ```

  Dependencies run one way: context → runner → steps → `steps/__init__`
  → `main.py`. `STEPS` lives in `steps/__init__.py` so the runner doesn't
  import the steps.
- **Why:** `checks.py` held every step in about 540 lines (0016 and 0018
  reviews). Step 3's repositories and services will import the startup
  context, so it moves out of the step code before they arrive (ticket,
  design 6.1).
- **Effect:** each module has its own `logging.getLogger(__name__)`, so
  logger names follow the modules. The `Startup check passed` line's
  `logger` was `app.bootstrap.checks` and is now `app.bootstrap.runner`;
  step lines log under `app.bootstrap.steps.<resource>`. Anything that
  filters on `app.bootstrap` still matches. Design 6.1 shows the layout and
  6.2 states the import rule.

### 2. The required Ollama client and the reworded message

`app/bootstrap/context.py`, `steps/summary_model.py`, `steps/pipelines.py`,
`app/services/health.py`, `tests/unit/test_main.py`

- **What:** `ollama: httpx.AsyncClient` with no default, before
  `embedding_model_id`. `ensure_summary_model` and `check_ollama` drop
  their `None` checks. The pipeline message names the embedding model step
  instead of "step 3".
- **Why:** the 0020 simplify follow-up; the only constructor
  (`app/main.py`) already passed the client, so the branches were dead.
  The 0017 review asked for messages that name a resource, not a number.
- **Effect:** every `StartupContext(...)` must pass an Ollama client.

### 3. Importers

`app/main.py`, `app/api/dependencies.py`, `app/api/routes/health.py`,
`app/services/health.py`

- **What:** imports point at `context`, `runner`, `opensearch` and
  `steps`.
- **Why:** AC1; `/health` no longer reaches into step internals.
- **Effect:** step 3's code imports the context from
  `app.bootstrap.context`.

### 4. Compose and documentation

`docker-compose.yml`, `README.md`,
`meta/research/2026-12-01-search-api-architecture.md`

- **What:** `start_period: 40m` (was `20m`). Design 8.3 and the README
  derive it: 120 s for cluster health + three 300 s model waits + the
  900 s pull = 1,920 s, 32 minutes, plus margin for the requests between
  the waits and the api's own start. Design 6.1 and 6.2 match the new
  layout.
- **Why:** 0030 review: `20m` was under the worst-case first start.
- **Effect:** a normal start is not slower (the api is healthy at the
  first passing check). Whoever raises the timeouts raises `start_period`
  too.

### 5. Tests

`tests/fakes.py` (moved from `tests/unit/fakes.py`), `tests/logs.py`,
`tests/unit/conftest.py`, `tests/integration/helpers.py` (new),
`tests/conftest.py`, `tests/integration/conftest.py`,
`tests/unit/test_checks.py` (deleted), `tests/unit/test_runner.py`,
`tests/unit/test_context.py`, `tests/unit/steps/test_{cluster,embedding_model,pipelines,indices,summary_model,order}.py`
(new or moved), and the integration and `/health` tests

- **What:**
  - The shared fakes move to `tests/fakes.py`, with one `tags()` helper
    instead of three and one way to script replies (`Script`). The
    context factory type `ContextFactory` lives there too.
  - `tests/logs.py` has one `records` / `messages` helper, filtered on
    `app.bootstrap`, replacing the `messages(caplog)` and `records` copies.
  - A new `tests/unit/conftest.py` holds `short_delays`, `short_timeout`,
    `make_context` and `logs`.
  - The integration conftest has one `startup_context` / `run_steps`
    fixture; `run_steps` runs the OpenSearch steps only
    (`OPENSEARCH_STEPS`, built from `STEPS` without step 7).
    `test_client_mapping.py` no longer imports from `test_indices.py`.
  - `test_checks.py` is split to mirror the modules: `test_runner.py`,
    `test_context.py` and `tests/unit/steps/`.
  - The 0016–0021 tidies: separate unit timeouts (0.2 s and 0.3 s), a
    tighter never-settles match, `PIPELINE_CASES`' `kind` renamed
    `fake_attribute`, the stray write to
    `documents-v999`, one name for the auto-create setting, more than one
    non-matching name for `find_mappings`, the post-deploy `DEPLOY_FAILED`
    error pinned, per-test model scripts, a stepped-clock pull throttle
    test, a teardown that copies the tiny model back only if it was pulled,
    and `alias_targets` in the alias guard. 0017 finding 2 (the `404`
    test for `missing_ok=False`) was already covered by 0018.
- **Why:** the ticket, and the 0016–0021 and 0030 reviews.
- **Effect:** no test module imports another test module or `tests/unit/`
  (AC3). Step 3's tests have one place to get fakes and fixtures.

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`;
`meta/validations/2026-12-08-0034-tidy-split-the-startup-check-and-share-test-helpers.md`
records each with its exit code.

**Counts and IDs.** The test node IDs were collected on `base/after-0028`
and on this branch: unit 474 → 474, component 84 → 84, integration
42 → 42. Apart from the planned changes the names are the same:

- removed: `test_ollama_is_down_when[no-client]` and
  `test_the_step_needs_the_ollama_client`;
- added: `test_the_context_needs_an_ollama_client` and
  `test_pull_progress_is_logged_every_interval_on_a_stepped_clock`;
- renamed: `test_the_context_has_no_model_id_until_step_3_sets_it` →
  `…_until_the_embedding_model_step_sets_it`.

**Phases.**

| When | Result |
|---|---|
| Phase 1 (tests only) | `app/` unchanged; unit 475, component 84, integration 42; `make check` 559 passed, 100%; `make test-integration` 42 passed |
| Phase 2 (pure move) | same counts; `make check` and `make test-integration` pass |
| Phase 3 red | exactly the three planned unit tests fail; typecheck, lint and component tests pass; `sha256sum` shows only the four Phase 3 files under `app/` changed afterwards |
| Phase 3 green | unit 474, component 84, integration 42; all pass, 100% |
| Phase 4 | see below |
| Simplify | 558 passed, 100%; integration 42 passed; counts unchanged |
| Close-out | `make check`: 558 passed, 100%, exit 0 |

**Command checks,** before and after:

1. `docker compose config api`: `start_period` `20m0s` → `40m0s`, the rest
   of the health check unchanged. (AC5)
2. `make up` and `make ps`: the api is `(healthy)` both times, with one
   `Startup check passed` line, logger `app.bootstrap.checks` before and
   `app.bootstrap.runner` after.
3. mypy on a scratch file that builds a context without `ollama`:
   `Success` before; `Missing positional argument "ollama"` (exit 1)
   after. (AC2)
4. `grep` for test modules importing other test modules or `tests.unit`:
   nothing. (AC3) The Phase 1 grep first matched stale `__pycache__`
   bytecode and was re-run with `--include=*.py`.

`.env` was neither read nor changed.

## Review

One round, over the architecture, code-quality, test-coverage,
correctness, documentation and standards lenses.

### Round 1: COMMENT, no critical or major, 8 minor, 6 suggestions

`meta/reviews/prs/0034-tidy-split-the-startup-check-and-share-test-helpers-review-1.md`

Fixed in the closing change (documentation only):

- **README:265-271: 40 minutes is not the worst case** (minor): the README
  now says the worst case is 32 minutes and 40 is that plus margin, as
  design 8.3 does.
- **Plan:613-614: ticked boxes don't point to the deviations** (minor): the
  Phase 1 grep box and the Phase 3 red-run box point to the validation's
  notes.
- **Validation: the Simplify commands don't match their output** (minor):
  the section now says the output is filtered to the summary lines.

Left as comments (test-only or naming points, no effect on behaviour):

- **`ContextFactory` is `Callable[..., StartupContext]`** (minor): it types
  the unit `make_context(cluster, embedding_model_id=None)` and the
  integration `startup_context(settings=None)`, so mypy checks neither
  call, and the integration suite imports the fakes module for a type
  name. One precise alias per suite would fix it.
- **The `EXHAUSTED` sentinel is handled only by `get_model`** (minor): a
  script with `repeat_last=False` used elsewhere would pass a bare
  `object()` as a reply. No current test does.
- **`fake_ollama` takes the model from the settings default** (minor): it
  agrees with the tests' settings only because `environment` clears
  `SUMMARY_MODEL`.
- **Setting names come from a step module** (minor): `tests/fakes.py` and
  the integration tests import `ML_NODE_SETTING` and `AUTO_CREATE_SETTING`
  from `app.bootstrap.steps.cluster`; they would sit better in
  `opensearch.py`. AC1 holds for application code.
- **`model_script`'s default `repeat_last=True` hides the stored state**
  (minor): the tests pick the right option, but the rule is written only
  in the plan.
- **Suggestions:** a `SteppedClock(5.0)` that lands on the 10 s boundary;
  `assert script.calls == 3` in the registering-then-deployed test; drop
  the pass-through `ollama` fixtures in the `/health` tests; one fixture
  name for the context factory; `test_order.py` could be
  `test_steps.py`; move `NotReady` and `StartupCheckError` to an
  `errors.py` if more request-time code needs them.

## Commits on the branch

Base: `base/after-0028`.

| Commit | Message |
|---|---|
| `5ff8cc4` | Add approved plan for ticket 0034 |
| `449f906` | Split the startup check and share test helpers (ticket 0034) |
| `44b2a55` | Document the startup check split and start_period, tick 0034 plan |
| `b0c389a` | Drop duplicate test fixture and alias (ticket 0034) |
| `fddd0e0` | Add round 1 review of ticket 0034 |

The closing commit adds this document and the run log entry, makes the
round 1 documentation fixes, records `make check` in the validation, and
closes the ticket and the plan.
