---
date: "2026-12-07T23:30:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0020"
pr_title: "Ollama Summary Model Check"
status: complete
---

# 0020: Ollama Summary Model Check

## Summary

- **Startup step 7.** `ensure_summary_model` checks that Ollama lists
  `SUMMARY_MODEL` in `GET /api/tags`; a name without a tag matches
  `:latest`. A missing model is pulled with `POST /api/pull`, logging each
  stage and the progress every 10 s, within
  `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS` (900 s by default). The list is then
  read again. An unreachable Ollama, an HTTP error, a refused or failed
  pull, a pull that ends without `success`, a model still not listed after
  the pull, or the timeout stops startup at once, with no retry (design 1.2
  row 7, ADR-0008).
- **An Ollama client in the lifespan.** `create_app` opens an
  `httpx.AsyncClient` for `OLLAMA_URL` next to the OpenSearch client and
  closes both on shutdown and on a failed check.
- **A test-only model volume.** Integration runs keep Ollama's models in
  the external volume `nevis-test-ollama-models`. `make test-integration`
  creates it if it's missing, and `down -v` keeps it, so the 986 MB summary
  model is downloaded on the first run only. The dev volume
  `nevis_ollama-models` isn't touched.

## Changes

### 1. Ollama's API knowledge

`app/bootstrap/ollama.py` (new)

- **What:** pure, I/O-free helpers: the paths `TAGS_PATH` and `PULL_PATH`,
  `PULL_SUCCESS`, `listed_names` (the model names in a `/api/tags` body),
  `is_listed` (exact name, or `name:latest` for an untagged name, with a
  registry port not taken for a tag) and `describe` (a progress line as
  status, MB done of MB total and percent).
- **Why:** follows 0017's `pipelines.py` and `indices.py` pattern, so the
  parsing is unit-tested without a server, and `checks.py` imports it with
  no cycle.
- **Effect:** none outside step 7. The summaries step (3.3) can reuse the
  paths and name matching.

### 2. Step 7 and the context field

`app/bootstrap/checks.py`

- **What:** `StartupContext` gets `ollama: httpx.AsyncClient | None = None`.
  `ensure_summary_model` is added last in `STEPS`. `ollama_models` wraps any
  `httpx.HTTPError` from `/api/tags` in a `StartupCheckError` naming
  `OLLAMA_URL`. `pull_summary_model` streams the pull with `timeout=None`
  inside `asyncio.timeout(SUMMARY_MODEL_PULL_TIMEOUT_SECONDS)`, so the
  budget covers connect, headers and body. Any 4xx or 5xx answer is a
  refused pull; an `error` line in an HTTP 200 stream, a dropped
  connection, or a stream that ends without `success` stops startup, and
  each message names the model and the last progress line. A log line is
  written when the status changes or `PULL_LOG_INTERVAL_SECONDS` (10 s)
  has passed.
- **Why:** design 1.2 row 7 and decision 1.A (b): the summary model is
  pulled at startup, and summaries have no fallback (ADR-0006, ADR-0008).
- **Effect:** the api now needs Ollama at startup, after all the
  OpenSearch steps. The optional field keeps every existing
  `StartupContext(settings, opensearch)` call working; step 7 raises if
  the client is missing.

### 3. The lifespan opens the Ollama client

`app/main.py`

- **What:** the lifespan enters `AsyncOpenSearch` and
  `httpx.AsyncClient(base_url=settings.ollama_url)` in one `async with`
  and passes both to `StartupContext`.
- **Why:** the ticket asks for one client, created in the lifespan and
  closed on shutdown.
- **Effect:** both clients are closed on shutdown and when the check
  fails. Later Ollama calls (summaries) can take the client from here.

### 4. The test model volume

`docker-compose.test.yml`, `Makefile`

- **What:** the test `ollama` service replaces its volumes with
  `volumes: !override` and mounts the external `nevis-test-ollama-models`
  at `/root/.ollama`. `make test-integration` runs `docker volume create`
  for it first (a no-op when it exists). The help line says the models
  are kept.
- **Why:** without a cache every run would download the model again
  (0008 technical note). An external volume survives `down -v`.
