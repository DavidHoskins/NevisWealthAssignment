---
date: "2026-12-07"
type: validation
ticket: "0017"
plan: meta/plans/2026-12-07-0017-ingest-and-search-pipelines.md
---

# 0017: Ingest and Search Pipelines — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each phase's block as one script in one `wsl` call. Long
outputs are filtered with `grep` or `tail`, shown in the command. `make`
exits 2 whenever its recipe fails. `wait_api` is the plan's function: it
waits until the api log shows `Startup check passed` or `Application
startup failed`.

## Phase 1: Failing Tests

### Before state for Phase 3

Expected: `Startup check passed`, no pipeline line, both `GET`s 404.

```
$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'app.bootstrap|Application startup'
api-1  | INFO:     app.bootstrap.checks: Waiting up to 120.0 s for OpenSearch to report yellow or green
api-1  | INFO:     app.bootstrap.checks: OpenSearch cluster is green
api-1  | INFO:     app.bootstrap.checks: Cluster setting plugins.ml_commons.only_run_on_ml_node is already false
api-1  | INFO:     app.bootstrap.checks: Embedding model s1MdTKIBsNrceW0Dntz3 not ready (attempt 1, model DEPLOYING); retrying in 0.5 s
api-1  | INFO:     app.bootstrap.checks: Embedding model s1MdTKIBsNrceW0Dntz3 not ready (attempt 2, model DEPLOYING); retrying in 1.0 s
api-1  | INFO:     app.bootstrap.checks: Embedding model s1MdTKIBsNrceW0Dntz3 not ready (attempt 3, model DEPLOYING); retrying in 2.0 s
api-1  | INFO:     app.bootstrap.checks: Embedding model s1MdTKIBsNrceW0Dntz3 not ready (attempt 4, model DEPLOYING); retrying in 4.0 s
api-1  | INFO:     app.bootstrap.checks: Embedding model s1MdTKIBsNrceW0Dntz3 is deployed
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
(exit 0)

$ curl -s -o /dev/null -w 'ingest HTTP %{http_code}\n' http://127.0.0.1:9200/_ingest/pipeline/documents-ingest
ingest HTTP 404
(exit 0)

$ curl -s -o /dev/null -w 'search HTTP %{http_code}\n' http://127.0.0.1:9200/_search/pipeline/documents-hybrid
search HTTP 404
(exit 0)

```

Result: as expected. The log has no pipeline line and both pipelines are
missing (404).

### Red runs

The tests were written first; `git status --porcelain app/` (last command)
shows no production code yet.

```
$ make test-unit 2>&1 | grep -E 'ERROR|Error|error|passed|failed|Interrupted' | tail -20
collected 65 items / 2 errors / 11 deselected / 54 selected
==================================== ERRORS ====================================
__________________ ERROR collecting tests/unit/test_checks.py __________________
ImportError while importing test module '/app/tests/unit/test_checks.py'.
E   ImportError: cannot import name 'ensure_ingest_pipeline' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
________________ ERROR collecting tests/unit/test_pipelines.py _________________
ImportError while importing test module '/app/tests/unit/test_pipelines.py'.
E   ModuleNotFoundError: No module named 'app.bootstrap.pipelines'
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_pipelines.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
======================= 11 deselected, 2 errors in 3.10s =======================
make: *** [Makefile:67: test-unit] Error 2
(exit 2)

$ make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|^E  .*(Error|assert)|passed|failed' | tail -30
E   ImportError: cannot import name 'ensure_ingest_pipeline' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
E   ModuleNotFoundError: No module named 'app.bootstrap.pipelines'
E       ValueError: not enough values to unpack (expected 1, got 0)
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_pipelines.py
FAILED tests/unit/test_main.py::test_create_app_runs_the_default_steps - Valu...
============ 1 failed, 53 passed, 11 deselected, 2 errors in 2.87s =============
(exit 2)

$ printf 'services:\n  tools:\n    environment:\n      PYTEST_ADDOPTS: --continue-on-collection-errors\n' > /tmp/nevis-0017-addopts.yml
(exit 0)

$ make test-integration TEST_COMPOSE='docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml -f /tmp/nevis-0017-addopts.yml' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|NotFoundError' | tail -30
E   ModuleNotFoundError: No module named 'app.bootstrap.pipelines'
E       opensearchpy.exceptions.NotFoundError: NotFoundError(404, '{}')
/opt/venv/lib/python3.12/site-packages/opensearchpy/connection/base.py:315: NotFoundError
INFO     app.bootstrap.checks:checks.py:283 Startup check passed
E       opensearchpy.exceptions.NotFoundError: NotFoundError(404, '{}')
/opt/venv/lib/python3.12/site-packages/opensearchpy/connection/base.py:315: NotFoundError
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_pipelines.py
FAILED tests/integration/test_pipelines.py::test_an_empty_cluster_gets_both_pipelines_at_version_1_with_the_deployed_model
FAILED tests/integration/test_pipelines.py::test_a_second_run_leaves_both_pipelines_untouched
FAILED tests/integration/test_pipelines.py::test_simulating_the_ingest_pipeline_on_a_400_word_document_gives_chunks_and_vectors
============ 3 failed, 5 passed, 57 deselected, 2 errors in 45.65s =============
(exit 2)

$ rm /tmp/nevis-0017-addopts.yml
(exit 0)

$ make lint 2>&1 | tail -25
6 |
7 |   PIPELINES = pytest.mark.parametrize(
  |
help: Organize imports
  |
3 | import pytest
  -
4 | from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE, Pipeline
  |

E501 Line too long (102 > 100)
  --> tests/unit/test_pipelines.py:62:101
   |
60 | def without_model_ids(pipeline: Pipeline, body: dict[str, Any]) -> list[dict[str, Any]]:
61 |     return [
62 |         {key: {k: v for k, v in value.items() if k != pipeline.field} for key, value in entry.items()}
   |                                                                                                     ^^
63 |         for entry in body[pipeline.processors]
64 |     ]
   |

Found 4 errors.
[*] 3 fixable with `--fix`.

make: *** [Makefile:57: lint] Error 1
(exit 2)

$ git status --porcelain app/
(exit 0)

```

