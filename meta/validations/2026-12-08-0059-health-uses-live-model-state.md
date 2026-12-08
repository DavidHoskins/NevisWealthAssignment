---
date: "2026-12-08"
type: validation
ticket: "0059"
plan: meta/plans/2026-12-08-0059-health-uses-live-model-state.md
---

# 0059: Health and Startup Use the Model's Live State: validation

Every command ran in WSL Ubuntu from `/mnt/f/Nevis-lanes/lane-a`, on the
`nevis-test` project only; the dev project `nevis` was not touched. `TC`
is `docker compose -p nevis-test -f docker-compose.yml -f
docker-compose.test.yml -f <scratch>/compose-api.yml`; the scratch override
gives the api its own image tag (`nevis-search-api:lane-a`), no published
port and `API_KEYS: integration-test-key`. `OS` is `TC exec -T opensearch
curl -s`; `API <path>` is a `urllib` GET from inside the api container.
Long outputs are trimmed of build and progress lines, as marked.

## 1. Hand check: the profile API on OpenSearch 3.10.1

### 1.1 Test stack with the api (old code)

```
$ TC up -d --build --wait api        (build lines trimmed)
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
 Container nevis-test-api-1  Healthy
(exit 0)
```

### 1.2 Model deployed

```
model id: vgucV6IBFP1cF6jZrJSv
$ OS localhost:9200/_plugins/_ml/profile/models/vgucV6IBFP1cF6jZrJSv?pretty
{
  "nodes" : {
    "oqA7eJoYTG-J1jREyj-OeA" : {
      "models" : {
        "vgucV6IBFP1cF6jZrJSv" : {
          "model_state" : "DEPLOYED",
          "predictor" : "org.opensearch.ml.engine.algorithms.text_embedding.TextEmbeddingDenseModel@d09096c",
          "target_worker_nodes" : [
            "oqA7eJoYTG-J1jREyj-OeA"
          ],
          "worker_nodes" : [
            "oqA7eJoYTG-J1jREyj-OeA"
          ],
          "memory_size_estimation_cpu" : 110147733,
          "memory_size_estimation_gpu" : 110147733
        }
      }
    }
  }
}
(exit 0)
$ OS localhost:9200/_plugins/_ml/models/vgucV6IBFP1cF6jZrJSv?pretty&filter_path=model_state,planning_worker_nodes,deploy_to_all_nodes,current_worker_node_count,planning_worker_node_count,auto_redeploy_retry_times
{
  "model_state" : "DEPLOYED",
  "auto_redeploy_retry_times" : 0,
  "planning_worker_node_count" : 1,
  "current_worker_node_count" : 1,
  "planning_worker_nodes" : [
    "oqA7eJoYTG-J1jREyj-OeA"
  ],
  "deploy_to_all_nodes" : true
}
(exit 0)
$ OS -XPOST localhost:9200/_plugins/_ml/_predict/text_embedding/vgucV6IBFP1cF6jZrJSv?filter_path=inference_results.output.shape -H Content-Type: application/json -d {"text_docs":["ping"],"target_response":["sentence_embedding"]}
{"inference_results":[{"output":[{"shape":[384]}]}]}(exit 0)
$ API /health
200 {"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
(exit 0)
```

`GET /_plugins/_ml/profile/models` (no ID) gave the same body.

### 1.3 Right after a restart on existing data

`TC down` (keeping volumes), `TC up -d --wait opensearch`, then each
tick: the profile (filtered to `model_state` and `worker_nodes`), the
stored record, and a one-text `_predict` status.

