---
date: "2026-12-07"
type: validation
ticket: "0018"
plan: meta/plans/2026-12-07-0018-index-bootstrap-with-aliases-documents-and-client-emails.md
---

# 0018: Index Bootstrap with Aliases (Documents and Client Emails) — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each phase's block as one script in one `wsl` call. Long
outputs are filtered with `grep` or `tail`, shown in the command. `make`
exits 2 whenever its recipe fails. `wait_api` is the plan's function: it
waits until the api log shows `Startup check passed` or `Application
startup failed`. `uuids` is the plan's function: `_cat/indices` for both
indices with `index,uuid,health`.

## Phase 1: Failing Tests

### Before state for Phase 3

The dev api still ran the `master` code (no `app/` change yet).

Expected: `Startup check passed` with no index or auto-create line, no
`action.auto_create_index`, `indices HTTP 404`, no aliases.

```
$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'index|Startup check passed|Application startup'
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cluster/settings?flat_settings=true'; echo
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s -o /dev/null -w 'indices HTTP %{http_code}\n' 'http://127.0.0.1:9200/_cat/indices/documents-v1,client-emails-v1'
indices HTTP 404
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cat/aliases/documents,client-emails?h=alias,index'; echo '(aliases end)'
(aliases end)
(exit 0)
```

Result: as expected. The log has no index or auto-create line, the
settings hold only the ML setting, both indices are missing (404), and
there are no aliases.

### Red runs

The tests were written first; `git status --porcelain app/` (last command)
shows no production code yet.

