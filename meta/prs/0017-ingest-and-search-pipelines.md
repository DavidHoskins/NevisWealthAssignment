---
date: "2026-12-07T16:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0017"
pr_title: "Ingest and Search Pipelines"
status: complete
---

# 0017: Ingest and Search Pipelines

## Summary

The startup check gains steps 4 and 5 of design 1.2.

- **Step 4, `ensure_ingest_pipeline`:** `documents-ingest` (2.4): a script
  that joins title and content into `embedding_source`, `text_chunking`
  (`fixed_token_length`, 150 tokens, 20% overlap) into `embedding_chunks`,
  `text_embedding` into `embedding_chunks_vector`, then `remove` of
  `embedding_source`.
- **Step 5, `ensure_search_pipeline`:** `documents-hybrid` (2.5):
  `neural_query_enricher` with the default model, then
  `normalization-processor` (`min_max`, `arithmetic_mean`, weights
  `[0.3, 0.7]`).

Both pipelines are versioned files,
`app/bootstrap/resources/pipelines/<name>.v1.json`, with `"version": 1` and
a `<MODEL_ID>` placeholder. Each step reads its pipeline. If it's missing,
the step creates it with the model ID from step 3 filled in. If it's at
version 1 with that model ID, the step leaves it alone. Any other version
or model ID (or none) stops startup with an error that gives the `DELETE`
that lets the next start recreate it.

A probe on a throwaway cluster settled the design:

- **The version is stored and read back** by both pipeline kinds, as an
  integer, so it goes in `version`, not in `description` (the ticket's
  assumption, 0012's open point).
- **PUT is an unchecked upsert:** it overwrites silently and accepts a
  model ID that doesn't exist. So the step checks before it writes, and
  only its own check catches a stale model ID.
- **Deleting a model isn't blocked by pipelines that reference it.** A
  re-registered model leaves both pipelines stale, so a model-ID mismatch
  has its own error, and the integration fixture that removes the model
  removes the pipelines too.
- **`_simulate` chunk sizes:** a 403-word document gives chunks of 150,
  150, 150 and 43 words (stride 120), which the integration test pins.

## Changes

### 1. The pipeline files and resource module

`app/bootstrap/resources/pipelines/documents-ingest.v1.json`,
`app/bootstrap/resources/pipelines/documents-hybrid.v1.json`,
`app/bootstrap/pipelines.py` (all new)

- **What:**
  - The two JSON files follow 2.4 and 2.5, each with `"version": 1`, a
    `description` of `<name> v1` and `<MODEL_ID>` where the model goes.
  - `Pipeline` is a frozen dataclass (`name`, `kind`, `processors`,
    `processor`, `field`, `version = 1`). It gives the `label`, the REST
    `path` (`_<kind>/pipeline/<name>`), the `file`, the `template()` (read
    fresh on each call), `definition(model_id)` (the template with the
    model ID set in every matching processor) and `model_ids(body)` (read
    back from the file or from the cluster).
  - `INGEST_PIPELINE` and `SEARCH_PIPELINE` are built with keyword
    arguments.
- **Why:** pipelines are part of the schema, so they are versioned files,
  not settings (6.7). Setting one known field avoids string templating. The
  pure module keeps the resource knowledge out of `checks.py` (0016 round 1,
  comment 17, partly; a module per step would make an import cycle with
  `STEPS`).
- **Effect:** 0018 refers to the same names: `documents-v1` sets
  `index.default_pipeline: documents-ingest` and
  `index.search.default_pipeline: documents-hybrid`, so documents are
  chunked and embedded on write and `neural` queries get the model and the
  score combination without the API naming either. A pipeline change means
  a new `.v2.json` file, the version bumped on the constant, and the old
  pipeline deleted (or `make clean`).

### 2. Steps 4 and 5

`app/bootstrap/checks.py`

- **What:**
  - `request(action, call, *, missing_ok=False)`: with `missing_ok`, a 404
    (`NotFoundError`) returns `None`; every other error still becomes a
    chained `StartupCheckError`.
  - `ensure_pipeline(context, pipeline, get, put)` does the read, create,
    leave or stop. Without a model ID on the context it stops before any
    read. It logs `Created <label> version 1 with model <id>` or
    `Found <label> at version 1 with model <id>`.
  - `ensure_ingest_pipeline` and `ensure_search_pipeline` pass the client's
    `ingest` or `search_pipeline` methods.
  - `STEPS` has five steps.
- **Why:** design 1.2 rows 4–5 and ADR-0008: check before writing, never
  overwrite or delete, and fail with the fix. The ticket and 1.2 make the
  version plus the model ID the contract, not the whole definition.
- **Effect:** every start makes two more `GET`s, and the first start two
  `PUT`s. `StartupContext.embedding_model_id` now has its consumers. 0018
  adds the index steps after these, so the pipelines exist before an index
  names them.

### 3. Test fakes

`tests/unit/fakes.py`, `tests/unit/conftest.py`

- **What:** a `FakeApi` base gives one shared `errors` dict, keyed by the
  client method's dotted name (`"cluster.get_settings"`,
  `"plugins.ml.register_model"`, `"ingest.get_pipeline"`,
  `"search_pipeline.put"`, …), checked first by every fake method.
  `FakeCluster`, `FakeMLCommons` and the new `FakePipelines` (one for
  ingest, one for search) share it. `settings_error` and `ml.errors` are
  gone. The conftest patches the four pipeline methods.