```
$ TC down
 Network nevis-test_llm  Removed
 Network nevis-test_search  Removed
(exit 0)
$ TC up -d --wait opensearch
 Container nevis-test-opensearch-1  Healthy
(exit 0)
21:45:05 profile={} stored={"model_state":"DEPLOYED","current_worker_node_count":1} predict=400
21:45:08 profile={} stored={"model_state":"DEPLOYED","current_worker_node_count":1} predict=400
21:45:10 profile={} stored={"model_state":"DEPLOYED","current_worker_node_count":1} predict=400
21:45:13 profile={"nodes":{"oqA7eJoYTG-J1jREyj-OeA":{"models":{"vgucV6IBFP1cF6jZrJSv":{"model_state":"DEPLOYING"}}}}} stored={"model_state":"DEPLOYING","current_worker_node_count":1} predict=400
21:45:15 profile={"nodes":{"oqA7eJoYTG-J1jREyj-OeA":{"models":{"vgucV6IBFP1cF6jZrJSv":{"model_state":"DEPLOYING"}}}}} stored={"model_state":"DEPLOYING","current_worker_node_count":1} predict=400
21:45:18 profile={"nodes":{"oqA7eJoYTG-J1jREyj-OeA":{"models":{"vgucV6IBFP1cF6jZrJSv":{"model_state":"DEPLOYING"}}}}} stored={"model_state":"DEPLOYING","current_worker_node_count":1} predict=200
21:45:21 profile={"nodes":{"oqA7eJoYTG-J1jREyj-OeA":{"models":{"vgucV6IBFP1cF6jZrJSv":{"model_state":"DEPLOYED","worker_nodes":["oqA7eJoYTG-J1jREyj-OeA"]}}}}} stored={"model_state":"DEPLOYED","current_worker_node_count":1} predict=200
21:45:23 profile={"nodes":{"oqA7eJoYTG-J1jREyj-OeA":{"models":{"vgucV6IBFP1cF6jZrJSv":{"model_state":"DEPLOYED","worker_nodes":["oqA7eJoYTG-J1jREyj-OeA"]}}}}} stored={"model_state":"DEPLOYED","current_worker_node_count":1} predict=200
21:45:26 profile={"nodes":{"oqA7eJoYTG-J1jREyj-OeA":{"models":{"vgucV6IBFP1cF6jZrJSv":{"model_state":"DEPLOYED","worker_nodes":["oqA7eJoYTG-J1jREyj-OeA"]}}}}} stored={"model_state":"DEPLOYED","current_worker_node_count":1} predict=200
```

The final `?pretty` profile matched 1.2, plus `model_inference_stats` and
`predict_request_stats` (exit 0).

### 1.4 Unknown model ID

```
$ OS -w \nHTTP %{http_code}\n localhost:9200/_plugins/_ml/profile/models/no-such-model
{}
HTTP 200
(exit 0)
```

### 1.5 opensearch-py

`AsyncOpenSearch.plugins.ml.get_profile_models(model_id=...)` exists in
the pinned client (`_async/plugins/ml.py:1204`, `GET
/_plugins/_ml/profile/models/<id>`).

**Findings.** The stored record reads `DEPLOYED` for about 8 s after
OpenSearch is healthy while the profile is `{}` and `_predict` fails; the
profile then reads `DEPLOYING`, then `DEPLOYED`. It never read `DEPLOYED`
before `_predict` worked (in one tick `_predict` worked while the profile
still read `DEPLOYING`: the profile is the conservative one). An unknown ID
gives `200 {}`. Section 4.2 found one more shape: while OpenSearch
recovers, the profile can list the model on a node without a
`model_state`. The profile API is reliable enough; no `_predict` fallback.

## 2. Tests first (red)

The new integration test (`test_the_live_state_reads_the_nodes`) imports
`live_model_state`, which didn't exist, so its collection error stopped
every `make test-*` run (first run below). It was set aside for the red run
and restored after it.

```
$ make test-unit
collected 1354 items / 1 error / 242 deselected / 1112 selected
ERROR tests/integration/test_embedding_model.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================= 242 deselected, 1 error in 7.73s =======================
(exit 2)
```

Without the integration test:

```
$ make test-unit        (traceback lines trimmed)
FAILED tests/unit/steps/test_embedding_model.py::test_a_model_stored_as_deployed_is_waited_for_until_a_node_has_it_loaded
FAILED tests/unit/steps/test_embedding_model.py::test_a_model_stored_as_deployed_that_never_loads_stops_startup
FAILED tests/unit/steps/test_embedding_model.py::test_a_model_deployed_by_the_step_is_also_checked_on_the_nodes
FAILED tests/unit/test_health.py::test_opensearch_is_down_when[not-loaded] - ...
FAILED tests/unit/test_health.py::test_opensearch_is_down_when[deploying] - A...
FAILED tests/unit/test_health.py::test_opensearch_is_down_when[deploy-failed]
FAILED tests/unit/test_health.py::test_opensearch_is_down_when[another-model]
FAILED tests/unit/test_health.py::test_opensearch_is_down_when[profile-error]
FAILED tests/unit/test_health.py::test_a_model_on_no_node_is_logged_as_not_loaded
FAILED tests/unit/test_health.py::test_a_hung_dependency_is_down_within_the_timeout[profile]
=============== 10 failed, 1102 passed, 244 deselected in 22.91s ===============
(exit 2)
$ make test-component
FAILED tests/component/test_health.py::test_health_is_down_while_no_node_has_the_model_loaded
=============== 1 failed, 162 passed, 1193 deselected in 11.25s ================
(exit 2)
```