```
$ make test-unit 2>&1 | grep -E 'ERROR|Error|error|passed|failed|Interrupted' | tail -20
collected 81 items / 2 errors / 18 deselected / 63 selected
==================================== ERRORS ====================================
__________________ ERROR collecting tests/unit/test_checks.py __________________
ImportError while importing test module '/app/tests/unit/test_checks.py'.
E   ImportError: cannot import name 'AUTO_CREATE_SETTING' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
_________________ ERROR collecting tests/unit/test_indices.py __________________
ImportError while importing test module '/app/tests/unit/test_indices.py'.
E   ModuleNotFoundError: No module named 'app.bootstrap.indices'
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_indices.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
======================= 18 deselected, 2 errors in 4.97s =======================
make: *** [Makefile:67: test-unit] Error 2
(exit 2)

$ make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|^E  .*(Error|assert)|passed|failed' | tail -30
E   ImportError: cannot import name 'AUTO_CREATE_SETTING' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
E   ModuleNotFoundError: No module named 'app.bootstrap.indices'
E       AssertionError: assert [] == [{'persistent...uments*,+*'}}]
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_indices.py
FAILED tests/unit/test_main.py::test_create_app_runs_the_default_steps - Asse...
============ 1 failed, 62 passed, 18 deselected, 2 errors in 3.16s =============
(exit 2)

$ printf 'services:\n  tools:\n    environment:\n      PYTEST_ADDOPTS: --continue-on-collection-errors\n' > /tmp/nevis-0018-addopts.yml
(exit 0)

$ make test-integration TEST_COMPOSE='docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml -f /tmp/nevis-0018-addopts.yml' 2>&1 | grep -E 'tests/integration|^(FAILED|ERROR)|^E  .*(Error|assert)|passed|failed' | tail -40
tests/integration/test_embedding_model.py ..                             [ 13%]
tests/integration/test_indices.py FFFFFFF                                [ 60%]
tests/integration/test_pipelines.py ...                                  [ 80%]
tests/integration/test_stack.py ..                                       [ 93%]
tests/integration/test_startup_check.py .                                [100%]
E   ImportError: cannot import name 'AUTO_CREATE_SETTING' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
E   ModuleNotFoundError: No module named 'app.bootstrap.indices'
tests/integration/test_indices.py:54: 
tests/integration/test_indices.py:22: in alias_targets
E       opensearchpy.exceptions.NotFoundError: NotFoundError(404, 'alias [client-emails] missing', 'alias [client-emails] missing')
INFO     app.bootstrap.checks:checks.py:337 Startup check passed
tests/integration/test_indices.py:85: 
tests/integration/test_indices.py:26: in index_uuids
E       opensearchpy.exceptions.NotFoundError: NotFoundError(404, 'index_not_found_exception', 'no such index [client-emails-v1]', client-emails-v1, index_or_alias)
tests/integration/test_indices.py:102: 
tests/integration/test_indices.py:22: in alias_targets
E       opensearchpy.exceptions.NotFoundError: NotFoundError(404, 'alias [documents] missing', 'alias [documents] missing')
tests/integration/test_indices.py:129: 
tests/integration/test_indices.py:22: in alias_targets
E       opensearchpy.exceptions.NotFoundError: NotFoundError(404, 'alias [documents] missing', 'alias [documents] missing')
tests/integration/test_indices.py:129: 
tests/integration/test_indices.py:22: in alias_targets
E       opensearchpy.exceptions.NotFoundError: NotFoundError(404, 'alias [client-emails] missing', 'alias [client-emails] missing')
tests/integration/test_indices.py:142: 
tests/integration/test_indices.py:22: in alias_targets
E       opensearchpy.exceptions.NotFoundError: NotFoundError(404, 'alias [client-emails] missing', 'alias [client-emails] missing')
E       KeyError: 'action.auto_create_index'
tests/integration/test_indices.py:163: KeyError
INFO     app.bootstrap.checks:checks.py:337 Startup check passed
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_indices.py
FAILED tests/integration/test_indices.py::test_an_empty_cluster_gets_both_indices_behind_their_aliases_and_is_green
FAILED tests/integration/test_indices.py::test_a_second_run_creates_nothing_and_keeps_the_index_uuids
FAILED tests/integration/test_indices.py::test_a_document_saved_through_the_documents_alias_gets_chunks_and_vectors
FAILED tests/integration/test_indices.py::test_a_field_outside_the_mapping_is_rejected[documents]
FAILED tests/integration/test_indices.py::test_a_field_outside_the_mapping_is_rejected[client-emails]
FAILED tests/integration/test_indices.py::test_a_second_create_with_the_same_client_email_id_conflicts
FAILED tests/integration/test_indices.py::test_an_empty_cluster_gets_the_auto_create_setting_and_a_stray_write_is_rejected
============ 7 failed, 8 passed, 66 deselected, 2 errors in 48.60s =============
(exit 2)

$ rm /tmp/nevis-0018-addopts.yml
(exit 0)

$ make lint 2>&1 | grep -E '^[A-Z]+[0-9]+ |-->|Found|Error|passed|formatted|reformat' | tail -30
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_checks.py:1:1
12 | |     NotFoundError,
13 | |     RequestError,
14 | |     TransportError,
16 | | from opensearchpy import ConnectionError as OpenSearchConnectionError
23 | |     StartupCheckError,
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_indices.py:1:1
SIM300 [*] Yoda condition detected
  --> tests/unit/test_indices.py:72:12
Found 3 errors.
make: *** [Makefile:57: lint] Error 1
(exit 2)

$ git status --porcelain app/
(exit 0)
```

Result: as the plan expects.

- `make test-unit` stops at collection: `ImportError: cannot import name
  'AUTO_CREATE_SETTING'` (the first missing name in import order) and
  `ModuleNotFoundError: No module named 'app.bootstrap.indices'` (exit 2).
- With `--continue-on-collection-errors`: the same two collection errors,
  `test_main.py::test_create_app_runs_the_default_steps` fails (no
  auto-create write: `assert [] == [{'persistent'...}]`), and the other
  62 unit tests pass. `make` reports exit 2 (pytest exit 1).
- Integration: the unit collection errors, and all seven new
  `test_indices.py` items fail before writing anything. Six fail with
  `NotFoundError` (404): five from `alias_targets` and one,
  `test_a_second_run_creates_nothing_and_keeps_the_index_uuids`, from
  `index_uuids` (that test reads the indices rather than the alias; it
  writes nothing either). The auto-create test fails at its first
  assertion with `KeyError: 'action.auto_create_index'`. The eight
  existing integration tests pass.
