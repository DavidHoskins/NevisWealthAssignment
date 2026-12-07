---
date: "2026-12-07"
type: validation
ticket: "0019"
plan: meta/plans/2026-12-07-0019-client-mapping-and-analyzers.md
---

# 0019: Client Mapping and Analyzers — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each phase's block as one script in one `wsl` call. `make`
exits 2 whenever its recipe fails. Long outputs were saved to a scratch file
and filtered with `grep`, shown in the command. Helpers:

- `q`: `docker compose exec -T opensearch curl -s` (the plan's form; in the
  Phase 1 block it takes only the path, so the `-o`/`-w` of the `GET
  clients` line were dropped and the 404 body shows instead).
- `wait_api`: waits until the api log shows `Startup check passed` or
  `Application startup failed` (as in 0018).
- `startlog`: the api log lines for auto-create, indices and the outcome.
- `uuids`: `_cat/indices` for the three indices with `index,uuid,health`.

## Phase 1: Failing Tests

### Before state for Phase 3 (command 1)

No change under `app/` yet (first command). The dev api runs the 0018 code.
Expected: the 0018 list, two aliases, no `clients`.

```
$ git status --porcelain app/; echo "(app/ status end)"
(app/ status end)
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose ps --format '{{.Service}} {{.State}}'
api running
ollama running
opensearch running
(exit 0)

$ q '_cluster/settings?flat_settings=true'; echo
{"persistent":{"action.auto_create_index":"-client-emails*,-documents*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ q '_cat/aliases?h=alias,index&s=alias'
client-emails client-emails-v1
documents     documents-v1
(exit 0)

$ q 'clients' -o /dev/null -w 'GET clients HTTP %{http_code}\n'
{"error":{"root_cause":[{"type":"index_not_found_exception","reason":"no such index [clients]","index":"clients","resource.id":"clients","resource.type":"index_or_alias","index_uuid":"_na_"}],"type":"index_not_found_exception","reason":"no such index [clients]","index":"clients","resource.id":"clients","resource.type":"index_or_alias","index_uuid":"_na_"},"status":404}(exit 0)

$ docker compose logs api --no-log-prefix 2>&1 | grep -E 'auto_create|index|Startup check passed|Application startup'
INFO:     app.bootstrap.checks: Cluster setting action.auto_create_index is already -client-emails*,-documents*,+*
INFO:     app.bootstrap.checks: Found index client-emails-v1 behind alias client-emails at schema version 1
INFO:     app.bootstrap.checks: Found index documents-v1 behind alias documents at schema version 1
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

```

Result: as expected. The persistent setting is
`-client-emails*,-documents*,+*` with nothing transient, the aliases are
`client-emails` and `documents` only, `GET clients` is 404, and the log
shows `is already -client-emails*,-documents*,+*`, the two `Found index`
lines and `Startup check passed`.

### Red runs

The tests were written first; `git status --porcelain app/` is empty.

