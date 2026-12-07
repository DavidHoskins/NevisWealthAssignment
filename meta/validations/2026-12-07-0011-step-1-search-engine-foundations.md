---
date: "2026-12-07"
type: validation
ticket: "0011"
---

# 0011: Step 1 Search Engine Foundations — Validation

Checks the epic's acceptance criterion: "After `make clean` and `make up`,
the api creates every resource in 1.2 and keeps running. A second `make up`
creates and republishes nothing, and the logs show each resource as found."

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call. Long outputs
were saved to a scratch file (`$S`, the session scratchpad's `s21/e11`
folder) and filtered with `grep`, shown in the command. Helpers:

- `$P`: `docker compose -p nevis-epic0011`.
- `wait_api`: waits until the api log shows `Startup check passed` or
  `Application startup failed`, and prints the line.
- `devvols`: each `nevis_*` volume with its `CreatedAt`.

## Why a throwaway project and not `make clean`

`make clean` runs `docker compose down -v`, which would delete the dev
stack's OpenSearch data and Ollama models. To keep them, the same sequence
ran on a separate Compose project, `nevis-epic0011`, with its own fresh
volumes. It uses the same `docker-compose.yml` and the same `.env` (Compose
reads both from the project directory whatever `-p` says), and builds the
same image, `nevis-search-api:runtime`, from the same build target. Each
start repeats the `up` recipe's three commands with `-p nevis-epic0011`:

```
docker compose build api
docker compose up -d --wait --force-recreate api
docker compose up -d --wait
```

The two stacks publish the same host ports, and running both trips
OpenSearch's memory circuit breaker (seen in 0020), so the dev stack was
stopped with `make down` (which keeps its data) first and brought back with
`make up` at the end.

## 1. Dev stack before

```
$ docker compose ps --format '{{.Service}} {{.Status}}'
(exit 0)

$ docker volume ls --format '{{.Name}}'
4d032ae9f26e9e3a5786450f0728d948900891f08ac6e5fd307f8d373e3bda5e
9fa29cb2bf05b04bc106362ff626664a96125e2f732e37b010c97b01c264b476
bfb55ae53a01f797554d401bc7547cb3f6dce3cb3b9cec77a0500015f128265e
c04a5f07ce0c587e4b79ce1cabb15deba7b422c253ca3e7578d85785c4d5c232
dfda0ac0a826eec4c959316b14efcbaaa8bffefe72947616fbcb236c05694a3d
nevis-test-ollama-models
nevis_ollama-models
nevis_opensearch-data
(exit 0)

$ devvols
nevis_ollama-models 2026-12-06T15:07:18Z
nevis_opensearch-data 2026-12-06T15:07:18Z
(exit 0)

$ make down 2>&1 | tail -5
 Container nevis-opensearch-1  Removed
 Network nevis_llm  Removing
 Network nevis_search  Removing
 Network nevis_llm  Removed
 Network nevis_search  Removed
(exit 0)

$ docker compose ps -a --format '{{.Service}} {{.Status}}'; echo '(ps end)'
(ps end)
(exit 0)

$ $P ps -a --format '{{.Service}} {{.Status}}'; echo '(ps end)'
(ps end)
(exit 0)

$ docker volume ls -q --filter name=nevis-epic0011; echo '(volumes end)'
(volumes end)
(exit 0)
```

Result: the dev stack's containers were stopped (not running) and removed;
its two volumes stay, created `2026-12-06T15:07:18Z`. No `nevis-epic0011`
container or volume existed. The five unnamed volumes are anonymous
volumes, not the stack's.

## 2. Cold start (the `make clean` + `make up` equivalent)