`test_one_node_with_the_model_deployed_is_up` passed before the change too:
the old check read the stored record, which the fake has as `DEPLOYED`.

## 3. Green

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
135 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 130 source files
docker compose run --rm tools pytest -m "unit or component" --cov
collected 1357 items / 82 deselected / 1275 selected
TOTAL    1570      0    276      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1275 passed, 82 deselected in 49.04s =====================
(exit 0)
$ make test-integration        (test-progress and teardown lines trimmed)
 Container nevis-test-opensearch-1  Running
 Container nevis-test-ollama-1  Healthy
collected 1357 items / 1275 deselected / 82 selected
=============== 82 passed, 1275 deselected in 120.38s (0:02:00) ================
 Volume nevis-test_opensearch-data  Removed
(exit 0)
```

(The hand check's OpenSearch container was still running; `make
test-integration` reused it and removed it with its volume at the end.)

## 4. Restart check

### 4.1 Stop and start the whole project on existing data

Fresh `nevis-test` with the new code, one client and one document added,
then `TC down`, `TC up -d api`, and from inside the api container each
second: `/health`, `GET /search?q=electricity bill`, and the profile.
`ERR` is a refused connection (the api isn't listening yet).

```
$ TC up -d --build --wait api
 Container nevis-test-api-1  Healthy