```
$ git status --porcelain app/; echo "(app/ status end)"
(app/ status end)
(exit 0)

$ make test-unit > $S/p1-unit.out 2>&1; s=$?; grep -E '^(FAILED|ERROR)|passed|failed' $S/p1-unit.out; (exit $s)
FAILED tests/unit/test_checks.py::test_the_auto_create_setting_is_set_when_missing
FAILED tests/unit/test_checks.py::test_the_auto_create_setting_already_expected_is_not_written[persistent]
FAILED tests/unit/test_checks.py::test_the_auto_create_setting_already_expected_is_not_written[transient]
FAILED tests/unit/test_checks.py::test_an_older_app_list_is_rewritten_in_its_scope_and_logged[persistent-older-list]
FAILED tests/unit/test_checks.py::test_an_older_app_list_is_rewritten_in_its_scope_and_logged[transient-older-list]
FAILED tests/unit/test_checks.py::test_an_older_app_list_is_rewritten_in_its_scope_and_logged[persistent-allow-all]
FAILED tests/unit/test_checks.py::test_an_older_app_list_is_rewritten_in_its_scope_and_logged[persistent-0018-list]
FAILED tests/unit/test_checks.py::test_an_older_app_list_is_rewritten_in_its_scope_and_logged[transient-reordered-subset]
FAILED tests/unit/test_checks.py::test_an_app_list_with_entries_this_build_does_not_know_stops_startup[newer-build]
FAILED tests/unit/test_checks.py::test_an_app_list_with_entries_this_build_does_not_know_stops_startup[unknown-and-missing]
FAILED tests/unit/test_checks.py::test_another_auto_create_setting_stops_startup[persistent-true]
FAILED tests/unit/test_checks.py::test_another_auto_create_setting_stops_startup[transient-false]
FAILED tests/unit/test_checks.py::test_another_auto_create_setting_stops_startup[foreign-allow]
FAILED tests/unit/test_checks.py::test_another_auto_create_setting_stops_startup[allow-first]
FAILED tests/unit/test_checks.py::test_another_auto_create_setting_stops_startup[no-final-allow]
FAILED tests/unit/test_checks.py::test_another_auto_create_setting_stops_startup[transient-over-persistent]
FAILED tests/unit/test_checks.py::test_the_cluster_settings_step_sets_both_settings_when_missing
FAILED tests/unit/test_checks.py::test_indices_behind_their_aliases_at_the_expected_version_are_left_untouched
FAILED tests/unit/test_indices.py::test_the_clients_mapping_follows_the_design
FAILED tests/unit/test_indices.py::test_the_mappings_are_found_from_their_files
FAILED tests/unit/test_indices.py::test_find_mappings_fails_on_two_files_for_one_alias
FAILED tests/unit/test_indices.py::test_the_auto_create_value_denies_each_alias_then_allows_the_rest
FAILED tests/unit/test_main.py::test_create_app_runs_the_default_steps - Asse...
================ 23 failed, 165 passed, 40 deselected in 11.08s ================
(exit 2)

$ make test-integration > $S/p1-int.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p1-int.out; (exit $s)
tests/integration/test_client_mapping.py FFFFFFFFFFFFFFFFFFF             [ 51%]
tests/integration/test_embedding_model.py ..                             [ 56%]
tests/integration/test_indices.py FF...F.FFF                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
INFO     app.bootstrap.checks:checks.py:424 Startup check passed
INFO     app.bootstrap.checks:checks.py:424 Startup check passed
INFO     app.bootstrap.checks:checks.py:424 Startup check passed
FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[email_parts]
FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[email_prefix]
FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[url_parts]
FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[name_text]
FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[name_prefix]
FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[trigram]
FAILED tests/integration/test_client_mapping.py::test_each_analyzer_gives_the_design_example[trigram-whole-email]
FAILED tests/integration/test_client_mapping.py::test_trigram_fragments_stay_inside_words
FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[full_name]
FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[email-term-upper-case]
FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[email.parts]
FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[email.prefix]
FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[email.trigram]
FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[full_name.prefix]
FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[full_name.trigram]
FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[description]
FAILED tests/integration/test_client_mapping.py::test_a_saved_client_is_found_through_each_field[social_links]
FAILED tests/integration/test_client_mapping.py::test_a_prefix_field_is_searched_with_the_plain_analyzer[email.prefix-nevisxyz]
FAILED tests/integration/test_client_mapping.py::test_a_prefix_field_is_searched_with_the_plain_analyzer[full_name.prefix-joxyz]
FAILED tests/integration/test_indices.py::test_an_empty_cluster_gets_each_index_behind_its_alias_and_is_green
FAILED tests/integration/test_indices.py::test_a_second_run_creates_nothing_and_keeps_the_index_uuids
FAILED tests/integration/test_indices.py::test_a_field_outside_the_mapping_is_rejected[clients]
FAILED tests/integration/test_indices.py::test_an_empty_cluster_gets_the_auto_create_setting_and_a_stray_write_is_rejected
FAILED tests/integration/test_indices.py::test_an_older_app_list_on_the_cluster_is_rewritten_and_logged
FAILED tests/integration/test_indices.py::test_an_app_list_with_an_unknown_entry_stops_startup_on_the_cluster
=========== 25 failed, 12 passed, 191 deselected in 82.13s (0:01:22) ===========
(exit 2)

$ make lint 2>&1 | tail -3
All checks passed!
docker compose run --rm tools ruff format --check
32 files already formatted
(exit 0)

$ make typecheck 2>&1 | tail -2
docker compose run --rm tools mypy
Success: no issues found in 32 source files
(exit 0)

```