```
$ docker volume ls -q --filter name=nevis-epic0011; echo '(volumes end)'
(volumes end)
(exit 0)

$ $P build api > $S/build2.log 2>&1; tail -3 $S/build2.log
#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
(exit 0)

$ $P up -d --wait --force-recreate api 2>&1 | tail -6
 Container nevis-epic0011-api-1  Waiting
 Container nevis-epic0011-opensearch-1  Waiting
 Container nevis-epic0011-ollama-1  Waiting
 Container nevis-epic0011-ollama-1  Healthy
 Container nevis-epic0011-api-1  Healthy
 Container nevis-epic0011-opensearch-1  Healthy
(exit 0)

$ $P up -d --wait 2>&1 | tail -4
 Container nevis-epic0011-ollama-1  Waiting
 Container nevis-epic0011-api-1  Healthy
 Container nevis-epic0011-ollama-1  Healthy
 Container nevis-epic0011-opensearch-1  Healthy
(exit 0)

$ wait_api
INFO:     app.bootstrap.checks: Startup check passed
(exit 0)

$ $P logs api --no-log-prefix > $S/api2.log 2>&1
$ grep -E 'checks:|Application startup|ERROR|Traceback' $S/api2.log | grep -v 'Pulling qwen2.5:1.5b: pulling [0-9a-f]* ([0-9.]* [MG]B/'
INFO:     app.bootstrap.checks: Waiting up to 120.0 s for OpenSearch to report yellow or green
INFO:     app.bootstrap.checks: OpenSearch cluster is green
INFO:     app.bootstrap.checks: Set cluster setting plugins.ml_commons.only_run_on_ml_node to false
INFO:     app.bootstrap.checks: Set cluster setting action.auto_create_index to -client-emails*,-clients*,-documents*,+*
INFO:     app.bootstrap.checks: Registering embedding model huggingface/sentence-transformers/all-MiniLM-L6-v2 version 1.0.2
INFO:     app.bootstrap.checks: ML Commons task 5RObUaIBPgNCbS3mjp_g not ready (attempt 1, task CREATED); retrying in 0.5 s
[... attempts 2 to 6 ...]
INFO:     app.bootstrap.checks: ML Commons task 5RObUaIBPgNCbS3mjp_g not ready (attempt 7, task CREATED); retrying in 5.0 s
INFO:     app.bootstrap.checks: Deploying embedding model 5xObUaIBPgNCbS3mlJ-K
INFO:     app.bootstrap.checks: ML Commons task 6RObUaIBPgNCbS3m5598 not ready (attempt 1, task CREATED); retrying in 0.5 s
[... attempts 2 to 5 ...]
INFO:     app.bootstrap.checks: ML Commons task 6RObUaIBPgNCbS3m5598 not ready (attempt 6, task RUNNING); retrying in 5.0 s
INFO:     app.bootstrap.checks: Embedding model 5xObUaIBPgNCbS3mlJ-K is deployed
INFO:     app.bootstrap.checks: Created ingest pipeline documents-ingest version 1 with model 5xObUaIBPgNCbS3mlJ-K
INFO:     app.bootstrap.checks: Created search pipeline documents-hybrid version 1 with model 5xObUaIBPgNCbS3mlJ-K
INFO:     app.bootstrap.checks: Created index client-emails-v1 with alias client-emails at schema version 1
INFO:     app.bootstrap.checks: Created index clients-v1 with alias clients at schema version 1
INFO:     app.bootstrap.checks: Created index documents-v1 with alias documents at schema version 1
INFO:     app.bootstrap.checks: Pulling summary model qwen2.5:1.5b into Ollama (up to 900.0 s)
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: pulling manifest
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: pulling 183715c43589
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: pulling 183715c43589: 115 of 986 MB (12%)
[... 232 to 819 MB ...]
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: pulling 183715c43589: 936 of 986 MB (95%)
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: pulling 66b9ea09bd5b
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: pulling eb4402837c78
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: pulling 832dd9e00a68
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: pulling 377ac4d7aeef: 0 of 0 MB (100%)
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: verifying sha256 digest
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: writing manifest
INFO:     app.bootstrap.checks: Pulling qwen2.5:1.5b: success
INFO:     app.bootstrap.checks: Pulled summary model qwen2.5:1.5b
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

$ $P ps -a --format '{{.Service}} {{.Status}}'
api Up 2 minutes
ollama Up 3 minutes (healthy)
opensearch Up 3 minutes (healthy)
(exit 0)

$ docker inspect nevis-epic0011-api-1 --format '{{.State.Status}} restarts={{.RestartCount}} started={{.State.StartedAt}}'
running restarts=0 started=2026-12-07T17:44:34.765397895Z
(exit 0)
```

The resources after the cold start:

