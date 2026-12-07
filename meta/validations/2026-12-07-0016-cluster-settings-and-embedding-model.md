---
date: "2026-12-07"
type: validation
ticket: "0016"
plan: meta/plans/2026-12-07-0016-cluster-settings-and-embedding-model.md
---

# 0016: Cluster Settings and Embedding Model — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each phase's block as one script in one `wsl` call. Long
outputs are filtered with `grep` or `tail`, shown in the command. `make`
exits 2 whenever its recipe fails.

## Phase 1: `make up` Recreates the api

### Before (old recipe `docker compose up -d --build --wait`)

First run. Compose did recreate the api this time: the container's image
equals the tagged image and the probe is there.

```
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose ps --format '{{.Service}} {{.State}}'
api running
ollama running
opensearch running
(exit 0)

$ docker inspect nevis-opensearch-1 nevis-ollama-1 --format '{{.Name}} {{.Id}} {{.State.StartedAt}}'
/nevis-opensearch-1 b8a77525d08cb30265d2f3b65e15402e7907ff4c421eecd466a75c3a894a5c94 2026-12-07T11:02:21.656117606Z
/nevis-ollama-1 3fd9a724b81cc26dd84ebd5d6a5b4ddee85225dcea648d6cc3423b85959b04cf 2026-12-07T11:02:21.646045323Z
(exit 0)

$ date +%s > app/stale_probe.txt; cat app/stale_probe.txt
1796641385
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ docker inspect nevis-api-1 --format 'container image {{.Image}}'
container image sha256:49234050ffd03c020ad2d1b2695add70d95c3e59c4334c2aced14531b2a458d4
(exit 0)

$ docker image inspect nevis-search-api:runtime --format 'tagged image    {{.Id}}'
tagged image    sha256:49234050ffd03c020ad2d1b2695add70d95c3e59c4334c2aced14531b2a458d4
(exit 0)

$ docker compose exec -T api cat /app/app/stale_probe.txt
1796641385
(exit 0)

```

Second run, with the stack already up and a new probe value. This one
reproduces 0015's stale container: the container runs the old image and
shows the first run's timestamp (`1796641385`), not the new one
(`1796641409`).

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ date +%s > app/stale_probe.txt; cat app/stale_probe.txt
1796641409
(exit 0)

$ make up 2>&1 | grep -E "api|Built|Recreat|Started|Running" | tail -6
 api  Built
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
 Container nevis-api-1  Running
 Container nevis-api-1  Waiting
 Container nevis-api-1  Healthy
(exit 0)

$ docker inspect nevis-api-1 --format 'container image {{.Image}}'
container image sha256:49234050ffd03c020ad2d1b2695add70d95c3e59c4334c2aced14531b2a458d4
(exit 0)

$ docker image inspect nevis-search-api:runtime --format 'tagged image    {{.Id}}'
tagged image    sha256:9675cdcbfa61d4daf25e9ec7e62ad4b85a92b725e29e527286c166a5acbd501f
(exit 0)

$ docker compose exec -T api cat /app/app/stale_probe.txt
1796641385
(exit 0)

$ docker compose version
Docker Compose version v2.38.2
(exit 0)

```

### After (new recipe: `build api`, `up -d --wait --force-recreate api`, `up -d --wait`)

```
$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ docker inspect nevis-opensearch-1 nevis-ollama-1 --format '{{.Name}} {{.Id}} {{.State.StartedAt}}'
/nevis-opensearch-1 b8a77525d08cb30265d2f3b65e15402e7907ff4c421eecd466a75c3a894a5c94 2026-12-07T11:02:21.656117606Z
/nevis-ollama-1 3fd9a724b81cc26dd84ebd5d6a5b4ddee85225dcea648d6cc3423b85959b04cf 2026-12-07T11:02:21.646045323Z
(exit 0)

$ date +%s > app/stale_probe.txt; cat app/stale_probe.txt
1796641435
(exit 0)

$ make up 2>&1 | grep -E "Recreat|Started|Running|Healthy" | tail -8
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
 Container nevis-api-1  Running
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker inspect nevis-api-1 --format 'container image {{.Image}}'
container image sha256:1ed4eb769c988fbd190a1ee63afb248d280d4656d6076caa32f1f79e00231963
(exit 0)

$ docker image inspect nevis-search-api:runtime --format 'tagged image    {{.Id}}'
tagged image    sha256:1ed4eb769c988fbd190a1ee63afb248d280d4656d6076caa32f1f79e00231963
(exit 0)

$ docker compose exec -T api cat /app/app/stale_probe.txt
1796641435
(exit 0)