Failure causes (from the saved output, `grep '^E  '`): unit: the old list
written or expected, `DID NOT RAISE StartupCheckError` (unknown entries),
`FileNotFoundError` for `clients.v1.json`, `DID NOT RAISE ValueError` (two
files), two reads instead of three; integration: `alias [clients] missing`
(21), `no such index [clients-v1]`, the old list set instead of the new one
(2), `DID NOT RAISE StartupCheckError`.

Result: as planned. Unit: 23 failed, exactly the listed items (4 in
`test_indices.py`; 17 auto-create items and the untouched-indices item in
`test_checks.py`; `test_create_app_runs_the_default_steps`), 165 passed.
Integration: all 19 items of `test_client_mapping.py` and the 6 new or
changed items of `test_indices.py` failed; the other 12 passed. Lint and
typecheck pass.

Before this recorded run, one unrecorded `make format`, `make lint` and
`make typecheck` pass over the new tests found one lint error (`SIM300` in
`test_the_mappings_are_found_from_their_files`: `MAPPINGS == (...)`
reversed to `(...) == MAPPINGS`); fixed before the run above.

## Phase 2: Implementation

`clients.v1.json` (the second probe's file, plus a final newline),
`find_mappings` failing on two files for one alias, and
`auto_create_rewritable` in `checks.py`. No Phase 1 test was changed.

### First green run

```
$ make check > $S/p2-check.out 2>&1; s=$?; grep -E '^(FAILED|ERROR)|All checks passed|already formatted|Success:|^TOTAL|Required test coverage|passed|failed' $S/p2-check.out; (exit $s)
All checks passed!
32 files already formatted
Success: no issues found in 32 source files
TOTAL     347      0     74      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 198 passed, 37 deselected in 14.19s ======================
(exit 0)

$ make test-integration > $S/p2-int.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p2-int.out; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py F.                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
INFO     app.bootstrap.checks:checks.py:441 Startup check passed
FAILED tests/integration/test_embedding_model.py::test_an_empty_cluster_gets_the_setting_and_a_deployed_model
=========== 1 failed, 36 passed, 198 deselected in 83.95s (0:01:23) ============
(exit 2)

```

`make check` passes. Integration: every Phase 1 item passes, but
`test_embedding_model.py::test_an_empty_cluster_gets_the_setting_and_a_deployed_model`
(not touched by this ticket) failed:

```
$ grep -n 'test_an_empty_cluster_gets_the_setting_and_a_deployed_model' -A60 p2-int.out | grep -E '^[0-9]+-(E |>)'
59->       assert found["model_state"] == "DEPLOYED"
60-E       AssertionError: assert 'DEPLOYING' == 'DEPLOYED'
```

### The embedding-model test is flaky with the new test order

Two more runs, to tell a flake from a failure:

```
$ make test-integration > $S/p2-int2.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p2-int2.out; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py ..                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
================ 37 passed, 198 deselected in 90.28s (0:01:30) =================
(exit 0)

$ make test-integration > $S/p2-int3.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p2-int3.out; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py F.                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
INFO     app.bootstrap.checks:checks.py:441 Startup check passed
FAILED tests/integration/test_embedding_model.py::test_an_empty_cluster_gets_the_setting_and_a_deployed_model
=========== 1 failed, 36 passed, 198 deselected in 83.15s (0:01:23) ============
(exit 2)

```

It failed 2 of 3 runs (and passed in Phase 1). The captured log of the
failing run shows the step registering the model, the deploy task
`COMPLETED`, `Embedding model … is deployed`, and `Startup check passed`;
the model document read straight after still says `DEPLOYING`. Cause:
`test_client_mapping.py` now sorts before `test_embedding_model.py`, so the
model is already deployed when this test's fixture undeploys and deletes
it; the step then registers and deploys it again, and ML Commons updates
the model document's state a moment after the deploy task completes. Before
0019 this test ran first, on a cluster with no model. The step is right
(its done signal is the completed task); the test read the document too
early.

Fix (test only, not a Phase 1 test): the test waits up to 10 s, with the
app's own `poll_until` and `NotReady`, for the model to leave `DEPLOYING`
before reading it (`wait_until_deployed`, retries logged at `DEBUG` so they
can't satisfy the test's `deploying` log assertion). A first version used a
`while … asyncio.sleep` loop, which `ruff` rejects (`ASYNC110`):

```
$ make check > $S/p2c-check.out 2>&1; s=$?; grep -E '^(FAILED|ERROR)|All checks passed|already formatted|would reformat|Found|Success:|error:|^TOTAL|Required test coverage|passed|failed' $S/p2c-check.out; (exit $s)
Found 1 error.
(exit 2)

$ make test-integration > $S/p2-int4.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p2-int4.out; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py ..                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
================ 37 passed, 198 deselected in 84.02s (0:01:24) =================
(exit 0)

$ make test-integration > $S/p2-int5.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p2-int5.out; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py ..                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
================ 37 passed, 198 deselected in 82.55s (0:01:22) =================
(exit 0)

$ make test-integration > $S/p2-int6.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p2-int6.out; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py ..                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
================ 37 passed, 198 deselected in 82.55s (0:01:22) =================
(exit 0)

```

(`make check` failed only on `ASYNC110`; the three integration runs passed
with that version.) With `poll_until`:

```
$ make check > $S/p2d-check.out 2>&1; s=$?; grep -E '^(FAILED|ERROR)|All checks passed|already formatted|would reformat|Found|Success:|error:|^TOTAL|Required test coverage|passed|failed' $S/p2c-check.out; (exit $s)
Found 1 error.
(exit 0)

$ make test-integration > $S/p2-int7.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p2-int7.out; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py ..                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
================ 37 passed, 198 deselected in 82.71s (0:01:22) =================
(exit 0)

$ make test-integration > $S/p2-int8.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p2-int8.out; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py ..                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
================ 37 passed, 198 deselected in 81.99s (0:01:21) =================
(exit 0)

$ make test-integration > $S/p2-int9.out 2>&1; s=$?; grep -E 'tests/integration/.*\[|^(FAILED|ERROR)|passed|failed' $S/p2-int9.out; (exit $s)
tests/integration/test_client_mapping.py ...................             [ 51%]
tests/integration/test_embedding_model.py ..                             [ 56%]
tests/integration/test_indices.py ..........                             [ 83%]
tests/integration/test_pipelines.py ...                                  [ 91%]
tests/integration/test_stack.py ..                                       [ 97%]
tests/integration/test_startup_check.py .                                [100%]
================ 37 passed, 198 deselected in 82.96s (0:01:22) =================
(exit 0)

```

The grep in the first command read the previous run's file (`p2c-check.out`,
a scripting slip); `make check` itself exited 0. Its own output:

```
$ grep -E '^(FAILED|ERROR)|All checks passed|already formatted|Found|Success:|^TOTAL|Required test coverage|passed|failed' p2d-check.out
All checks passed!
32 files already formatted
Success: no issues found in 32 source files
TOTAL     347      0     74      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 198 passed, 37 deselected in 14.80s ======================
```

A clean `make check` is re-run at the end (Final checks).

Result: `make check` passes (100% coverage, 198 passed), and
`make test-integration` passed three times in a row (37 passed each).

## Phase 3: Dev-Stack Checks

One script, one `wsl` call, run after Phase 2. Nothing had run `make up`
on the dev stack since the Phase 1 "before" block (the integration tests
use the separate `nevis-test` project), so the dev cluster still held the
0018 list and no `clients` index when it started; no reset was needed.

```
## 2. first start
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ startlog
INFO:     app.bootstrap.checks: Rewrote cluster setting action.auto_create_index (persistent) from -client-emails*,-documents*,+* to -client-emails*,-clients*,-documents*,+*
INFO:     app.bootstrap.checks: Found index client-emails-v1 behind alias client-emails at schema version 1
INFO:     app.bootstrap.checks: Created index clients-v1 with alias clients at schema version 1
INFO:     app.bootstrap.checks: Found index documents-v1 behind alias documents at schema version 1
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

$ q "$OS/_cluster/settings?flat_settings=true"; echo
{"persistent":{"action.auto_create_index":"-client-emails*,-clients*,-documents*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ q "$OS/_cat/aliases?h=alias,index&s=alias"
client-emails client-emails-v1
clients       clients-v1
documents     documents-v1
(exit 0)

$ uuids | tee $S/p3-uuids.txt
client-emails-v1 ej_rs-ejRc2W_ZGJnnb2qg green
clients-v1       1TNpA5_GRSCoF_ynLaUtHQ green
documents-v1     Ht1ylQUOQ2q8ks0q5_h2Kw green
(exit 0)

$ q -XPOST "$OS/clients/_analyze" -H 'Content-Type: application/json' -d '{"analyzer":"email_parts","text":"john.doe@neviswealth.com"}'; echo
{"tokens":[{"token":"john","start_offset":0,"end_offset":4,"type":"word","position":0},{"token":"doe","start_offset":5,"end_offset":8,"type":"word","position":1},{"token":"neviswealth","start_offset":9,"end_offset":20,"type":"word","position":2},{"token":"com","start_offset":21,"end_offset":24,"type":"word","position":3}]}
(exit 0)

$ q -XPOST "$OS/clients-stray/_doc" -H 'Content-Type: application/json' -d '{"x":1}' -w '\nHTTP %{http_code}\n'
{"error":{"root_cause":[{"type":"index_not_found_exception","reason":"no such index [clients-stray] and [action.auto_create_index] contains [-clients*] which forbids automatic creation of the index","index":"clients-stray","index_uuid":"_na_"}],"type":"index_not_found_exception","reason":"no such index [clients-stray] and [action.auto_create_index] contains [-clients*] which forbids automatic creation of the index","index":"clients-stray","index_uuid":"_na_"},"status":404}
HTTP 404
(exit 0)

$ q -o /dev/null -w 'GET clients-stray HTTP %{http_code}\n' "$OS/clients-stray"
GET clients-stray HTTP 404
(exit 0)

## 3. second start
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ startlog
INFO:     app.bootstrap.checks: Cluster setting action.auto_create_index is already -client-emails*,-clients*,-documents*,+*
INFO:     app.bootstrap.checks: Found index client-emails-v1 behind alias client-emails at schema version 1
INFO:     app.bootstrap.checks: Found index clients-v1 behind alias clients at schema version 1
INFO:     app.bootstrap.checks: Found index documents-v1 behind alias documents at schema version 1
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

$ uuids | diff - $S/p3-uuids.txt && echo "uuids unchanged"
uuids unchanged
(exit 0)

## 4. unknown entry
$ q -XPUT "$OS/_cluster/settings" -H 'Content-Type: application/json' -d '{"persistent":{"action.auto_create_index":"-client-emails*,-clients*,-documents*,-notes*,+*"}}'; echo
{"acknowledged":true,"persistent":{"action":{"auto_create_index":"-client-emails*,-clients*,-documents*,-notes*,+*"}},"transient":{}}
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
container nevis-api-1 exited (3)
make: *** [Makefile:39: up] Error 1
(exit 2)

$ wait_api
(exit 0)

$ docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
api exited 3
(exit 0)

$ docker compose logs api --no-log-prefix 2>&1 | grep -E 'auto_create|Error|error|Application startup' | tail -5
  File "/app/app/bootstrap/checks.py", line 187, in ensure_auto_create_setting
  File "/app/app/bootstrap/checks.py", line 175, in auto_create_rewritable
    raise StartupCheckError(
app.bootstrap.checks.StartupCheckError: Cluster setting action.auto_create_index is -client-emails*,-clients*,-documents*,-notes*,+*; it denies -notes*, which this build has no mapping for (a newer build probably wrote it). Rewriting it to -client-emails*,-clients*,-documents*,+* would let a write to those names create an index in place of their alias. Start a build that has those mappings, or, if they are no longer used, set it to -client-emails*,-clients*,-documents*,+*, or remove it so the next start sets it, and restart.
ERROR:    Application startup failed. Exiting.
(exit 0)

$ q "$OS/_cluster/settings?flat_settings=true"; echo
{"persistent":{"action.auto_create_index":"-client-emails*,-clients*,-documents*,-notes*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

## 5. restore
$ q -XPUT "$OS/_cluster/settings" -H 'Content-Type: application/json' -d '{"persistent":{"action.auto_create_index":"-client-emails*,-clients*,-documents*,+*"}}'; echo
{"acknowledged":true,"persistent":{"action":{"auto_create_index":"-client-emails*,-clients*,-documents*,+*"}},"transient":{}}
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose ps --format '{{.Service}} {{.State}}'
api running
ollama running
opensearch running
(exit 0)

$ startlog
INFO:     app.bootstrap.checks: Cluster setting action.auto_create_index is already -client-emails*,-clients*,-documents*,+*
INFO:     app.bootstrap.checks: Found index client-emails-v1 behind alias client-emails at schema version 1
INFO:     app.bootstrap.checks: Found index clients-v1 behind alias clients at schema version 1
INFO:     app.bootstrap.checks: Found index documents-v1 behind alias documents at schema version 1
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

$ docker compose logs api --no-log-prefix 2>&1 | grep -E 'Embedding model|pipeline'
INFO:     app.bootstrap.checks: Embedding model s1MdTKIBsNrceW0Dntz3 is deployed
INFO:     opensearch: GET http://opensearch:9200/_ingest/pipeline/documents-ingest [status:200 request:0.003s]
INFO:     app.bootstrap.checks: Found ingest pipeline documents-ingest at version 1 with model s1MdTKIBsNrceW0Dntz3
INFO:     opensearch: GET http://opensearch:9200/_search/pipeline/documents-hybrid [status:200 request:0.002s]
INFO:     app.bootstrap.checks: Found search pipeline documents-hybrid at version 1 with model s1MdTKIBsNrceW0Dntz3
(exit 0)

$ q "$OS/_cluster/settings?flat_settings=true"; echo
{"persistent":{"action.auto_create_index":"-client-emails*,-clients*,-documents*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ q "$OS/_cat/aliases?h=alias,index&s=alias"
client-emails client-emails-v1
clients       clients-v1
documents     documents-v1
(exit 0)

$ q "$OS/client-emails,clients,documents/_mapping?filter_path=*.mappings._meta"; echo
{"clients-v1":{"mappings":{"_meta":{"schema_version":1}}},"documents-v1":{"mappings":{"_meta":{"schema_version":1}}},"client-emails-v1":{"mappings":{"_meta":{"schema_version":1}}}}
(exit 0)

$ q "$OS/_plugins/_ml/models/s1MdTKIBsNrceW0Dntz3?filter_path=model_state,name"; echo
{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2","model_state":"DEPLOYED"}
(exit 0)

$ q "$OS/_ingest/pipeline/documents-ingest?filter_path=*.version"; echo
{"documents-ingest":{"version":1}}
(exit 0)

$ q "$OS/_search/pipeline/documents-hybrid?filter_path=*.version"; echo
{"documents-hybrid":{"version":1}}
(exit 0)

```