Result: as the plan expects.

- `make test-unit` stops at collection: `ImportError: cannot import name
  'ensure_ingest_pipeline'` and `ModuleNotFoundError: No module named
  'app.bootstrap.pipelines'` (exit 2).
- With `--continue-on-collection-errors`: the same two collection errors,
  `test_main.py::test_create_app_runs_the_default_steps` fails (no
  pipeline write: `not enough values to unpack (expected 1, got 0)`), and
  the other 53 unit tests pass, including the 0016 tests now on the
  `errors` dict. `make` reports exit 2 (pytest exit 1).
- Integration: the unit collection errors, and the three new tests fail
  with `NotFoundError(404)`; the five existing integration tests pass.
- `make lint`: three `I001` (imports of the missing names) and one `E501`
  in the new `tests/unit/test_pipelines.py` helper. The `E501` was fixed
  at once by rewrapping the test helper (no behaviour change).

## Phase 2: Implementation

On the way, `make format` rewrapped one file, and `ruff check --fix`
sorted the new imports (`Step`) and turned the probe's `"…".split()` word
list in `tests/integration/test_pipelines.py` into a list literal (`SIM905`),
which was too long (`E501`). The test now uses a shorter list of eight
plain words; the chunk sizes depend only on the word count, so the
expected `[150, 150, 150, 43]` is unchanged. Then the final runs:

```
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ make test-unit 2>&1 | tail -3
tests/unit/test_pipelines.py .........                                   [100%]

====================== 126 passed, 11 deselected in 6.00s ======================
(exit 0)

$ make check 2>&1 | grep -vE '^\s*$' | grep -vE '^(platform|rootdir|configfile|testpaths|plugins|asyncio):' | tail -30
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
27 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 27 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
collected 137 items / 8 deselected / 129 selected
tests/component/test_app.py ...                                          [  2%]
tests/unit/test_asgi.py ..                                               [  3%]
tests/unit/test_checks.py .............................................. [ 39%]
.................                                                        [ 52%]
tests/unit/test_config.py .............................................  [ 87%]
tests/unit/test_main.py .......                                          [ 93%]
tests/unit/test_pipelines.py .........                                   [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________
Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     260      0     50      0   100%
7 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
====================== 129 passed, 8 deselected in 10.28s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E 'tests/integration|^(FAILED|ERROR)|passed|failed' | tail -20
tests/integration/test_embedding_model.py ..                             [ 25%]
tests/integration/test_pipelines.py ...                                  [ 62%]
tests/integration/test_stack.py ..                                       [ 87%]
tests/integration/test_startup_check.py .                                [100%]
====================== 8 passed, 129 deselected in 45.69s ======================
(exit 0)

$ grep -n 'version tag' meta/research/2026-12-01-search-api-architecture.md
(exit 1)

```