$ docker inspect nevis-opensearch-1 nevis-ollama-1 --format '{{.Name}} {{.Id}} {{.State.StartedAt}}'
/nevis-opensearch-1 b8a77525d08cb30265d2f3b65e15402e7907ff4c421eecd466a75c3a894a5c94 2026-12-07T11:02:21.656117606Z
/nevis-ollama-1 3fd9a724b81cc26dd84ebd5d6a5b4ddee85225dcea648d6cc3423b85959b04cf 2026-12-07T11:02:21.646045323Z
(exit 0)

$ docker compose logs api 2>&1 | tail -3
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)

$ rm app/stale_probe.txt
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ docker compose exec -T api ls /app/app/stale_probe.txt
ls: cannot access '/app/app/stale_probe.txt': No such file or directory
(exit 2)

$ make down 2>&1 | tail -3
 Network nevis_search  Removing
 Network nevis_llm  Removed
 Network nevis_search  Removed
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ docker compose ps --format '{{.Service}} {{.State}}'
api running
ollama running
opensearch running
(exit 0)

$ git status --porcelain
 M Makefile
(exit 0)

```

The container's image equals the tagged image after each `make up`, the
probe shows the new timestamp and then is gone, and `opensearch` and
`ollama` keep their container IDs and `StartedAt`. From a stopped stack,
`make up` exits 0 with all three services running.

## Phase 2: Failing Tests

Run with the new tests, fakes and integration module in place, before any
change under `app/`.

```
$ git status --porcelain app/
(exit 0)

$ make test-unit 2>&1 | grep -E 'Error|ERROR collecting|Interrupted|passed|failed|error'
collected 60 items / 2 errors / 6 deselected / 54 selected
__________ ERROR collecting tests/integration/test_embedding_model.py __________
ImportError while importing test module '/app/tests/integration/test_embedding_model.py'.
E   ImportError: cannot import name 'ensure_embedding_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
__________________ ERROR collecting tests/unit/test_checks.py __________________
ImportError while importing test module '/app/tests/unit/test_checks.py'.
E   ImportError: cannot import name 'NotReady' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
======================= 6 deselected, 2 errors in 4.41s ========================
make: *** [Makefile:67: test-unit] Error 2
(exit 2)

$ make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|ImportError|passed|failed'
ImportError while importing test module '/app/tests/integration/test_embedding_model.py'.
E   ImportError: cannot import name 'ensure_embedding_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ImportError while importing test module '/app/tests/unit/test_checks.py'.
E   ImportError: cannot import name 'NotReady' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ERROR tests/integration/test_embedding_model.py
ERROR tests/unit/test_checks.py
FAILED tests/unit/test_config.py::test_defaults_follow_the_design - Assertion...
FAILED tests/unit/test_config.py::test_rejects_a_content_hash_that_is_not_sha256[empty]
FAILED tests/unit/test_config.py::test_rejects_a_content_hash_that_is_not_sha256[short]
FAILED tests/unit/test_config.py::test_rejects_a_content_hash_that_is_not_sha256[63-hex]
FAILED tests/unit/test_config.py::test_rejects_a_content_hash_that_is_not_sha256[not-hex]
FAILED tests/unit/test_config.py::test_a_content_hash_is_stripped_and_lower_cased
FAILED tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default
============= 7 failed, 47 passed, 6 deselected, 2 errors in 3.35s =============
(exit 2)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|ImportError|Interrupted|passed|failed'
ImportError while importing test module '/app/tests/integration/test_embedding_model.py'.
E   ImportError: cannot import name 'ensure_embedding_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ImportError while importing test module '/app/tests/unit/test_checks.py'.
E   ImportError: cannot import name 'NotReady' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ERROR tests/integration/test_embedding_model.py
ERROR tests/unit/test_checks.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
(exit 2)

$ make test-integration TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|ImportError|passed|failed'
ImportError while importing test module '/app/tests/integration/test_embedding_model.py'.
E   ImportError: cannot import name 'ensure_embedding_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ImportError while importing test module '/app/tests/unit/test_checks.py'.
E   ImportError: cannot import name 'NotReady' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ERROR tests/integration/test_embedding_model.py
ERROR tests/unit/test_checks.py
(exit 2)

$ make lint 2>&1 | grep -E '^[A-Z]+[0-9]+|-->|Found|already|fixable|Error'
SIM300 [*] Yoda condition detected
   --> tests/unit/test_checks.py:241:12
Found 1 error.
[*] 1 fixable with `--fix`.
make: *** [Makefile:57: lint] Error 1
(exit 2)