- `make lint`: two `I001` (imports of the missing names) and one `SIM300`
  in the new `tests/unit/test_indices.py`
  (`assert MAPPINGS == (...)`). The `SIM300` was fixed at once by
  swapping the sides (no behaviour change).

## Phase 2: Implementation

On the way, `ruff check --fix` found nothing left to fix (the red run's
`I001`s went away once the modules existed) and `make format` rewrapped
two test files (`tests/unit/test_checks.py`,
`tests/integration/test_indices.py`):

```
$ docker compose run --rm tools ruff check --fix 2>&1 | tail -30
All checks passed!
(exit 0)

$ make format 2>&1 | tail -3
docker compose run --rm tools ruff format
2 files reformatted, 29 files left unchanged
(exit 0)
```

Then the final runs:

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ make test-unit 2>&1 | tail -3
tests/unit/test_pipelines.py .........                                   [100%]

====================== 182 passed, 18 deselected in 7.71s ======================
(exit 0)

$ make check 2>&1 | grep -vE '^\s*$' | grep -vE '^(platform|rootdir|configfile|testpaths|plugins|asyncio):' | tail -30
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
31 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 31 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
collected 200 items / 15 deselected / 185 selected
tests/component/test_app.py ...                                          [  1%]
tests/unit/test_asgi.py ..                                               [  2%]
tests/unit/test_checks.py .............................................. [ 27%]
...................................................                      [ 55%]
tests/unit/test_config.py .............................................  [ 79%]
tests/unit/test_indices.py ......................                        [ 91%]
tests/unit/test_main.py .......                                          [ 95%]
tests/unit/test_pipelines.py .........                                   [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________
Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     334      0     66      0   100%
9 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 185 passed, 15 deselected in 12.92s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E 'tests/integration|^(FAILED|ERROR)|passed|failed' | tail -20
tests/integration/test_embedding_model.py ..                             [ 13%]
tests/integration/test_indices.py .......                                [ 60%]
tests/integration/test_pipelines.py ...                                  [ 80%]
tests/integration/test_stack.py ..                                       [ 93%]
tests/integration/test_startup_check.py .                                [100%]
===================== 15 passed, 185 deselected in 51.35s ======================
(exit 0)

$ git diff --stat -- app/; git status --porcelain app/
 app/bootstrap/checks.py    | 117 +++++++++++++++++++++++++++++++++++++++------
 app/bootstrap/pipelines.py |  21 +++-----
 2 files changed, 108 insertions(+), 30 deletions(-)
 M app/bootstrap/checks.py
 M app/bootstrap/pipelines.py
?? app/bootstrap/indices.py
?? app/bootstrap/resources/mappings/
?? app/bootstrap/versioned.py
(exit 0)
```

Result: `make test-unit` 182 passed; `make check` passes (lint, strict mypy,
185 unit and component tests, coverage 100%); `make test-integration`
passes all 15 (the 7 new items in `test_indices.py`, the 8 existing). The
`app/` changes are only the files in "Desired End State"
(`checks.py`, `pipelines.py`, and the new `indices.py`, `versioned.py`
and `resources/mappings/`).

## Phase 3: `make up` Sets Auto-Create and Creates, Then Finds, Both Indices; a Schema Mismatch Stops the api

Phase 2's `make up` had already rebuilt the dev api with the new code, so
it had set the setting and created both indices. To show the first start,
the block begins by deleting both indices (their aliases go with them) and
clearing `action.auto_create_index` in both scopes; the log before shows
they were found.

### Reset

```
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'auto_create|index|Startup check passed'
api-1  | INFO:     app.bootstrap.checks: Cluster setting action.auto_create_index is already -client-emails*,-documents*,+*
api-1  | INFO:     app.bootstrap.checks: Found index client-emails-v1 behind alias client-emails at schema version 1
api-1  | INFO:     app.bootstrap.checks: Found index documents-v1 behind alias documents at schema version 1
api-1  | INFO:     app.bootstrap.checks: Startup check passed
(exit 0)

$ curl -s -XDELETE 'http://127.0.0.1:9200/documents-v1,client-emails-v1'; echo
{"acknowledged":true}
(exit 0)

$ curl -s -XPUT 'http://127.0.0.1:9200/_cluster/settings' -H 'Content-Type: application/json' -d '{"persistent":{"action.auto_create_index":null},"transient":{"action.auto_create_index":null}}'; echo
{"acknowledged":true,"persistent":{},"transient":{}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cluster/settings?flat_settings=true'; echo
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s -o /dev/null -w 'indices HTTP %{http_code}\n' 'http://127.0.0.1:9200/_cat/indices/documents-v1,client-emails-v1'
indices HTTP 404
(exit 0)
```

### First `make up`: setting set, both indices created, stray write rejected

```
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'index|Startup check passed|Application startup'
api-1  | INFO:     app.bootstrap.checks: Set cluster setting action.auto_create_index to -client-emails*,-documents*,+*
api-1  | INFO:     app.bootstrap.checks: Created index client-emails-v1 with alias client-emails at schema version 1
api-1  | INFO:     app.bootstrap.checks: Created index documents-v1 with alias documents at schema version 1
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cat/aliases/documents,client-emails?h=alias,index&s=alias'
client-emails client-emails-v1
documents     documents-v1
(exit 0)

$ uuids | tee /tmp/nevis-0018-uuids.txt
client-emails-v1 ej_rs-ejRc2W_ZGJnnb2qg green
documents-v1     Ht1ylQUOQ2q8ks0q5_h2Kw green
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cluster/health?filter_path=status'; echo
{"status":"green"}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/documents/_mapping?filter_path=*.mappings._meta,*.mappings.dynamic'; echo
{"documents-v1":{"mappings":{"dynamic":"strict","_meta":{"schema_version":1}}}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cluster/settings?flat_settings=true'; echo
{"persistent":{"action.auto_create_index":"-client-emails*,-documents*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST 'http://127.0.0.1:9200/documents-stray/_doc' -H 'Content-Type: application/json' -d '{"client_id":"x"}'; echo
{"error":{"root_cause":[{"type":"index_not_found_exception","reason":"no such index [documents-stray] and [action.auto_create_index] contains [-documents*] which forbids automatic creation of the index","index":"documents-stray","index_uuid":"_na_"}],"type":"index_not_found_exception","reason":"no such index [documents-stray] and [action.auto_create_index] contains [-documents*] which forbids automatic creation of the index","index":"documents-stray","index_uuid":"_na_"},"status":404}
(exit 0)

$ curl -s -o /dev/null -w 'documents-stray HTTP %{http_code}\n' 'http://127.0.0.1:9200/documents-stray'
documents-stray HTTP 404
(exit 0)
```

### Second `make up`: setting and both indices found, UUIDs unchanged

```
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'index|Startup check passed|Application startup'
api-1  | INFO:     app.bootstrap.checks: Cluster setting action.auto_create_index is already -client-emails*,-documents*,+*
api-1  | INFO:     app.bootstrap.checks: Found index client-emails-v1 behind alias client-emails at schema version 1
api-1  | INFO:     app.bootstrap.checks: Found index documents-v1 behind alias documents at schema version 1
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
(exit 0)

$ uuids | diff - /tmp/nevis-0018-uuids.txt && echo 'uuids unchanged'
uuids unchanged
(exit 0)
```

### `client-emails-v1` at schema version 2: the api stops

```
$ curl -s -XPUT 'http://127.0.0.1:9200/client-emails-v1/_mapping' -H 'Content-Type: application/json' -d '{"_meta":{"schema_version":2}}'; echo
{"acknowledged":true}
(exit 0)

$ docker compose up -d --no-deps --force-recreate api 2>&1 | tail -2
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
(exit 0)

$ wait_api
(exit 0)

$ docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
api exited 3
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'StartupCheckError|Application startup'
api-1  |     raise StartupCheckError(f"Index {index} is at {at}, expected {version}. {NO_MIGRATIONS}")
api-1  | app.bootstrap.checks.StartupCheckError: Index client-emails-v1 is at schema version 2, expected 1. There are no migrations yet (design 1.2): in development, run make clean, which deletes all data.
api-1  | ERROR:    Application startup failed. Exiting.
(exit 0)
```

### Restore `_meta` and `make up`: found again, as before

The last checks show the dev stack as left: the auto-create setting at the
expected value, both aliases, both pipelines at version 1 with the model
`s1MdTKIBsNrceW0Dntz3`, which is `DEPLOYED`.

```
$ curl -s -XPUT 'http://127.0.0.1:9200/client-emails-v1/_mapping' -H 'Content-Type: application/json' -d '{"_meta":{"schema_version":1}}'; echo
{"acknowledged":true}
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'index|Startup check passed'
api-1  | INFO:     app.bootstrap.checks: Cluster setting action.auto_create_index is already -client-emails*,-documents*,+*
api-1  | INFO:     app.bootstrap.checks: Found index client-emails-v1 behind alias client-emails at schema version 1
api-1  | INFO:     app.bootstrap.checks: Found index documents-v1 behind alias documents at schema version 1
api-1  | INFO:     app.bootstrap.checks: Startup check passed
(exit 0)

$ uuids | diff - /tmp/nevis-0018-uuids.txt && echo 'uuids unchanged after restore'
uuids unchanged after restore
(exit 0)

$ rm /tmp/nevis-0018-uuids.txt
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cluster/settings?flat_settings=true'; echo
{"persistent":{"action.auto_create_index":"-client-emails*,-documents*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cat/aliases/documents,client-emails?h=alias,index&s=alias'
client-emails client-emails-v1
documents     documents-v1
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_ingest/pipeline/documents-ingest?filter_path=*.version,*.processors.text_embedding.model_id'; echo
{"documents-ingest":{"version":1,"processors":[{"text_embedding":{"model_id":"s1MdTKIBsNrceW0Dntz3"}}]}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_search/pipeline/documents-hybrid?filter_path=*.version,*.request_processors.neural_query_enricher.default_model_id'; echo
{"documents-hybrid":{"version":1,"request_processors":[{"neural_query_enricher":{"default_model_id":"s1MdTKIBsNrceW0Dntz3"}}]}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_plugins/_ml/models/s1MdTKIBsNrceW0Dntz3?filter_path=model_state'; echo
{"model_state":"DEPLOYED"}
(exit 0)

$ git status --porcelain
 M README.md
 M app/bootstrap/checks.py
 M app/bootstrap/pipelines.py
 M meta/research/2026-12-01-search-api-architecture.md
 M tests/integration/conftest.py
 M tests/unit/conftest.py
 M tests/unit/fakes.py
 M tests/unit/test_checks.py
 M tests/unit/test_main.py
?? app/bootstrap/indices.py
?? app/bootstrap/resources/mappings/
?? app/bootstrap/versioned.py
?? tests/integration/test_indices.py
?? tests/unit/test_indices.py
(exit 0)
```

Result: as the plan expects.

- First `make up`: `Set cluster setting action.auto_create_index to
  -client-emails*,-documents*,+*`, then `Created index client-emails-v1
  …`, then `Created index documents-v1 …`, then `Startup check passed`.
  The persistent settings hold the list; the stray write to
  `documents-stray` answers `index_not_found_exception` naming
  `[-documents*]`, and `documents-stray HTTP 404` shows nothing was
  created. Both aliases point at their `-v1` index, both indices and the
  cluster are `green`, and the documents mapping has `schema_version` 1
  and `dynamic` `strict`.
- Second `make up`: `… is already -client-emails*,-documents*,+*`, both
  `Found index …` lines, no `Created index`, `uuids unchanged`.
- Schema version 2: the api `exited 3` with `StartupCheckError: Index
  client-emails-v1 is at schema version 2, expected 1. … make clean …`,
  then `Application startup failed`.
- Restored: the api is `running`, both `Found index …` lines, `uuids
  unchanged after restore`.
- `git status --porcelain` lists only the files in "Desired End State"
  (the plan is already committed; this validation file is written after
  the run).