- **Effect:** the first `make test-integration` on a host takes longer
  (253 s against 0019's 79 s); later runs don't download. `!override`
  needs Docker Compose 2.24.4 or later, now stated in the README.
  `/root/.ollama` is written in both compose files.

### 5. Tests

`tests/unit/test_summary_model.py` (new), `tests/unit/test_ollama.py`
(new), `tests/unit/test_main.py`, `tests/unit/test_checks.py`,
`tests/integration/test_summary_model.py` (new),
`tests/integration/conftest.py`, `tests/integration/test_client_mapping.py`,
`tests/integration/test_embedding_model.py`,
`tests/integration/test_indices.py`, `tests/integration/test_pipelines.py`

- **What:** see Tests and validation. The integration `conftest.py` adds
  an `ollama` client fixture, and the OpenSearch-focused integration tests
  pass it to their `run_steps`, since they run the full `STEPS`.
- **Why:** test first (CLAUDE.md rule 3).
- **Effect:** every integration test that runs `STEPS` now needs Ollama,
  and two tests reach the public Ollama registry.

### 6. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **README:** startup step 7; the `make test-integration` row and a note
    on removing `nevis-test-ollama-models` with `docker volume rm`; `Startup
    check passed` comes after the summary model's download; the host needs
    Compose 2.24.4 or later (closing fix).
  - **Design:** 1.2 row 7 gives the matching, the logging, the budget and
    each failure, with a refused pull as any HTTP error status (closing
    fix); 1.6 the measured download; 6.1 the new `ollama.py`; 6.6 and 7.2
    the test volume; 7.3 the integration cases.
- **Why:** these documents describe startup and the test harness.
- **Effect:** none on code.

### 7. Plan, validation and review

- **Plan** `meta/plans/2026-12-07-0020-ollama-summary-model-check.md`:
  `complete`.
- **Validation** `meta/validations/2026-12-07-0020-ollama-summary-model-check.md`:
  every command and its output. The `devmodels` helper is now defined
  (closing fix).
- **Review** `meta/reviews/prs/0020-ollama-summary-model-check-review-1.md`.
- **Ticket** 0020: `done`, all criteria ticked.

## Tests and validation

All commands ran in WSL Ubuntu through `make` (or `docker compose`,
`docker volume` and `curl` for the volume and dev-stack checks). The
validation file records them with their exit codes.

**Test-first tests.**

- Unit, `tests/unit/test_summary_model.py` (respx):
  - `test_a_listed_model_is_not_pulled` and
    `test_a_model_listed_as_latest_is_not_pulled` (AC1);
  - `test_a_missing_model_is_pulled_then_listed`;
  - `test_blank_lines_in_the_pull_are_skipped` (added in Phase 2 for the
    one uncovered line);
  - `test_each_new_pull_status_is_logged_once` and
    `test_layer_progress_is_logged_at_intervals`;
  - `test_the_pull_request_has_no_timeout_of_its_own`;
  - failures (AC3): `test_an_unreachable_ollama_stops_startup_at_once`
    (one call, no retry), `test_an_http_error_from_the_model_list_stops_startup`,
    `test_an_error_line_in_the_pull_stops_startup`,
    `test_a_refused_pull_stops_startup`,
    `test_a_pull_that_drops_the_connection_stops_startup`,
    `test_a_pull_that_ends_without_success_stops_startup`,
    `test_a_pull_that_does_not_finish_in_time_stops_startup`,
    `test_a_pulled_model_that_is_still_not_listed_stops_startup` and
    `test_the_step_needs_the_ollama_client`.
- Unit, `tests/unit/test_ollama.py`: `listed_names`, the `is_listed` cases
  (tag, `:latest`, a registry with a port) and both `describe` forms.
- Unit, `tests/unit/test_main.py`: the lifespan passes a client for
  `OLLAMA_URL`, closes it on shutdown and when the check fails, and
  `create_app` runs the default steps, including one `/api/tags` call.
  `test_checks.py` pins step 7 last in `STEPS`.
- Integration, `tests/integration/test_summary_model.py` (real Ollama on
  `nevis-test`):
  - `test_the_configured_model_is_listed_and_a_second_run_pulls_nothing`:
    no `Pulling` line, and `modified_at` unchanged;
  - `test_a_missing_model_is_pulled_and_then_listed` (AC2): deletes the
    46 MB `all-minilm:22m`, pulls it through step 7, and checks the list
    and the log; the teardown copies it to `nevis-test-pull-cache` so its
    blob stays in the volume;
  - `test_a_model_the_registry_does_not_have_stops_startup`.

**Red runs (Phase 1).** Before any change under `app/`, `Makefile` or
`docker-compose.test.yml` (status empty):

- `make test-unit`: stopped at collection with 4 errors (exit 2): the
  missing `app.bootstrap.ollama` and `ensure_summary_model`. With
  `--continue-on-collection-errors`: the same 4 errors, the 4 changed
  `test_main.py` tests failed, 84 passed (exit 2).
- `make test-integration` with the same option: the collection errors,
  and the 34 tests that call `run_steps` failed with `StartupContext`
  rejecting `ollama=`; `test_stack.py` (2) and `test_startup_check.py` (1)
  passed (exit 2).
- `make lint` failed on one I001 (ruff sorts the missing module as
  third-party; it passes once the module exists). `make typecheck` failed
  on the new names, plus six `arg-type` errors in a test, fixed in the
  test.

**Green runs.**

| When | `make check` | `make test-integration` |
|---|---|---|
| Phase 2, first | 2 failed, 221 passed (two test assumptions, fixed in the tests), 99% | |
| Phase 2 | 224 passed, 422 statements, 100%, exit 0 | 40 passed, 253 s (`real`), downloaded the 986 MB and 46 MB models |
| Phase 3, second run | | 15 failed, 25 passed: the memory circuit breaker (below) |
| Phase 3, rerun | | 40 passed, 119 s (`real`), no download |
| Reviewer, at `1125b4b` | 224 passed, 422 statements, 100%, exit 0 | 40 passed in 77.7 s, exit 0 |

**The memory circuit breaker flake.** The second integration run in
Phase 3 ran with the dev and the test stacks up together. 15 tests failed
in the embedding-model step (step 3), not in step 7: 14 with `Embedding
model … is DEPLOY_FAILED` and one with the deploy task `FAILED: Memory
Circuit Breaker is open`. Every `test_summary_model.py` test passed. The
rerun, with `free -m` around it (12 GB available), passed 40 of 40 with
no `E` lines. It is a flake of the environment, not of this change.

**Volume and dev-stack checks (Phase 3).**

- The test volume's blob listing was identical after the first run, the
  second run and the rerun: nothing was downloaded again (AC4). Only
  `nevis-test-ollama-models` exists after each teardown, and `compose
  config` shows the test `ollama` mounting it as external.
- `devmodels` (a hash of the dev `ollama` container's
  `/root/.ollama/models` listing) was `87bfb6dc…a23b` before and after
  every run, and the dev volume's `CreatedAt` is unchanged (AC5).
  `devhash`, over all of `/root/.ollama`, changes when Ollama restarts
  (its recommendations cache), so `devmodels` is the stable check.
- `make up`, twice: `Found summary model qwen2.5:1.5b in Ollama`, `Startup
  check passed`, no `Pulling` line, and `/api/tags` gives the
  `modified_at` 0009 left (AC6).

## Review

One round, over the architecture, code-quality, test-coverage,
correctness, documentation, safety and portability lenses.

### Round 1: COMMENT, no critical or major, 12 minor, 11 suggestions

`meta/reviews/prs/0020-ollama-summary-model-check-review-1.md`

Fixed in the closing change (documentation only):

- **Design 1.2 row 7 said a refused pull is "400"** (minor). The code
  treats any 4xx or 5xx answer to the pull as a refusal; the row now says
  so, with 400 as the example.
- **`!override` needs Compose 2.24.4** (minor). The README said "Compose
  v2"; it now says 2.24.4 or later. The other Compose features in use
  (`!reset`, `env_file` with `required`) need 2.24.0, so 2.24.4 covers
  them.
- **The `devmodels` helper wasn't defined** (suggestion). The validation
  record now gives what it hashes and the command.
- The README's step 7 entry was checked against the code (error cases,
  budget, 10 s interval, `:latest` matching) and is correct.