```

`make test-unit` stops at collection (`NotReady` and
`ensure_embedding_model` don't exist yet). With
`--continue-on-collection-errors`, the seven new and changed
`test_config.py` tests fail (no `embedding_model_content_hash` setting,
`.env.example` lacks it) and every other unit test passes, including
`test_main.py`: it imports from `tests.unit.fakes`, which exists, so it
doesn't fail on the import as the plan expected, and the default-steps test
passes on the 0015 `STEPS`.

The `TOOLS=` override doesn't reach `make test-integration`, which runs
pytest through `TEST_COMPOSE`. As in 0015, it was re-run with the option in
a throwaway compose override in WSL's `/tmp`. The three existing
integration tests pass; `test_embedding_model.py` errors on the import.
`make lint` failed on a `SIM300` in the new STEPS-order test (ruff reads
`checks.STEPS` as a constant), not on `I001`. The `make lint` run below,
from later in this phase, still fails with SIM300 (now at line 243): the
test was rewritten as `assert (...) == checks.STEPS` after that run,
before Phase 3, and lint passes in Phase 3's `make check`.

```
$ make lint 2>&1 | grep -E '^[A-Z]+[0-9]+|-->|Found|already|fixable|Error'
SIM300 [*] Yoda condition detected
   --> tests/unit/test_checks.py:243:12
Found 1 error.
[*] 1 fixable with `--fix`.
make: *** [Makefile:57: lint] Error 1
(exit 2)

$ printf 'services:\n  tools:\n    environment:\n      PYTEST_ADDOPTS: --continue-on-collection-errors\n' > /tmp/nevis-0016-addopts.yml && cat /tmp/nevis-0016-addopts.yml
services:
  tools:
    environment:
      PYTEST_ADDOPTS: --continue-on-collection-errors
(exit 0)

$ make test-integration TEST_COMPOSE='docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml -f /tmp/nevis-0016-addopts.yml' 2>&1 | grep -E '^(FAILED|ERROR)|ImportError|passed|failed'
ImportError while importing test module '/app/tests/integration/test_embedding_model.py'.
E   ImportError: cannot import name 'ensure_embedding_model' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ImportError while importing test module '/app/tests/unit/test_checks.py'.
E   ImportError: cannot import name 'NotReady' from 'app.bootstrap.checks' (/app/app/bootstrap/checks.py)
ERROR tests/integration/test_embedding_model.py
ERROR tests/unit/test_checks.py
================== 3 passed, 57 deselected, 2 errors in 3.64s ==================
(exit 2)

$ rm /tmp/nevis-0016-addopts.yml
(exit 0)

```

### Before state for Phase 4

The first run of the Phase 4 block below compared the raw model search
output with `diff`, which failed on the `took` field alone (`27` vs `10`)
while the hits were identical:

```
$ curl -s -XPOST $OS/_plugins/_ml/models/_search -H 'Content-Type: application/json' -d "$MODELS" | diff - /tmp/models-before.json && echo 'models unchanged'
1c1
< {"took":10,...,"hits":[{"_index":".plugins-ml-model","_id":"s1MdTKIBsNrceW0Dntz3","_version":27,"_seq_no":182,...,"_source":{"model_state":"DEPLOYED","model_content_hash_value":"25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"}}]}}
---
> {"took":27,...,"hits":[{"_index":".plugins-ml-model","_id":"s1MdTKIBsNrceW0Dntz3","_version":27,"_seq_no":182,...,"_source":{"model_state":"DEPLOYED","model_content_hash_value":"25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"}}]}}
(exit 1)
```

So both model searches go through `python3` to keep only `hits.hits`
(with `_version` and `_seq_no`, so a write to the model would still show),
and the whole block was run again. `$MODELS` and `$TASKS` are the plan's
queries.

```
$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ sleep 30
(exit 0)

$ until curl -s $OS/_plugins/_ml/models/s1MdTKIBsNrceW0Dntz3 | grep -q '"model_state":"DEPLOYED"'; do sleep 2; done; echo deployed
deployed
(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"; echo
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/_search -H 'Content-Type: application/json' -d "$MODELS" | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["hits"]["hits"]))' > /tmp/models-before.json; cat /tmp/models-before.json
[{"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3", "_version": 30, "_seq_no": 185, "_primary_term": 9, "_score": 0.0, "_source": {"model_state": "DEPLOYED", "model_content_hash_value": "25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"}}]
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H 'Content-Type: application/json' -d "$TASKS" | python3 -c 'import json,sys; print(sorted(h["_id"] for h in json.load(sys.stdin)["hits"]["hits"]))' > /tmp/tasks-before.txt; cat /tmp/tasks-before.txt
['65srUKIBe8a8_vom6O7m', '6H4ZUKIB6b2fWUqQzAmj', 'ERc2UKIBxuBABho8-rNf', 'T3QYUKIB71TDsGkIcagW', 'TnQYUKIB71TDsGkIZ6gu', 'TsMzUKIBezoTbdTWTOjC', 'Un0tUKIBxGVAuzqRowJA', 'W8QjUKIBoA70Qu4EGE4d', 'aO0VUKIBvenzaedVpNZG', 'sVMdTKIBsNrceW0DmtwI', 'tFMdTKIBsNrceW0D6tym']
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ sleep 10
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'app.bootstrap|Application startup'
api-1  | INFO:     app.bootstrap.checks: Waiting up to 120.0 s for OpenSearch to report yellow or green
api-1  | INFO:     app.bootstrap.checks: OpenSearch cluster is green (attempt 1)
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/_search -H 'Content-Type: application/json' -d "$MODELS" | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["hits"]["hits"]))' | diff - /tmp/models-before.json && echo 'models unchanged'
models unchanged
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H 'Content-Type: application/json' -d "$TASKS" | python3 -c 'import json,sys; print(sorted(h["_id"] for h in json.load(sys.stdin)["hits"]["hits"]))' | diff - /tmp/tasks-before.txt && echo 'tasks unchanged'
tasks unchanged
(exit 0)