(exit 0)
model id: WiSlV6IBfUfaX3kh-Ffk
$ TC exec -T api python - < add.py
201 /clients {"id": "4bd3e94b-4512-45b0-9408-48fe8187a030", "first_name": "Anika", "last_name": "Patel", "email": "anika.patel@example.com", "description": null, "social_lin
201 /clients/4bd3e94b-4512-45b0-9408-48fe8187a030/documents {"id": "97386c7d-76e8-4618-8b6f-74292af4e15c", "client_id": "4bd3e94b-4512-45b0-9408-48fe8187a030", "title": "Electricity bill, March 2026", "content": "Northgr
(exit 0)
```

Final run, after the fix in 4.2 (image rebuilt):

```
$ TC up -d --build --wait api
 Container nevis-test-api-1  Healthy
(exit 0)
$ API /search?q=electricity%20bill
200 [{"type":"document","document":{"id":"97386c7d-76e8-4618-8b6f-74292af4e15c","client_id":"4bd3e94b-4512-45b0-9408-48fe8187a030","title":"Electricity bill, March 2026","created_at":"2026-12-08T21:54:39.
(exit 0)
$ TC down
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
(exit 0)
21:59:11 up -d starts
$ TC up -d api
 Container nevis-test-api-1  Starting
 Container nevis-test-api-1  Started
(exit 0)
21:59:38 up -d returned
$ TC exec -T api python - $ID < poll.py
21:59:39 health=ERR search=ERR live={}
21:59:40 health=ERR search=ERR live={}
21:59:41 health=ERR search=ERR live={}
21:59:42 health=ERR search=ERR live={}
21:59:43 health=ERR search=ERR live={}
21:59:44 health=ERR search=ERR live={}
21:59:45 health=ERR search=ERR live=DEPLOYING
21:59:46 health=ERR search=ERR live=DEPLOYING
21:59:47 health=ERR search=ERR live=DEPLOYING
21:59:48 health=ERR search=ERR live=DEPLOYING
21:59:49 health=ERR search=ERR live=DEPLOYING
21:59:50 health=ERR search=ERR live=DEPLOYING
21:59:51 health=ERR search=ERR live=DEPLOYED
21:59:52 health=ERR search=ERR live=DEPLOYED
21:59:53 health=200 search=200 results=1 live=DEPLOYED
21:59:55 health=200 search=200 results=1 live=DEPLOYED
21:59:56 health=200 search=200 results=1 live=DEPLOYED
ticks with /health 200 while search failed: 0
(exit 0)
$ TC logs --no-log-prefix api        (bootstrap lines)
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model WiSlV6IBfUfaX3kh-Ffk not ready (attempt 1, model not loaded on any node); retrying in 0.5 s", "timestamp": "2026-12-08T21:59:40.315840+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model WiSlV6IBfUfaX3kh-Ffk not ready (attempt 2, model not loaded on any node); retrying in 1.0 s", "timestamp": "2026-12-08T21:59:40.825448+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model WiSlV6IBfUfaX3kh-Ffk not ready (attempt 3, model not loaded on any node); retrying in 2.0 s", "timestamp": "2026-12-08T21:59:41.834942+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model WiSlV6IBfUfaX3kh-Ffk not ready (attempt 4, model not loaded on any node); retrying in 4.0 s", "timestamp": "2026-12-08T21:59:43.844405+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Embedding model WiSlV6IBfUfaX3kh-Ffk not ready (attempt 5, model DEPLOYING); retrying in 5.0 s", "timestamp": "2026-12-08T21:59:47.857845+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Embedding model WiSlV6IBfUfaX3kh-Ffk is deployed", "timestamp": "2026-12-08T21:59:52.871452+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Startup check passed", "timestamp": "2026-12-08T21:59:52.926436+00:00"}
$ TC ps api
nevis-test-api-1 Up 18 seconds (healthy)
```

The startup step now waits (21:59:40–21:59:52) until a node has the model,
so the api serves nothing until searches work, and the first `/health`
answer is `200` with a working search. Before the change the api logged
"is deployed" about 0.1 s after OpenSearch was green (0057 validation,
21:26:14) and searches failed for about 30 s after.

Two earlier runs of 4.1 gave the same shape: 21:55:12–21:55:25 (the poll
script then crashed on the list-shaped search body; fixed) and
21:56:08–21:56:25 (`health=ERR` until 21:56:22, then `200`/`200`, 0
violations).

### 4.2 Restart OpenSearch alone, the api running

This checks `/health` itself: the api keeps serving while OpenSearch
restarts and ML Commons redeploys.

The first run (old `live_model_state`) found a profile shape the hand
check hadn't: after OpenSearch came back, it listed the model on the node
with no `model_state`; the api read that as down but logged the reason
`embedding model None`. A unit test for that shape went red, then the code
skips entries without a state:

```
$ make test-unit
E       AssertionError: assert 'NotReady: em...ng model None' == 'NotReady: em...d on any node'
FAILED tests/unit/test_health.py::test_a_model_on_no_node_is_logged_as_not_loaded[no-state]
=============== 1 failed, 1112 passed, 245 deselected in 24.32s ================
(exit 2)
$ make check
All checks passed!
135 files already formatted
Success: no issues found in 130 source files
TOTAL    1570      0    276      0   100%
===================== 1276 passed, 82 deselected in 47.51s =====================
(exit 0)
```

Run with the fixed image (`entry-without-state` is the poll script's label
for that shape):

```
$ (sleep 3; TC restart opensearch) & TC exec -T api python - $ID wait-for-down < poll.py
21:59:59 health=200 search=200 results=1 live=DEPLOYED
22:00:00 health=200 search=200 results=1 live=DEPLOYED
22:00:01 health=200 search=200 results=1 live=DEPLOYED
22:00:01 restart opensearch starts
22:00:02 health=503 search=503 live=URLError
 Container nevis-test-opensearch-1  Started
22:00:02 restart returned
22:00:03 health=503 search=503 live=URLError
  ... (one line a second, all health=503 search=503 live=URLError)
22:00:24 health=503 search=503 live=URLError
22:00:25 health=503 search=503 live={}
22:00:26 health=503 search=503 live=entry-without-state
  ... (one line a second, all health=503 search=503 live=entry-without-state)
22:00:35 health=503 search=503 live=entry-without-state
22:00:36 health=503 search=503 live=DEPLOYING
22:00:37 health=503 search=503 live=DEPLOYING
22:00:38 health=503 search=503 live=DEPLOYING
22:00:39 health=503 search=503 live=DEPLOYING
22:00:40 health=503 search=503 live=DEPLOYING
22:00:41 health=503 search=503 live=DEPLOYING
22:00:42 health=200 search=200 results=1 live=DEPLOYED
22:00:43 health=200 search=200 results=1 live=DEPLOYED
22:00:44 health=200 search=200 results=1 live=DEPLOYED
ticks with /health 200 while search failed: 0
(exit 0)
$ TC logs --since 4m api | health reasons, counted
     27 "reason": "ConnectionError: ConnectionError(...)
      2 "reason": "NotReady: cluster status red
      7 "reason": "NotReady: embedding model DEPLOYING
     10 "reason": "NotReady: embedding model not loaded on any node
```

`/health` stayed `503` through the whole redeploy and turned `200` in the
same second as the first working search. The searches in between failed
with `ConnectionError`, `search_phase_execution_exception` and then
OpenSearch `400 illegal_argument_exception` (model not ready), all `503`
to the caller.

## 5. Teardown, integration after the fix, README length

```
$ TC down -v
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_llm  Removed
 Network nevis-test_search  Removed
(exit 0)
$ docker image rm nevis-search-api:lane-a
(exit 0)
$ make test-integration        (only the summary kept)
=============== 82 passed, 1276 deselected in 155.23s (0:02:35) ================
(exit 0)
$ docker ps -a --filter name=nevis-test; docker volume ls | grep nevis-test
nevis-test-ollama-models
$ wc -l README.md
250 README.md
```

No `nevis-test` container is left; `nevis-test-ollama-models` is the
external model cache `make test-integration` keeps on purpose.

## 6. Design doc edit (after master with 0058 was merged in)

The edit touches 1.2 table row 3, 5.1 `/health`, 8.3 (`start_period` 45
minutes, four waits, 37 minutes; the deployment HTTPS clause marked
planned, not built) and 8.7 (the restart window). 1.1, 1.2 around line 246
and 6.6 were read and are still correct.

Before:

```
$ grep -n -E 'reads .DEPLOYED|model .DEPLOYED|start_period. *$|^    4[05] minutes|over HTTPS with credentials|profile API|three 300 s|32 minutes|37 minutes|four 300 s|redeploys it' meta/research/2026-12-01-search-api-architecture.md
177:| 3 | Embedding model, ... | register (name, version, `TORCH_SCRIPT`), confirm the hash, deploy, polling each task, then wait until the model reads `DEPLOYED` (changed in 0019: the deploy task can read `COMPLETED` while the model still reads `DEPLOYING`) | `DEPLOYED` → use it; `REGISTERED` or `UNDEPLOYED` → deploy; `REGISTERING` or `DEPLOYING` (ML Commons redeploys by itself after a restart) → wait until it settles | register/deploy task `FAILED`, or a timeout; another hash or format; ... |
1034:  embedding model `DEPLOYED`) and that Ollama is reachable with the summary
1860:  - `opensearch`: `_cluster/health` (in deployment: over HTTPS with credentials and our CA)
1867:    the api reads unhealthy after about 15 s of failures; `start_period`
1868:    40 minutes, so failures don't count while a first start registers the
1871:    (`OPENSEARCH_STARTUP_TIMEOUT_SECONDS`), up to three 300 s waits for the
1874:    (`SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`), 32 minutes in all, plus margin
2121:  `DEPLOYED` before it redeploys it; the startup check accepts it,
(exit 0)
```

(Line 177 is shortened here, with `...` marking the unchanged parts.)

After:

```
$ grep -n -E '<same pattern>' meta/research/2026-12-01-search-api-architecture.md
177:| 3 | Embedding model, ... | register (name, version, `TORCH_SCRIPT`), confirm the hash, deploy, polling each task, then wait until the model reads `DEPLOYED` (changed in 0019: the deploy task can read `COMPLETED` while the model still reads `DEPLOYING`); on every path, last, wait until a node reports the model `DEPLOYED` in the ML Commons profile API (`GET /_plugins/_ml/profile/models/<id>`, 0059), since after a restart the stored state reads `DEPLOYED` before the model is loaded | `DEPLOYED` → use it once a node has it loaded (ML Commons redeploys by itself after a restart; the step waits for that and doesn't deploy); `REGISTERED` or `UNDEPLOYED` → deploy; `REGISTERING` or `DEPLOYING` → wait until it settles | register/deploy task `FAILED`, or a timeout (including no node loading the model in time, with the redeploy steps in the error); another hash or format; ... |
1034:  node reporting the embedding model `DEPLOYED` in the ML Commons profile
1862:  - `opensearch`: `_cluster/health` (in deployment, planned, not built: over HTTPS with credentials and our CA, 8.5)
1869:    the api reads unhealthy after about 15 s of failures; `start_period`
1870:    45 minutes, so failures don't count while a first start registers the
1873:    (`OPENSEARCH_STARTUP_TIMEOUT_SECONDS`), up to four 300 s waits for the
1876:    (`SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`), 37 minutes in all, plus margin
2125:  model's stored state reads `DEPLOYED` for the first seconds of that
2127:  from the profile API instead, so after `make down` and `make up` the api
(exit 0)
$ make check        (summary lines)
All checks passed!
135 files already formatted
Success: no issues found in 130 source files
TOTAL    1570      0    276      0   100%
===================== 1276 passed, 82 deselected in 48.21s =====================
(exit 0)
```