- **Why:** 0016 round 1, comment 22: errors were injected three ways.
- **Effect:** any later fake method injects an error the same way. 0016's
  setting and register error tests moved to the dict unchanged.

### 4. Integration fixtures and tests

`tests/integration/conftest.py`, `tests/integration/test_embedding_model.py`,
`tests/integration/test_pipelines.py` (new)

- **What:**
  - The `opensearch` client fixture moved to the conftest and takes
    `opensearch_url` (0016 round 1, comment 11).
  - A new `without_the_pipelines` fixture deletes both pipelines, ignoring
    404. `without_the_embedding_model` depends on it, so the pipelines are
    removed before the model.
  - `test_pipelines.py` checks the stored pipelines from first principles,
    without importing `app.bootstrap.pipelines`.
- **Why:** deleting the model doesn't delete or block the pipelines, so a
  later run would find them with the old model's ID and stop.
- **Effect:** the integration suite starts every model test from an empty
  cluster with no pipelines. 0018's index tests can reuse both fixtures.

### 5. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **README:** steps 4 and 5, the versioned files, the mismatch error and
    its `DELETE`, and (review minor 6) that a re-registered model leaves
    both pipelines stale, so both are deleted before one restart.
  - **Design 1.2:** rows 4–5 (create with the model ID; check version and
    model ID; fail with the `DELETE`); Versioning (the `version` field,
    for both kinds); Concurrent starts (a pipeline race writes the same
    definition when both starts found the same model; after the model race
    or an interrupted first start, the last write wins, the next start stops
    at step 3's two-model error, and once one model is removed a pipeline
    holding its ID is a model-ID mismatch; review suggestion 14).
  - **Design 6.1:** `pipelines.py` in the layout.
- **Why:** rows 4–5 still said "version tag", and the review found the two
  gaps above.
- **Effect:** none on code.

### 6. Plan, validation and review

- **Plan** `meta/plans/2026-12-07-0017-ingest-and-search-pipelines.md`:
  `complete`, its last item ticked. Its Implementation Approach sketch and
  Phase 2 item 2 now match the code (path from `kind`, no placeholder
  constant, keyword arguments; review minor 7).
- **Validation** `meta/validations/2026-12-07-0017-ingest-and-search-pipelines.md`:
  every command and its output.
- **Review** `meta/reviews/prs/0017-ingest-and-search-pipelines-review-1.md`.
- **Ticket** 0017: `done`, all criteria ticked.

## Tests and validation

All commands ran in WSL Ubuntu through `make` (or `docker compose` and
`curl` for the dev-stack checks), recorded with exit codes in the
validation file, except this closing run, shown below.

**Red run (Phase 1).** Before any change under `app/`
(`git status --porcelain app/` empty):

- `make test-unit` stopped at collection (exit 2): `cannot import name
  'ensure_ingest_pipeline'` and `No module named 'app.bootstrap.pipelines'`.
- With `--continue-on-collection-errors`: the same two errors,
  `test_create_app_runs_the_default_steps` failed (no pipeline write), and
  the other 53 unit tests passed, including the 0016 tests on the `errors`
  dict.
- Integration: the three new tests failed with `NotFoundError(404)`; the
  five existing ones passed.
- `make lint`: three `I001` for the missing imports and one `E501` in a
  test helper, rewrapped at once.

**Green runs.**

| When | Unit | `make check` | `make test-integration` |
|---|---|---|---|
| Phase 2 | 126 passed | 129 passed, 100%, exit 0 | 8 passed, exit 0 |
| Closing run, after the review's text fixes | | 129 passed, 100%, exit 0 | 8 passed, exit 0 |

Lint and strict mypy (27 source files) passed in both. The closing run:

```
$ make check 2>&1 | tail -40
All checks passed!
27 files already formatted
Success: no issues found in 27 source files
tests/unit/test_checks.py .............................................. [ 39%]
.................                                                        [ 52%]
tests/unit/test_pipelines.py .........                                   [100%]
TOTAL     259      0     50      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
====================== 129 passed, 8 deselected in 9.73s =======================
make check exit 0

$ make test-integration 2>&1 | tail -30
tests/integration/test_embedding_model.py ..                             [ 25%]
tests/integration/test_pipelines.py ...                                  [ 62%]
tests/integration/test_stack.py ..                                       [ 87%]
tests/integration/test_startup_check.py .                                [100%]
====================== 8 passed, 129 deselected in 45.95s ======================
make test-integration exit 0
```