```
$ curl -s 'http://127.0.0.1:9200/_plugins/_ml/models/_search?filter_path=hits.hits._id,hits.hits._source' -H 'Content-Type: application/json' -d '{"query":{"bool":{"must_not":[{"exists":{"field":"chunk_number"}}]}},"_source":["name","model_version","model_state","model_content_hash_value"]}'; echo
{"hits":{"hits":[{"_id":"5xObUaIBPgNCbS3mlJ-K","_source":{"model_version":"1","name":"huggingface/sentence-transformers/all-MiniLM-L6-v2","model_state":"DEPLOYED","model_content_hash_value":"25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"}}]}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_ingest/pipeline/documents-ingest?filter_path=*.version,**.model_id'; echo
{"documents-ingest":{"version":1,"processors":[{"text_embedding":{"model_id":"5xObUaIBPgNCbS3mlJ-K"}}]}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_search/pipeline/documents-hybrid?filter_path=*.version,**.default_model_id'; echo
{"documents-hybrid":{"version":1,"request_processors":[{"neural_query_enricher":{"default_model_id":"5xObUaIBPgNCbS3mlJ-K"}}]}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cat/indices?h=index,uuid,health,creation.date.string&s=index' | grep -v '^\.'
client-emails-v1             67m_fIKcTK6XxsCdqmeNiQ green 2026-12-07T17:45:19.722Z
clients-v1                   Z1dzhEsKTzuLfoHfwktWhg green 2026-12-07T17:45:19.903Z
documents-v1                 UvyY8MSrTqaTl1PBuq2ySQ green 2026-12-07T17:45:20.247Z
top_queries-2026.12.07-19048 JuU0kjFZSF678TZtxuSuVQ green 2026-12-07T17:45:02.704Z
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cat/aliases?h=alias,index&s=alias' | grep -v '^\.'
client-emails client-emails-v1
clients       clients-v1
documents     documents-v1
(exit 0)

$ curl -s 'http://127.0.0.1:9200/clients,documents,client-emails/_mapping?filter_path=*.mappings._meta'; echo
{"clients-v1":{"mappings":{"_meta":{"schema_version":1}}},"documents-v1":{"mappings":{"_meta":{"schema_version":1}}},"client-emails-v1":{"mappings":{"_meta":{"schema_version":1}}}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cluster/settings?flat_settings=true'; echo
{"persistent":{"action.auto_create_index":"-client-emails*,-clients*,-documents*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ $P exec -T ollama ollama list
NAME            ID              SIZE      MODIFIED      
qwen2.5:1.5b    65ec06548149    986 MB    5 seconds ago    
(exit 0)

$ curl -s http://127.0.0.1:11434/api/tags | grep -o '"name":"[^"]*","model":"[^"]*","modified_at":"[^"]*"\|"digest":"[^"]*"'
"name":"qwen2.5:1.5b","model":"qwen2.5:1.5b","modified_at":"2026-12-07T17:46:50.277123662Z"
"digest":"65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b"
(exit 0)

$ docker volume ls -q --filter name=nevis-epic0011
nevis-epic0011_ollama-models
nevis-epic0011_opensearch-data
(exit 0)
```

(The search pipeline query first ran with `**.model_id`, which doesn't match
its `default_model_id` field and showed only the version; it was rerun as
above, before the second start.)

Result: pass. On fresh volumes the api ran every step of 1.2 and logged each
resource as created: both cluster settings set, MiniLM registered
(`5xObUaIBPgNCbS3mlJ-K`) and deployed, both pipelines created at version 1
with that model, the three `*-v1` indices created behind their aliases at
schema version 1, and `qwen2.5:1.5b` pulled. The startup check passed and
the api kept running (no restarts). The `top_queries-*` index is OpenSearch's
own query insights index, not the api's.

## 3. Second start (the second `make up`)

```
$ docker inspect nevis-epic0011-api-1 --format '{{.State.Status}} restarts={{.RestartCount}} started={{.State.StartedAt}}'
running restarts=0 started=2026-12-07T17:44:34.765397895Z
(exit 0)

$ $P build api > $S/build3.log 2>&1; tail -3 $S/build3.log
#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
(exit 0)

$ $P up -d --wait --force-recreate api 2>&1 | tail -6
 Container nevis-epic0011-ollama-1  Waiting
 Container nevis-epic0011-api-1  Waiting
 Container nevis-epic0011-opensearch-1  Waiting
 Container nevis-epic0011-ollama-1  Healthy
 Container nevis-epic0011-api-1  Healthy
 Container nevis-epic0011-opensearch-1  Healthy
(exit 0)

$ $P up -d --wait 2>&1 | tail -4
 Container nevis-epic0011-api-1  Waiting
 Container nevis-epic0011-opensearch-1  Healthy
 Container nevis-epic0011-ollama-1  Healthy
 Container nevis-epic0011-api-1  Healthy
(exit 0)

$ wait_api
INFO:     app.bootstrap.checks: Startup check passed
(exit 0)

$ $P logs api --no-log-prefix > $S/api3.log 2>&1
$ grep -E 'checks:|Application startup|ERROR|Traceback' $S/api3.log
INFO:     app.bootstrap.checks: Waiting up to 120.0 s for OpenSearch to report yellow or green
INFO:     app.bootstrap.checks: OpenSearch cluster is green
INFO:     app.bootstrap.checks: Cluster setting plugins.ml_commons.only_run_on_ml_node is already false
INFO:     app.bootstrap.checks: Cluster setting action.auto_create_index is already -client-emails*,-clients*,-documents*,+*
INFO:     app.bootstrap.checks: Embedding model 5xObUaIBPgNCbS3mlJ-K is deployed
INFO:     app.bootstrap.checks: Found ingest pipeline documents-ingest at version 1 with model 5xObUaIBPgNCbS3mlJ-K
INFO:     app.bootstrap.checks: Found search pipeline documents-hybrid at version 1 with model 5xObUaIBPgNCbS3mlJ-K
INFO:     app.bootstrap.checks: Found index client-emails-v1 behind alias client-emails at schema version 1
INFO:     app.bootstrap.checks: Found index clients-v1 behind alias clients at schema version 1
INFO:     app.bootstrap.checks: Found index documents-v1 behind alias documents at schema version 1
INFO:     app.bootstrap.checks: Found summary model qwen2.5:1.5b in Ollama
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

$ grep -cE 'Created|Registering|Deploying|Set cluster|Rewrote|Pulling|Pulled|Updated|Republish' $S/api3.log
0
(exit 1)

$ $P ps -a --format '{{.Service}} {{.Status}}'
api Up 5 seconds
ollama Up 3 minutes (healthy)
opensearch Up 3 minutes (healthy)
(exit 0)

$ docker inspect nevis-epic0011-api-1 --format '{{.State.Status}} restarts={{.RestartCount}} started={{.State.StartedAt}}'
running restarts=0 started=2026-12-07T17:47:17.481644503Z
(exit 0)
```