Left as comments:

- **A stalled pull is only caught by the 900 s budget** (minor). Bounded,
  and a read limit is a one-line change when it matters.
- **Fully qualified names never match `/api/tags`** (minor). The default
  and documented names are short; normalising names is a small later
  change in `is_listed`.
- **The `/api/tags` body is decoded outside the error wrapping** (minor).
  Only a non-Ollama service at `OLLAMA_URL` gets there, and it still
  stops startup, with a traceback.
- **`pull_summary_model` is dense** (minor). Readable and fully tested;
  a throttle helper is a later refactor.
- **The throttle is tested only at 0 s and 1000 s** (minor). A stepped
  clock test is a later test tidy.
- **The fixture teardown errors when the pull didn't happen** (minor).
  Only adds noise to an already failing run.
- **The integration suite needs the public registry** (minor, also a
  general finding). Accepted with the real-Ollama tests; a marker or a
  README note can come later.
- **The pull has no size limit** (minor). Bounded by the time budget; a
  size cap is a later safety step.
- **The README points to `make clean` to remove an old model** (minor).
  True as written; `ollama rm` is a better hint for later.
- **Startup needs registry access when the model is missing** (minor).
  Decision 1.A (b) accepts this.
- **The OpenSearch integration tests now depend on Ollama** (minor,
  general). They run the full `STEPS` by design; a shared fixture is
  listed below.
- **Suggestions:** Ollama faults found after the OpenSearch steps;
  `ollama_models` takes the whole context; `status` vs `current` naming;
  the generic `describe`; untested defensive branches in `ollama.py`; the
  protocol split across `bootstrap/` and two error conventions in
  `checks.py`; the volume created only through `make`; `/root/.ollama` in
  two compose files; the API's startup dependency on Ollama. All naming,
  structure or accepted design points, best handled when summaries (3.3)
  arrive.

### Follow-ups skipped by the simplify step

Candidates for later:

- make `StartupContext.ollama` required;
- a shared integration `run_steps` / context fixture;
- shared test log helpers.

## Commits on the branch

| Commit | Message |
|---|---|
| `e53d433` | Add approved plan for ticket 0020 |
| `1cbab02` | Check and pull the Ollama summary model at startup (ticket 0020) |
| `8add985` | Record 0020 validation and update README and design for step 7 |
| `1125b4b` | Simplify ticket 0020 step 7 and its tests |
| `4d19aec` | Add round 1 review of ticket 0020 |

The closing commit adds this document, makes the round 1 documentation
fixes, and closes the ticket and the plan.