**Unit tests (AC3 and the requirements).** `test_pipelines.py` pins both
files against literal dicts, the version in the file name, filling in and
reading back the model ID, and the label and path. `test_checks.py` runs
each case for both pipelines: missing, matching, another version (or none),
another model ID (or none), no model ID on the context, read and create
errors, and the five-step order. `test_main.py` checks the default steps
create both pipelines with the deployed model ID.

**Integration (AC1, AC2, AC4)**, on `nevis-test` from empty volumes:

- an empty cluster gets both pipelines at version 1, each with exactly one
  model processor holding the deployed ID, and weights `[0.3, 0.7]`;
- a second run logs `Found …` for both, no `Created`, and both `GET`s are
  equal before and after;
- `_simulate` of `documents-ingest` on a 400-word document plus title:
  chunk word counts exactly `[150, 150, 150, 43]` (each at most 150),
  chunk 2's first 30 words equal chunk 1's last 30, chunk 1 starts with
  `"Quarterly energy statement\n\n"`, one `{"knn": …}` of 384 floats per
  chunk, and no `embedding_source`.

**Dev stack before and after (Phase 3).**

- **Before:** `Startup check passed`, no pipeline line, both `GET`s 404.
- **First `make up`** (after deleting the pipelines Phase 2's run had made):
  `Created ingest pipeline documents-ingest version 1 with model
  s1MdTKIBsNrceW0Dntz3`, the same for `documents-hybrid`, then `Startup
  check passed`.
- **Second `make up`:** both `Found … at version 1 with model
  s1MdTKIBsNrceW0Dntz3`, no `Created`, and both definitions unchanged
  (`diff` silent).
- **Search pipeline at version 2:** the api `exited` with code 3:

  > The search pipeline documents-hybrid is at version 2, expected 1.
  > Delete it with DELETE _search/pipeline/documents-hybrid and restart to
  > create version 1.

- **`DELETE` plus `make up`:** the api is `running`, the search pipeline
  was created again and equals the first definition. The dev stack is left
  this way.

## Review

One round, over the correctness, test-coverage, code-quality, standards,
architecture, documentation and safety lenses.

### Round 1: COMMENT, no critical or major, 10 minor, 7 suggestions

`meta/reviews/prs/0017-ingest-and-search-pipelines-review-1.md`

Fixed in the closing change (text only):

- **Minor 6:** the README says a re-registered model leaves both pipelines
  with the old ID, so delete both before one restart.
- **Minor 7:** the plan's sketch and Phase 2 item 2 match the code.
- **Suggestion 14:** design 1.2 says "same result" holds only when both
  starts found the same model; otherwise the last write wins, step 3's
  two-model error stops the next start, and once one model is removed a
  pipeline holding its ID is reported as a model-ID mismatch.

Left as comments:

- **1. `model_ids()` assumes the field is present and a string.** The
  pipelines are the app's own; a hand-edited one is outside the contract,
  and it still stops startup, only with a less helpful error.
- **2. The default `missing_ok=False` isn't pinned by a 404 test.** The
  wrapper is fully covered; add the 404 case in a later test tidy.
- **3. The version is declared in three places.** A unit test keeps the
  file name, the JSON key and the constant in sync; revisit with 0018's
  versioned mappings.
- **4. Exactly one model processor is assumed.** True of both v1 files; a
  file with two would be a new version and a deliberate change.
- **5. The version hint suggests a downgrade when the cluster is newer.**
  One replica, one image; a mixed-version deployment isn't in scope.
- **8. Field names `processors`/`processor`/`field`.** Kept; they are
  documented by the two keyword-argument constants.
- **9. Loose `Callable` typing and the `ensure_pipeline` name.** Strict
  mypy is clean, and the fakes are checked by the tests.
- **10. `kind` in `PIPELINE_CASES` means a fake attribute.** Test-only;
  rename in a later test tidy.
- **11. Nested f-string in the version error.** Works and is tested;
  cosmetic.
- **12. The message hard-codes "step 3".** It only fires on a misordered
  `STEPS`; reword when 0018 adds steps.
- **13. API knowledge split between `pipelines.py` and `checks.py`.** The
  review judged it acceptable as deliberate.
- **15. Mismatch paths only tested against fakes.** The version mismatch
  was run on the dev stack (Phase 3); a model-ID integration test can
  follow.
- **16. The 0016 two-model error doesn't name the pipelines' model.** The
  README now says to delete both pipelines after a re-registration.
- **17. No single source for pipeline and mapping contracts.** For 0018,
  when the mappings land.

## Commits on the branch

| Commit | Message |
|---|---|
| `afa1c6a` | Add plan for ticket 0017: ingest and search pipelines |
| `8e32329` | Add failing tests for the ingest and search pipeline steps (ticket 0017) |
| `2308115` | Add the ingest and search pipeline startup steps (ticket 0017) |
| `a2b2663` | Derive the pipeline API path from its kind (ticket 0017) |

The closing commit adds this document and the review, makes the review's
three text fixes, and closes the ticket and the plan.