`grep -c` exits 1 because it counted no matching line. The resources after
the second start (same commands as in step 2):

```
$ curl -s 'http://127.0.0.1:9200/_plugins/_ml/models/_search?...'   (as above)
{"hits":{"hits":[{"_id":"5xObUaIBPgNCbS3mlJ-K","_source":{"model_version":"1","name":"huggingface/sentence-transformers/all-MiniLM-L6-v2","model_state":"DEPLOYED","model_content_hash_value":"25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"}}]}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_ingest/pipeline/documents-ingest?filter_path=*.version,**.model_id'; echo
{"documents-ingest":{"version":1,"processors":[{"text_embedding":{"model_id":"5xObUaIBPgNCbS3mlJ-K"}}]}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_search/pipeline/documents-hybrid?filter_path=*.version,**.default_model_id'; echo
{"documents-hybrid":{"version":1,"request_processors":[{"neural_query_enricher":{"default_model_id":"5xObUaIBPgNCbS3mlJ-K"}}]}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cat/indices?h=index,uuid,health,creation.date.string&s=index' | grep -v '^\.'
client-emails-v1             67m_fIKcTK6XxsCdqmeNiQ green 2026-12-07T17:45:19.722Z
clients-v1                   Z1dzhEsKTzuLfoHfwktWhg green 2026-12-07T17:45:19.903Z
documents-v1                 UvyY8MSrTqaTl1PBuq2ySQ green 2026-12-07T17:45:20.247Z
top_queries-2026.12.07-19048 JuU0kjFZSF678TZtxuSuVQ green 2026-12-07T17:45:02.704Z
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cat/aliases?h=alias,index&s=alias' | grep -v '^\.'
client-emails client-emails-v1
clients       clients-v1
documents     documents-v1
(exit 0)

$ curl -s 'http://127.0.0.1:9200/clients,documents,client-emails/_mapping?filter_path=*.mappings._meta'; echo
{"clients-v1":{"mappings":{"_meta":{"schema_version":1}}},"documents-v1":{"mappings":{"_meta":{"schema_version":1}}},"client-emails-v1":{"mappings":{"_meta":{"schema_version":1}}}}
(exit 0)

$ curl -s 'http://127.0.0.1:9200/_cluster/settings?flat_settings=true'; echo
{"persistent":{"action.auto_create_index":"-client-emails*,-clients*,-documents*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ $P exec -T ollama ollama list
NAME            ID              SIZE      MODIFIED       
qwen2.5:1.5b    65ec06548149    986 MB    33 seconds ago    
(exit 0)

$ curl -s http://127.0.0.1:11434/api/tags | grep -o '"name":"[^"]*","model":"[^"]*","modified_at":"[^"]*"\|"digest":"[^"]*"'
"name":"qwen2.5:1.5b","model":"qwen2.5:1.5b","modified_at":"2026-12-07T17:46:50.277123662Z"
"digest":"65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b"
(exit 0)
```

Comparison with step 2:

| Resource | After cold start | After second start |
|---|---|---|
| MiniLM model | `5xObUaIBPgNCbS3mlJ-K`, `DEPLOYED`, one model | same |
| `documents-ingest` | version 1, model `5xObUaIBPgNCbS3mlJ-K` | same |
| `documents-hybrid` | version 1, model `5xObUaIBPgNCbS3mlJ-K` | same |
| `client-emails-v1` | UUID `67m_fIKcTK6XxsCdqmeNiQ`, created `17:45:19.722Z`, schema 1 | same |
| `clients-v1` | UUID `Z1dzhEsKTzuLfoHfwktWhg`, created `17:45:19.903Z`, schema 1 | same |
| `documents-v1` | UUID `UvyY8MSrTqaTl1PBuq2ySQ`, created `17:45:20.247Z`, schema 1 | same |
| Aliases | each on its `*-v1` index | same |
| Cluster settings | both persistent, no transient | same |
| `qwen2.5:1.5b` | digest `65ec0654…c57b`, `modified_at` `17:46:50.277123662Z` | same |

Result: pass. The api container was recreated (started `17:47:17`, against
`17:44:34` before) and ran the whole check again on the same volumes. The
log shows each resource as found (`is already`, `is deployed`, `Found`) and
no line that creates, registers, deploys, sets, rewrites or pulls anything.
Every ID, index UUID, creation date, version and model digest is unchanged.
OpenSearch and Ollama were not recreated, as in `make up`.

## 4. Teardown

```
$ $P down -v 2>&1 | tail -8
 Volume nevis-epic0011_opensearch-data  Removing
 Volume nevis-epic0011_ollama-models  Removing
 Network nevis-epic0011_llm  Removing
 Network nevis-epic0011_search  Removing
 Volume nevis-epic0011_opensearch-data  Removed
 Volume nevis-epic0011_ollama-models  Removed
 Network nevis-epic0011_llm  Removed
 Network nevis-epic0011_search  Removed
(exit 0)

$ docker volume ls -q --filter name=nevis-epic0011; echo '(volumes end)'
(volumes end)
(exit 0)

$ $P ps -a --format '{{.Service}} {{.Status}}'; echo '(ps end)'
(ps end)
(exit 0)
```

Result: the throwaway project and its volumes are gone.

## 5. Dev stack after

```
$ devvols
nevis_ollama-models 2026-12-06T15:07:18Z
nevis_opensearch-data 2026-12-06T15:07:18Z
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api
INFO:     app.bootstrap.checks: Startup check passed
(exit 0)

$ docker compose logs api --no-log-prefix 2>&1 | grep -E 'checks:|Application startup|ERROR|Traceback'
INFO:     app.bootstrap.checks: Waiting up to 120.0 s for OpenSearch to report yellow or green
INFO:     app.bootstrap.checks: OpenSearch cluster is green
INFO:     app.bootstrap.checks: Cluster setting plugins.ml_commons.only_run_on_ml_node is already false
INFO:     app.bootstrap.checks: Cluster setting action.auto_create_index is already -client-emails*,-clients*,-documents*,+*
INFO:     app.bootstrap.checks: Embedding model s1MdTKIBsNrceW0Dntz3 is deployed
INFO:     app.bootstrap.checks: Found ingest pipeline documents-ingest at version 1 with model s1MdTKIBsNrceW0Dntz3
INFO:     app.bootstrap.checks: Found search pipeline documents-hybrid at version 1 with model s1MdTKIBsNrceW0Dntz3
INFO:     app.bootstrap.checks: Found index client-emails-v1 behind alias client-emails at schema version 1
INFO:     app.bootstrap.checks: Found index clients-v1 behind alias clients at schema version 1
INFO:     app.bootstrap.checks: Found index documents-v1 behind alias documents at schema version 1
INFO:     app.bootstrap.checks: Found summary model qwen2.5:1.5b in Ollama
INFO:     app.bootstrap.checks: Startup check passed
INFO:     Application startup complete.
(exit 0)

$ docker compose ps --format '{{.Service}} {{.Status}}'
api Up 5 seconds
ollama Up 32 seconds (healthy)
opensearch Up 32 seconds (healthy)
(exit 0)

$ devvols
nevis_ollama-models 2026-12-06T15:07:18Z
nevis_opensearch-data 2026-12-06T15:07:18Z
(exit 0)
```

Result: the dev volumes keep their `CreatedAt` of `2026-12-06T15:07:18Z`
throughout, so they were never recreated. The dev stack is back up with its
own model (`s1MdTKIBsNrceW0Dntz3`) and data, every resource found.

## Outcome

The criterion holds: from empty volumes the api creates every resource in
1.2 and keeps running, and a second start creates and republishes nothing,
logging each resource as found.