Result: as planned.

- **2. First start:** the log has `Rewrote cluster setting
  action.auto_create_index (persistent) from -client-emails*,-documents*,+*
  to -client-emails*,-clients*,-documents*,+*`, `Created index clients-v1
  with alias clients at schema version 1`, `Found index …` for the other
  two and `Startup check passed`. The persistent setting holds the new
  list, nothing transient. Three aliases; all three indices `green`.
  `email_parts` gives `john`, `doe`, `neviswealth`, `com`. The stray write
  answers 404 with `[-clients*] which forbids automatic creation`, and
  `clients-stray` is 404.
- **3. Second start:** `is already -client-emails*,-clients*,-documents*,+*`,
  three `Found index …` lines, no `Created` or `Rewrote`; UUIDs unchanged.
- **4. Unknown entry:** `make up` fails (exit 2), the api exited with code
  3, its log ends with the error naming `-notes*`, the value found and the
  value expected, and the setting still holds the `-notes*` list.
- **5. Restore:** the expected list put back; the api is `running` with
  `is already …` and `Startup check passed`. The dev stack is left with
  MiniLM `s1MdTKIBsNrceW0Dntz3` `DEPLOYED`, both pipelines at version 1,
  the three indices behind their aliases at schema version 1, and
  `action.auto_create_index` at `-client-emails*,-clients*,-documents*,+*`.

## Final checks

```
$ make check > $S/final-check.out 2>&1; s=$?; grep -E '^(FAILED|ERROR)|All checks passed|already formatted|Found|Success:|^TOTAL|Required test coverage|passed|failed' $S/final-check.out; (exit $s)
All checks passed!
32 files already formatted
Success: no issues found in 32 source files
TOTAL     347      0     74      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 198 passed, 37 deselected in 11.68s ======================
(exit 0)

$ docker compose ps --format '{{.Service}} {{.State}}'
api running
ollama running
opensearch running
(exit 0)

```

Result: `make check` passes (198 passed, 100% coverage); the dev stack is
running.