Result: `make test-unit` 126 passed; `make check` passes (lint, strict mypy,
129 unit and component tests, coverage 100%); `make test-integration`
passes all 8 (the 3 new in `test_pipelines.py`, the 5 existing); the design
has no `version tag` line left (grep exit 1).

## Phase 3: `make up` Creates, Then Finds, Both Pipelines; a Mismatch Stops the api

The Phase 2 runs had already rebuilt the dev api with the new code, so
its `make up` had created both pipelines. To show the first start, the
block begins by deleting them (the log before shows they were found at
version 1 with the model).

### Reset

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'pipeline|Startup check passed'
api-1  | INFO:     opensearch: GET http://opensearch:9200/_ingest/pipeline/documents-ingest [status:200 request:0.006s]
api-1  | INFO:     app.bootstrap.checks: Found ingest pipeline documents-ingest at version 1 with model s1MdTKIBsNrceW0Dntz3
api-1  | INFO:     opensearch: GET http://opensearch:9200/_search/pipeline/documents-hybrid [status:200 request:0.005s]
api-1  | INFO:     app.bootstrap.checks: Found search pipeline documents-hybrid at version 1 with model s1MdTKIBsNrceW0Dntz3
api-1  | INFO:     app.bootstrap.checks: Startup check passed
(exit 0)

$ curl -s -XDELETE http://127.0.0.1:9200/_ingest/pipeline/documents-ingest; echo
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE http://127.0.0.1:9200/_search/pipeline/documents-hybrid; echo
{"acknowledged":true}
(exit 0)

```

### First `make up`: both created

```
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'pipeline|Startup check passed|Application startup'
api-1  | WARNING:     opensearch: GET http://opensearch:9200/_ingest/pipeline/documents-ingest [status:404 request:0.004s]
api-1  | INFO:     opensearch: PUT http://opensearch:9200/_ingest/pipeline/documents-ingest [status:200 request:0.086s]
api-1  | INFO:     app.bootstrap.checks: Created ingest pipeline documents-ingest version 1 with model s1MdTKIBsNrceW0Dntz3
api-1  | WARNING:     opensearch: GET http://opensearch:9200/_search/pipeline/documents-hybrid [status:404 request:0.004s]
api-1  | INFO:     opensearch: PUT http://opensearch:9200/_search/pipeline/documents-hybrid [status:200 request:0.083s]
api-1  | INFO:     app.bootstrap.checks: Created search pipeline documents-hybrid version 1 with model s1MdTKIBsNrceW0Dntz3
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
(exit 0)

$ curl -s http://127.0.0.1:9200/_ingest/pipeline/documents-ingest | tee /tmp/nevis-0017-ingest.json; echo
{"documents-ingest":{"description":"documents-ingest v1","version":1,"processors":[{"script":{"source":"ctx.embedding_source = ctx.title + '\n\n' + ctx.content"}},{"text_chunking":{"algorithm":{"fixed_token_length":{"token_limit":150,"overlap_rate":0.2}},"field_map":{"embedding_source":"embedding_chunks"}}},{"text_embedding":{"model_id":"s1MdTKIBsNrceW0Dntz3","field_map":{"embedding_chunks":"embedding_chunks_vector"}}},{"remove":{"field":"embedding_source"}}]}}
(exit 0)

$ curl -s http://127.0.0.1:9200/_search/pipeline/documents-hybrid | tee /tmp/nevis-0017-search.json; echo
{"documents-hybrid":{"description":"documents-hybrid v1","version":1,"request_processors":[{"neural_query_enricher":{"default_model_id":"s1MdTKIBsNrceW0Dntz3"}}],"phase_results_processors":[{"normalization-processor":{"normalization":{"technique":"min_max"},"combination":{"technique":"arithmetic_mean","parameters":{"weights":[0.3,0.7]}}}}]}}
(exit 0)