$ cat /tmp/nevis-0016-wrong-hash.yml
services:
  api:
    environment:
      EMBEDDING_MODEL_CONTENT_HASH: c15f0d2e62d872be5b5bc6c84d2e0f4921541e29fefbef51d59cc10a8ae30e0f
(exit 0)

$ docker compose -f docker-compose.yml -f /tmp/nevis-0016-wrong-hash.yml up -d --no-deps --force-recreate api 2>&1 | tail -2
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
(exit 0)

$ sleep 15
(exit 0)

$ docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
api running 0
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'StartupCheckError|Application startup'
api-1  | INFO:     Application startup complete.
(exit 0)

$ rm /tmp/nevis-0016-wrong-hash.yml /tmp/models-before.json /tmp/tasks-before.txt
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ sleep 10
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'Startup check passed'
api-1  | INFO:     app.bootstrap.checks: Startup check passed
(exit 0)

$ git status --porcelain
 M Makefile
 M README.md
 M tests/unit/conftest.py
 M tests/unit/test_checks.py
 M tests/unit/test_config.py
 M tests/unit/test_main.py
?? meta/validations/2026-12-07-0016-cluster-settings-and-embedding-model.md
?? tests/integration/test_embedding_model.py
?? tests/unit/fakes.py
(exit 0)

```

Before the change: the api log has only step 1, and with the 1.0.1 hash
the api keeps running (`running 0`, `Application startup complete`).

## Phase 3: Implementation

A first `make check` failed on ruff `ASYNC109` (an async function with a
`timeout` parameter), so `poll_until`'s argument is `within`. The next
failed one test, `test_a_content_hash_is_stripped_and_lower_cased`:
pydantic checks `StringConstraints(pattern=...)` before it strips and
lower-cases, so the hash is checked in an `AfterValidator` instead, as the
URL settings already are. Final runs:

```
$ make format 2>&1 | tail -1
24 files left unchanged
(exit 0)

$ make test-unit 2>&1 | tail -1
====================== 100 passed, 8 deselected in 5.66s =======================
(exit 0)

$ make check 2>&1 | grep -E 'Found|All checks|already formatted|Success|error:|TOTAL|Required|FAILED|passed|failed'
All checks passed!
24 files already formatted
Success: no issues found in 24 source files
TOTAL     194      0     36      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
====================== 103 passed, 5 deselected in 8.38s =======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|^E  |PASSED|passed|failed|error'
====================== 5 passed, 103 deselected in 43.92s ======================
(exit 0)

$ grep -n "decided in 0016" meta/research/2026-12-01-search-api-architecture.md
194:  start fails until one is deleted (decided in 0016). The assignment runs
(exit 0)
```

`make test-integration` runs five tests: the two new ones in
`test_embedding_model.py` (register and deploy on the fresh `nevis-test`
volume, then a second run) and the three existing ones. The only "decided
in 0016" left in the design is the "Concurrent starts" line; row 3 now
states the hash check.

## Phase 4: `make up` Reuses the Dev Model; a Wrong Hash Stops the api

After Phase 3, the same block as in Phase 2:

```
$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ sleep 30
(exit 0)

$ until curl -s $OS/_plugins/_ml/models/s1MdTKIBsNrceW0Dntz3 | grep -q '"model_state":"DEPLOYED"'; do sleep 2; done; echo deployed
deployed
(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"; echo
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/_search -H 'Content-Type: application/json' -d "$MODELS" | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["hits"]["hits"]))' > /tmp/models-before.json; cat /tmp/models-before.json
[{"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3", "_version": 33, "_seq_no": 188, "_primary_term": 10, "_score": 0.0, "_source": {"model_state": "DEPLOYED", "model_content_hash_value": "25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"}}]
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H 'Content-Type: application/json' -d "$TASKS" | python3 -c 'import json,sys; print(sorted(h["_id"] for h in json.load(sys.stdin)["hits"]["hits"]))' > /tmp/tasks-before.txt; cat /tmp/tasks-before.txt
['65srUKIBe8a8_vom6O7m', '6H4ZUKIB6b2fWUqQzAmj', 'ERc2UKIBxuBABho8-rNf', 'Nmo9UKIBhsBTL3YNKlV4', 'T3QYUKIB71TDsGkIcagW', 'TnQYUKIB71TDsGkIZ6gu', 'TsMzUKIBezoTbdTWTOjC', 'Un0tUKIBxGVAuzqRowJA', 'W8QjUKIBoA70Qu4EGE4d', 'aO0VUKIBvenzaedVpNZG', 'sVMdTKIBsNrceW0DmtwI', 'tFMdTKIBsNrceW0D6tym']
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ sleep 10
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'app.bootstrap|Application startup'
api-1  | INFO:     app.bootstrap.checks: Waiting up to 120.0 s for OpenSearch to report yellow or green
api-1  | INFO:     app.bootstrap.checks: OpenSearch cluster is green
api-1  | INFO:     app.bootstrap.checks: Cluster setting plugins.ml_commons.only_run_on_ml_node is already false
api-1  | INFO:     app.bootstrap.checks: Embedding model s1MdTKIBsNrceW0Dntz3 is deployed
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/_search -H 'Content-Type: application/json' -d "$MODELS" | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["hits"]["hits"]))' | diff - /tmp/models-before.json && echo 'models unchanged'
models unchanged
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H 'Content-Type: application/json' -d "$TASKS" | python3 -c 'import json,sys; print(sorted(h["_id"] for h in json.load(sys.stdin)["hits"]["hits"]))' | diff - /tmp/tasks-before.txt && echo 'tasks unchanged'
tasks unchanged
(exit 0)

$ cat /tmp/nevis-0016-wrong-hash.yml
services:
  api:
    environment:
      EMBEDDING_MODEL_CONTENT_HASH: c15f0d2e62d872be5b5bc6c84d2e0f4921541e29fefbef51d59cc10a8ae30e0f
(exit 0)

$ docker compose -f docker-compose.yml -f /tmp/nevis-0016-wrong-hash.yml up -d --no-deps --force-recreate api 2>&1 | tail -2
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
(exit 0)

$ sleep 15
(exit 0)

$ docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
api exited 3
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'StartupCheckError|Application startup'
api-1  |     raise StartupCheckError(
api-1  | app.bootstrap.checks.StartupCheckError: Embedding model s1MdTKIBsNrceW0Dntz3 is TORCH_SCRIPT with content hash 25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439, expected TORCH_SCRIPT with c15f0d2e62d872be5b5bc6c84d2e0f4921541e29fefbef51d59cc10a8ae30e0f (EMBEDDING_MODEL_CONTENT_HASH for version 1.0.2). Set the hash that matches EMBEDDING_MODEL_VERSION, or remove the model.
api-1  | ERROR:    Application startup failed. Exiting.
(exit 0)

$ rm /tmp/nevis-0016-wrong-hash.yml /tmp/models-before.json /tmp/tasks-before.txt
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ sleep 10
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'Startup check passed'
api-1  | INFO:     app.bootstrap.checks: Startup check passed
(exit 0)

$ git status --porcelain
 M .env.example
 M Makefile
 M README.md
 M app/bootstrap/checks.py
 M app/config.py
 M meta/plans/2026-12-07-0016-cluster-settings-and-embedding-model.md
 M meta/research/2026-12-01-search-api-architecture.md
 M tests/unit/conftest.py
 M tests/unit/test_checks.py
 M tests/unit/test_config.py
 M tests/unit/test_main.py
?? meta/validations/2026-12-07-0016-cluster-settings-and-embedding-model.md
?? tests/integration/test_embedding_model.py
?? tests/unit/fakes.py
(exit 0)

```

`make up` exits 0. The api log shows the cluster `green`, the setting
already `false`, `Embedding model s1MdTKIBsNrceW0Dntz3 is deployed` (the
0009 model) and `Startup check passed` before `Application startup
complete`. Models and tasks are unchanged (AC6). With the 1.0.1 hash the api
exits with code 3, naming the model, both hashes and
`EMBEDDING_MODEL_CONTENT_HASH`, then `Application startup failed`. The final
`make up` brings it back with the check passed; the dev stack is left
running that way, with the override and the `/tmp` files removed. The task
`Nmo9UKIB…` that appeared since the Phase 2 run is ML Commons' own redeploy
after the stack restarted at the first `make up` (the `sleep 30` lets it
finish before the snapshot).

## Review round 1 fixes

Fixes for review 1 (`meta/reviews/prs/0016-cluster-settings-and-embedding-model-review-1.md`):
major 1 and minors 2, 3, 12, 13 and 14.

### Probe: can an in-flight register task be tied to the model? (major 1)

On a throwaway compose project, `nevis-probe16b` (the test override plus
a scratch override publishing OpenSearch on `127.0.0.1:9201`), removed
with `down -v` at the end of each block. `r1-probe.py register` sets
`only_run_on_ml_node` to false, sends the register call, then every 0.2 s
prints, whenever it changes: `GET _plugins/_ml/tasks/<task_id>`, a
`_plugins/_ml/tasks/_search` for `task_type` `REGISTER_MODEL` in state
`CREATED` or `RUNNING` (`running_register_tasks`), the step's model search
by `name.keyword` (`models`) and `_plugins/_ml/model_groups/_search`
(`groups`). `r1-probe.py state` prints the same searches once, plus every
task's `_source`.

```
$ $P up -d --wait opensearch 2>&1 | tail -1
 Container nevis-probe16b-opensearch-1  Healthy
(exit 0)

$ python3 $S/r1-probe.py register
setting {'acknowledged': True, 'persistent': {'plugins': {'ml_commons': {'only_run_on_ml_node': 'false'}}}, 'transient': {}}
t=0.00 register -> {'task_id': 'rZ5KUKIB8lDXUk2ZmKyO', 'status': 'CREATED'}
t=0.55 {"groups": [["q55KUKIB8lDXUk2Zl6x8", {"latest_version": 1, "name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}]], "models": [], "running_register_tasks": [["rZ5KUKIB8lDXUk2ZmKyO", {"create_time": 1796643395531, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643395531, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["KbGyWDizSgC_g90-QFXMbQ"]}]], "task": {"create_time": 1796643395531, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643395531, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["KbGyWDizSgC_g90-QFXMbQ"]}}
t=1.68 {"groups": [["q55KUKIB8lDXUk2Zl6x8", {"latest_version": 1, "name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}]], "models": [], "running_register_tasks": [["rZ5KUKIB8lDXUk2ZmKyO", {"create_time": 1796643395531, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643396861, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["KbGyWDizSgC_g90-QFXMbQ"]}]], "task": {"create_time": 1796643395531, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643396861, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["KbGyWDizSgC_g90-QFXMbQ"]}}
t=2.20 {"groups": [["q55KUKIB8lDXUk2Zl6x8", {"latest_version": 1, "name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}]], "models": [["r55KUKIB8lDXUk2Znqwa", {"model_group_id": "q55KUKIB8lDXUk2Zl6x8", "model_state": "REGISTERING"}]], "running_register_tasks": [["rZ5KUKIB8lDXUk2ZmKyO", {"create_time": 1796643395531, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643396861, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["KbGyWDizSgC_g90-QFXMbQ"]}]], "task": {"create_time": 1796643395531, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643396861, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["KbGyWDizSgC_g90-QFXMbQ"]}}
t=19.31 {"groups": [["q55KUKIB8lDXUk2Zl6x8", {"latest_version": 1, "name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}]], "models": [["r55KUKIB8lDXUk2Znqwa", {"model_group_id": "q55KUKIB8lDXUk2Zl6x8", "model_state": "REGISTERED"}]], "running_register_tasks": [["rZ5KUKIB8lDXUk2ZmKyO", {"create_time": 1796643395531, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643396861, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["KbGyWDizSgC_g90-QFXMbQ"]}]], "task": {"create_time": 1796643395531, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643414516, "model_id": "r55KUKIB8lDXUk2Znqwa", "state": "COMPLETED", "task_type": "REGISTER_MODEL", "worker_node": ["KbGyWDizSgC_g90-QFXMbQ"]}}
(exit 0)

$ python3 $S/r1-probe.py state
running_register_tasks []
models [["r55KUKIB8lDXUk2Znqwa", {"model_state": "REGISTERED", "model_group_id": "q55KUKIB8lDXUk2Zl6x8"}]]
groups [["q55KUKIB8lDXUk2Zl6x8", {"latest_version": 1, "name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}]]
task rZ5KUKIB8lDXUk2ZmKyO {"create_time": 1796643395531, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643414516, "model_id": "r55KUKIB8lDXUk2Znqwa", "state": "COMPLETED", "task_type": "REGISTER_MODEL", "worker_node": ["KbGyWDizSgC_g90-QFXMbQ"]}
(exit 0)

== restart mid-register (kill node during download)
$ python3 $S/r1-probe.py state >/dev/null; curl -s -XPOST localhost:9201/_plugins/_ml/models/_register -H Content-Type:application/json -d "{\"name\":\"other/probe\",\"version\":\"1\",\"model_format\":\"TORCH_SCRIPT\"}"; echo
{"task_id":"sp5KUKIB8lDXUk2Z5Kyo","status":"CREATED"}
(exit 0)

$ $P down -v 2>&1 | tail -1
 Network nevis-probe16b_search  Removed
(exit 0)

```

The first block's last step, under a heading the script echoed, only sent
a register call for a name that isn't a pretrained model, then took the
cluster down without restarting it; the restart is in the second block.
That block sends two register calls for different names, then restarts
the node mid-register.

```
$ $P up -d --wait opensearch 2>&1 | tail -1
 Container nevis-probe16b-opensearch-1  Healthy
(exit 0)

$ curl -s -XPUT localhost:9201/_cluster/settings $J -d "{\"persistent\":{\"plugins.ml_commons.only_run_on_ml_node\":false}}"; echo
{"acknowledged":true,"persistent":{"plugins":{"ml_commons":{"only_run_on_ml_node":"false"}}},"transient":{}}
(exit 0)

$ curl -s -XPOST localhost:9201/_plugins/_ml/models/_register $J -d "{\"name\":\"huggingface/sentence-transformers/all-MiniLM-L6-v2\",\"version\":\"1.0.2\",\"model_format\":\"TORCH_SCRIPT\"}"; echo
{"task_id":"1aBLUKIB8v5Cd5xIlpSC","status":"CREATED"}
(exit 0)

$ curl -s -XPOST localhost:9201/_plugins/_ml/models/_register $J -d "{\"name\":\"huggingface/sentence-transformers/all-distilroberta-v1\",\"version\":\"1.0.2\",\"model_format\":\"TORCH_SCRIPT\"}"; echo
{"task_id":"16BLUKIB8v5Cd5xIl5Q3","status":"CREATED"}
(exit 0)

$ sleep 0.5; python3 $S/r1-probe.py state
running_register_tasks [["1aBLUKIB8v5Cd5xIlpSC", {"last_update_time": 1796643461331, "create_time": 1796643460383, "is_async": true, "function_name": "TEXT_EMBEDDING", "worker_node": ["dQtfZh9xSGGnv3wCyo2cOw"], "state": "CREATED", "task_type": "REGISTER_MODEL"}], ["16BLUKIB8v5Cd5xIl5Q3", {"last_update_time": 1796643461593, "create_time": 1796643460917, "is_async": true, "function_name": "TEXT_EMBEDDING", "worker_node": ["dQtfZh9xSGGnv3wCyo2cOw"], "state": "CREATED", "task_type": "REGISTER_MODEL"}]]
models [["2qBLUKIB8v5Cd5xImZTh", {"model_state": "REGISTERING", "model_group_id": "06BLUKIB8v5Cd5xIlJTT"}]]
groups [["06BLUKIB8v5Cd5xIlJTT", {"latest_version": 1, "name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}], ["1qBLUKIB8v5Cd5xIl5QH", {"latest_version": 1, "name": "huggingface/sentence-transformers/all-distilroberta-v1"}]]
task 1aBLUKIB8v5Cd5xIlpSC {"create_time": 1796643460383, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643461331, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["dQtfZh9xSGGnv3wCyo2cOw"]}
task 16BLUKIB8v5Cd5xIl5Q3 {"create_time": 1796643460917, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643461593, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["dQtfZh9xSGGnv3wCyo2cOw"]}
(exit 0)

$ $P restart opensearch 2>&1 | tail -1
 Container nevis-probe16b-opensearch-1  Started
(exit 0)

$ $P up -d --wait opensearch 2>&1 | tail -1
 Container nevis-probe16b-opensearch-1  Healthy
(exit 0)

$ sleep 60; python3 $S/r1-probe.py state
running_register_tasks [["1aBLUKIB8v5Cd5xIlpSC", {"last_update_time": 1796643461331, "create_time": 1796643460383, "is_async": true, "function_name": "TEXT_EMBEDDING", "worker_node": ["dQtfZh9xSGGnv3wCyo2cOw"], "state": "CREATED", "task_type": "REGISTER_MODEL"}], ["16BLUKIB8v5Cd5xIl5Q3", {"last_update_time": 1796643461593, "create_time": 1796643460917, "is_async": true, "function_name": "TEXT_EMBEDDING", "worker_node": ["dQtfZh9xSGGnv3wCyo2cOw"], "state": "CREATED", "task_type": "REGISTER_MODEL"}]]
models [["2qBLUKIB8v5Cd5xImZTh", {"model_state": "REGISTERING", "model_group_id": "06BLUKIB8v5Cd5xIlJTT"}]]
groups [["06BLUKIB8v5Cd5xIlJTT", {"latest_version": 1, "name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}], ["1qBLUKIB8v5Cd5xIl5QH", {"latest_version": 1, "name": "huggingface/sentence-transformers/all-distilroberta-v1"}]]
task 1aBLUKIB8v5Cd5xIlpSC {"create_time": 1796643460383, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643461331, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["dQtfZh9xSGGnv3wCyo2cOw"]}
task 16BLUKIB8v5Cd5xIl5Q3 {"create_time": 1796643460917, "function_name": "TEXT_EMBEDDING", "is_async": true, "last_update_time": 1796643461593, "state": "CREATED", "task_type": "REGISTER_MODEL", "worker_node": ["dQtfZh9xSGGnv3wCyo2cOw"]}
(exit 0)

$ $P down -v 2>&1 | tail -1
 Network nevis-probe16b_search  Removed
(exit 0)

```

Until it completes, a `REGISTER_MODEL` task holds only `task_type`,
`state`, `function_name` (`TEXT_EMBEDDING`), `worker_node` and timestamps:
no model name, group or ID. The tasks for MiniLM and for distilroberta
can't be told apart. The model document appears about 2.2 s after the
register call (the model group at once), and from then the step's name
search finds it `REGISTERING` and waits on it; the gap is those first
seconds. After a node restart both tasks stay `CREATED` (and the model
`REGISTERING`), so a `CREATED` task can't be told from a live one either.
An in-flight register task can't be reliably tied to the configured model,
so no code waits on it: the gap is written down in design 1.2
("Interrupted first start") and 8.7, and the two-models error now gives
the targeted fix.

### Failing tests (minors 2 and 3)

`test_two_models_with_the_configured_name_stop_startup` now checks that
the error gives `POST _plugins/_ml/models/<id>/_undeploy`, then
`DELETE _plugins/_ml/models/<id>`, and only after them `make clean`.
`test_a_model_in_another_state_stops_startup` checks that the error gives
`POST _plugins/_ml/models/<id>/_deploy` before the `DELETE`. Run before
any change under `app/`:

```
$ git status --porcelain app/
(exit 0)

$ make format 2>&1 | tail -1
1 file reformatted, 23 files left unchanged
(exit 0)

$ make test-unit 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
FAILED tests/unit/test_checks.py::test_a_model_in_another_state_stops_startup[DEPLOY_FAILED]
FAILED tests/unit/test_checks.py::test_a_model_in_another_state_stops_startup[PARTIALLY_DEPLOYED]
FAILED tests/unit/test_checks.py::test_two_models_with_the_configured_name_stop_startup
================== 3 failed, 97 passed, 8 deselected in 6.63s ==================
(exit 2)

```

`make format` rewrapped one line of the changed test. The three changed
tests fail on the old messages; every other unit test passes.

### After the change

The two messages in `ensure_embedding_model` changed; the README's step 3
failure list and design 6.7 now say the deploy timeout also bounds the
wait for a model to settle, and the README lists a model in another
state. The README was reworded once more after this run (text only).

```
$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ make format 2>&1 | tail -1
24 files left unchanged
(exit 0)

$ make check 2>&1 | grep -E 'Found|All checks|already formatted|Success|error:|TOTAL|Required|FAILED|passed|failed'
All checks passed!
24 files already formatted
Success: no issues found in 24 source files
TOTAL     194      0     36      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
====================== 103 passed, 5 deselected in 9.11s =======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|^E  |PASSED|passed|failed|error'
====================== 5 passed, 103 deselected in 44.51s ======================
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ timeout 300 bash -c "until curl -s \$OS/_plugins/_ml/models/s1MdTKIBsNrceW0Dntz3 | grep -q \"\\\"model_state\\\":\\\"DEPLOYED\\\"\"; do sleep 2; done"; echo deployed
deployed
(exit 0)

$ sleep 10; docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'app.bootstrap|Application startup'
api-1  | INFO:     app.bootstrap.checks: Waiting up to 120.0 s for OpenSearch to report yellow or green
api-1  | INFO:     app.bootstrap.checks: OpenSearch cluster is green
api-1  | INFO:     app.bootstrap.checks: Cluster setting plugins.ml_commons.only_run_on_ml_node is already false
api-1  | INFO:     app.bootstrap.checks: Embedding model s1MdTKIBsNrceW0Dntz3 is deployed
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
(exit 0)

$ git status --porcelain
 M README.md
 M app/bootstrap/checks.py
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/validations/2026-12-07-0016-cluster-settings-and-embedding-model.md
 M tests/unit/test_checks.py
?? meta/reviews/prs/0016-cluster-settings-and-embedding-model-review-1.md
(exit 0)

```

`make check` and `make test-integration` pass. The dev stack is running
with the startup check passed and MiniLM `s1MdTKIBsNrceW0Dntz3` deployed.