```

### Second `make up`: both found, unchanged

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'pipeline|Startup check passed|Application startup'
api-1  | INFO:     opensearch: GET http://opensearch:9200/_ingest/pipeline/documents-ingest [status:200 request:0.004s]
api-1  | INFO:     app.bootstrap.checks: Found ingest pipeline documents-ingest at version 1 with model s1MdTKIBsNrceW0Dntz3
api-1  | INFO:     opensearch: GET http://opensearch:9200/_search/pipeline/documents-hybrid [status:200 request:0.004s]
api-1  | INFO:     app.bootstrap.checks: Found search pipeline documents-hybrid at version 1 with model s1MdTKIBsNrceW0Dntz3
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
(exit 0)

$ curl -s http://127.0.0.1:9200/_ingest/pipeline/documents-ingest | diff - /tmp/nevis-0017-ingest.json && echo 'ingest unchanged'
ingest unchanged
(exit 0)

$ curl -s http://127.0.0.1:9200/_search/pipeline/documents-hybrid | diff - /tmp/nevis-0017-search.json && echo 'search unchanged'
search unchanged
(exit 0)

```

### Search pipeline at version 2: the api stops

```
$ python3 -c 'import json; b = json.load(open("/tmp/nevis-0017-search.json"))["documents-hybrid"]; b["version"] = 2; print(json.dumps(b))' | curl -s -XPUT http://127.0.0.1:9200/_search/pipeline/documents-hybrid -H 'Content-Type: application/json' -d @-; echo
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
api-1  |     raise StartupCheckError(
api-1  | app.bootstrap.checks.StartupCheckError: The search pipeline documents-hybrid is at version 2, expected 1. Delete it with DELETE _search/pipeline/documents-hybrid and restart to create version 1.
api-1  | ERROR:    Application startup failed. Exiting.
(exit 0)

```

### Delete and `make up`: recreated, as before

```
$ curl -s -XDELETE http://127.0.0.1:9200/_search/pipeline/documents-hybrid; echo
{"acknowledged":true}
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'pipeline|Startup check passed'
api-1  | INFO:     opensearch: GET http://opensearch:9200/_ingest/pipeline/documents-ingest [status:200 request:0.003s]
api-1  | INFO:     app.bootstrap.checks: Found ingest pipeline documents-ingest at version 1 with model s1MdTKIBsNrceW0Dntz3
api-1  | WARNING:     opensearch: GET http://opensearch:9200/_search/pipeline/documents-hybrid [status:404 request:0.003s]
api-1  | INFO:     opensearch: PUT http://opensearch:9200/_search/pipeline/documents-hybrid [status:200 request:0.066s]
api-1  | INFO:     app.bootstrap.checks: Created search pipeline documents-hybrid version 1 with model s1MdTKIBsNrceW0Dntz3
api-1  | INFO:     app.bootstrap.checks: Startup check passed
(exit 0)

$ curl -s http://127.0.0.1:9200/_search/pipeline/documents-hybrid | diff - /tmp/nevis-0017-search.json && echo 'search recreated as before'
search recreated as before
(exit 0)

$ rm /tmp/nevis-0017-ingest.json /tmp/nevis-0017-search.json
(exit 0)

$ git status --porcelain
 M README.md
 M app/bootstrap/checks.py
 M meta/research/2026-12-01-search-api-architecture.md
 M tests/integration/conftest.py
 M tests/integration/test_embedding_model.py
 M tests/unit/conftest.py
 M tests/unit/fakes.py
 M tests/unit/test_checks.py
 M tests/unit/test_main.py
?? app/bootstrap/pipelines.py
?? app/bootstrap/resources/
?? meta/validations/2026-12-07-0017-ingest-and-search-pipelines.md
?? tests/integration/test_pipelines.py
?? tests/unit/test_pipelines.py
(exit 0)

```

Result: as expected.

- First start: `Created ingest pipeline documents-ingest version 1 with
  model s1MdTKIBsNrceW0Dntz3`, then the search pipeline, then `Startup
  check passed`. Both `GET`s show `"version":1` and the model ID.
- Second start: both `Found … at version 1 with model
  s1MdTKIBsNrceW0Dntz3`, no `Created`, and both definitions unchanged.
- Version 2: the api `exited` with code 3; the `StartupCheckError` names
  `search pipeline documents-hybrid`, version 2, expected 1 and `DELETE
  _search/pipeline/documents-hybrid`, then `Application startup failed`.
- After the `DELETE` and `make up`: the api is `running`, the search
  pipeline was created again and equals the first definition. The dev
  stack is left this way: MiniLM `s1MdTKIBsNrceW0Dntz3` deployed, both
  pipelines at version 1 with that ID.
- `git status --porcelain` lists only the files in "Desired End State" and
  this validation file (the plan's ticks came after this run).
