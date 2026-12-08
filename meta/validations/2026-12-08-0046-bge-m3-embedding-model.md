---
date: "2026-12-08"
type: validation
ticket: "0046"
plan: meta/plans/2026-12-08-0046-bge-m3-embedding-model.md
---

# 0046: bge-m3 Embedding Model through Ollama (validation)

Every block below is an output file, pasted as written by a script
(`run.sh` prints `$ <command>`, the output and `(exit N)`). Each WSL call
was `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`, run from
`/mnt/f/Nevis-lanes/lane-b`. Python helpers `osreq.py`, `p1probe.py` and
`groups.py` ran in WSL against the dev stack's `127.0.0.1` ports, and
print vectors shortened to their length and first three numbers. Scripts
in the session scratchpad
(`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\laneb\`).

## Results

| Check | Result |
|---|---|
| Baseline `make check` (before any change) | 1227 passed, coverage 100%, exit 0 (`out-01`) |
| `opensearch` → `http://ollama:11434/api/version` before the `embed` network | `curl: (6) Could not resolve host: ollama`, exit 6 (`out-03`) |
| The same after it | `{"version":"0.40.19"}`, exit 0 (`out-04`) |
| Trusted endpoint list | Enforced for inline connectors too: with the defaults, registering fails with "Connector URL is not matching the trusted connector endpoint regex" (`out-05`) |
| `private_ip_enabled` | Required: with only the list changed, `_predict` fails with "Remote inference host name has private ip address: ollama" (`out-04`, `out-07`) |
| Standalone connector | `_create` without a credential fails with "Connector credential is null or empty list"; an inline connector in `_register` needs none (`out-04`) |
| Connectors compared | `/api/embed` with a custom Painless post-process; `/api/embed` with `response_filter` `$.embeddings` and `connector.post_process.default.embedding`; `/v1/embeddings` with the built-in OpenAI pre- and post-process. All three: 1024 dimensions, cosine("address proof", bill chunk) **0.3863** (the probe's figure), ingest of the bill gives 1 chunk of 1024 numbers, `neural` search finds it at score 0.69236386 (cosine 0.3847; OpenSearch's chunk keeps the final full stop) (`out-07`). **Kept: `/v1/embeddings` with the built-in functions** (no custom code) |
| bge-m3 tag | `bge-m3:latest 7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab 1157672605` (`out-04`) |
| Cleanup of the dev stack | Scratch models, indices, pipelines and model groups deleted; the two settings reset to their defaults; `ollama rm bge-m3`; tags back to `qwen2.5:1.5b 65ec06548149`; opensearch and ollama stopped as found (`out-05`, `out-08`) |
| New unit tests, red | 4 collection errors (missing modules), exit 2 (`out-11`) |
| `make check` green | 1291 passed, coverage 100%, exit 0 (`out-13`) |
| `make test-integration`, first run | 84 passed (the 3 new bge-m3 tests included), exit 0; bge-m3 pulled into `nevis-test-ollama-models`. In the same run `make check` failed on one lint finding in the new integration test, fixed (`out-14`) |
| Final `make check` and `make test-integration` | `make check`: 1291 passed, coverage 100%, exit 0; `make test-integration`: 84 passed in 180 s, exit 0; `nevis-test` left with no containers; `nevis-test-ollama-models` holds `bge-m3` and `qwen2.5` (`out-15`) |

`make up` on the dev stack wasn't run: that cluster still holds
`documents-v1` and `documents-ingest` version 1 from before 0045, so it
stops at start-up until `make clean` (0045), whatever this ticket does.

## out-01-baseline

`out-01-baseline.txt`:

```
$ git status --short --branch
fatal: not a git repository: /mnt/f/Nevis-lanes/lane-b/F:/Nevis - Backend Home Assignment/.git/worktrees/lane-b

(exit 128)

$ git log --oneline -3
fatal: not a git repository: /mnt/f/Nevis-lanes/lane-b/F:/Nevis - Backend Home Assignment/.git/worktrees/lane-b

(exit 128)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
128 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 128 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1308 items / 81 deselected / 1227 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ...............                        [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_model.py ........................        [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 21%]
tests/unit/steps/test_summary_model.py ................                  [ 22%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 38%]
........................................................................ [ 44%]
...........................................................              [ 49%]
tests/unit/test_context.py ..                                            [ 49%]
tests/unit/test_dependencies.py ............                             [ 50%]
tests/unit/test_document_dependencies.py .                               [ 50%]
tests/unit/test_document_schemas.py ...................................  [ 53%]
tests/unit/test_document_service.py ...................                  [ 54%]
tests/unit/test_documents_repository.py ................                 [ 56%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ....................                           [ 60%]
tests/unit/test_indices.py .........................                     [ 62%]
tests/unit/test_logging.py ...................                           [ 64%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 66%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 67%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 71%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 84%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1552      0    266      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1227 passed, 81 deselected in 43.86s =====================

(exit 0)

```

## out-03-p1a-before

`out-03-p1a-before.txt`:

```
$ docker compose up -d --wait opensearch ollama
 Container nevis-ollama-1  Starting
 Container nevis-opensearch-1  Starting
 Container nevis-opensearch-1  Started
 Container nevis-ollama-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy

(exit 0)

$ docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED        STATUS                    PORTS
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       22 hours ago   Up 27 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   22 hours ago   Up 27 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp

(exit 0)

$ docker inspect nevis-opensearch-1 --format '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}'
nevis_search 

(exit 0)

$ docker inspect nevis-ollama-1 --format '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}'
nevis_llm 

(exit 0)

$ docker exec nevis-opensearch-1 curl -sS -m 5 http://ollama:11434/api/version
curl: (6) Could not resolve host: ollama

(exit 6)

$ cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneb && python3 p1probe.py settings
$ GET _cluster/settings?include_defaults=true&flat_settings=true (the two settings, per scope)
persistent plugins.ml_commons.only_run_on_ml_node = "false"
defaults plugins.ml_commons.trusted_connector_endpoints_regex = ["^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.openai\\.com/.*$", "^https://api\\.cohere\\.ai/.*$", "^https://api\\.deepseek\\.com/.*$", "^https://generativelanguage\\.googleapis\\.com/.*$", "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$", "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$"]
defaults plugins.ml_commons.connector.private_ip_enabled = "false"


(exit 0)

$ curl -s http://localhost:11434/api/tags | python3 -c 'import json,sys; [print(m["name"], m["digest"][:12], m["size"]) for m in json.load(sys.stdin)["models"]]'
qwen2.5:1.5b 65ec06548149 986061892

(exit 0)

```

## out-04-p1b-after

`out-04-p1b-after.txt`:

```
$ docker compose up -d --wait opensearch ollama
 Network nevis_embed  Creating
 Network nevis_embed  Created
 Container nevis-ollama-1  Recreate
 Container nevis-opensearch-1  Recreate
 Container nevis-ollama-1  Recreated
 Container nevis-opensearch-1  Recreated
 Container nevis-ollama-1  Starting
 Container nevis-opensearch-1  Starting
 Container nevis-ollama-1  Started
 Container nevis-opensearch-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy

(exit 0)

$ docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       27 seconds ago   Up 26 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   27 seconds ago   Up 26 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp

(exit 0)

$ docker inspect nevis-opensearch-1 --format '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}'
nevis_embed nevis_search 

(exit 0)

$ docker inspect nevis-ollama-1 --format '{{range $k, $v := .NetworkSettings.Networks}}{{$k}} {{end}}'
nevis_embed nevis_llm 

(exit 0)

$ docker exec nevis-opensearch-1 curl -sS -m 5 http://ollama:11434/api/version
{"version":"0.40.19"}
(exit 0)

$ curl -s http://localhost:11434/api/pull -d '{"model": "bge-m3", "stream": false}'
{"status":"success"}
(exit 0)

$ curl -s http://localhost:11434/api/tags | python3 -c 'import json,sys; [print(m["name"], m["digest"], m["size"]) for m in json.load(sys.stdin)["models"]]'
bge-m3:latest 7907646426070047a77226ac3e684fbbe8410524f7b4a74d02837e43f2146bab 1157672605
qwen2.5:1.5b 65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b 986061892

(exit 0)

$ cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneb && python3 p1probe.py probe
== settings as found
$ GET _cluster/settings?include_defaults=true&flat_settings=true (the two settings, per scope)
persistent plugins.ml_commons.only_run_on_ml_node = "false"
defaults plugins.ml_commons.trusted_connector_endpoints_regex = ["^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.openai\\.com/.*$", "^https://api\\.cohere\\.ai/.*$", "^https://api\\.deepseek\\.com/.*$", "^https://generativelanguage\\.googleapis\\.com/.*$", "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$", "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$"]
defaults plugins.ml_commons.connector.private_ip_enabled = "false"

== a connector before the settings are changed
$ POST http://localhost:9200/_plugins/_ml/connectors/_create
{
 "name": "scratch-0046-b-openai connector",
 "description": "scratch connector for ticket 0046 phase 1",
 "version": 1,
 "protocol": "http",
 "parameters": {
  "model": "bge-m3"
 },
 "client_config": {
  "read_timeout": 60,
  "connection_timeout": 10
 },
 "actions": [
  {
   "action_type": "predict",
   "method": "POST",
   "url": "http://ollama:11434/v1/embeddings",
   "headers": {
    "content-type": "application/json"
   },
   "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }",
   "pre_process_function": "connector.pre_process.openai.embedding",
   "post_process_function": "connector.post_process.openai.embedding"
  }
 ]
}
HTTP 400
{"error": {"root_cause": [{"type": "illegal_argument_exception", "reason": "Connector credential is null or empty list"}], "type": "illegal_argument_exception", "reason": "Connector credential is null or empty list"}, "status": 400}

== settings changed
$ PUT http://localhost:9200/_cluster/settings
{
 "persistent": {
  "plugins.ml_commons.trusted_connector_endpoints_regex": [
   "^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://api\\.openai\\.com/.*$",
   "^https://api\\.cohere\\.ai/.*$",
   "^https://api\\.deepseek\\.com/.*$",
   "^https://generativelanguage\\.googleapis\\.com/.*$",
   "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$",
   "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$",
   "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$",
   "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$",
   "^http://ollama:11434/api/embed$",
   "^http://ollama:11434/v1/embeddings$"
  ]
 }
}
HTTP 200
{"acknowledged": true, "persistent": {"plugins": {"ml_commons": {"trusted_connector_endpoints_regex": ["^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.openai\\.com/.*$", "^https://api\\.cohere\\.ai/.*$", "^https://api\\.deepseek\\.com/.*$", "^https://generativelanguage\\.googleapis\\.com/.*$", "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$", "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^http://ollama:11434/api/embed$", "^http://ollama:11434/v1/embeddings$"]}}}, "transient": {}}

== a connector with only the trusted list changed
$ POST http://localhost:9200/_plugins/_ml/models/_register
{
 "name": "scratch-0046-b-openai",
 "function_name": "remote",
 "description": "scratch model for ticket 0046 phase 1",
 "connector": {
  "name": "scratch-0046-b-openai connector",
  "description": "scratch connector for ticket 0046 phase 1",
  "version": 1,
  "protocol": "http",
  "parameters": {
   "model": "bge-m3"
  },
  "client_config": {
   "read_timeout": 60,
   "connection_timeout": 10
  },
  "actions": [
   {
    "action_type": "predict",
    "method": "POST",
    "url": "http://ollama:11434/v1/embeddings",
    "headers": {
     "content-type": "application/json"
    },
    "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }",
    "pre_process_function": "connector.pre_process.openai.embedding",
    "post_process_function": "connector.post_process.openai.embedding"
   }
  ]
 }
}
HTTP 200
{"task_id": "Im1lVqIB62bUTX2Gup9M", "status": "CREATED", "model_id": "I21lVqIB62bUTX2Gup9_"}

task Im1lVqIB62bUTX2Gup9M -> {"model_id": "I21lVqIB62bUTX2Gup9_", "task_type": "REGISTER_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745837131, "last_update_time": 1796745837221, "is_async": false} after 0.0 s

$ POST http://localhost:9200/_plugins/_ml/models/I21lVqIB62bUTX2Gup9_/_deploy
HTTP 200
{"task_id": "JG1lVqIB62bUTX2Gup_P", "task_type": "DEPLOY_MODEL", "status": "COMPLETED"}

task JG1lVqIB62bUTX2Gup_P -> {"model_id": "I21lVqIB62bUTX2Gup9_", "task_type": "DEPLOY_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745837263, "last_update_time": 1796745837413, "is_async": true} after 0.5 s

$ GET http://localhost:9200/_plugins/_ml/models/I21lVqIB62bUTX2Gup9_
HTTP 200
{"name": "scratch-0046-b-openai", "model_group_id": "IW1lVqIB62bUTX2Gup80", "algorithm": "REMOTE", "model_version": "1", "description": "scratch model for ticket 0046 phase 1", "model_state": "DEPLOYED", "created_time": 1796745837180, "last_updated_time": 1796745837398, "last_deployed_time": 1796745837398, "auto_redeploy_retry_times": 0, "planning_worker_node_count": 1, "current_worker_node_count": 1, "planning_worker_nodes": ["cR47DiLnRu6Yo-9IYlpdIQ"], "deploy_to_all_nodes": true, "is_hidden": false, "connector": {"name": "scratch-0046-b-openai connector", "version": "1", "description": "scratch connector for ticket 0046 phase 1", "protocol": "http", "parameters": {"model": "bge-m3"}, "actions": [{"action_type": "PREDICT", "method": "POST", "url": "http://ollama:11434/v1/embeddings", "headers": {"content-type": "application/json"}, "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }", "pre_process_function": "connector.pre_process.openai.embedding", "post_process_function": "connector.post_process.openai.embedding"}], "client_config": {"max_connection": 30, "connection_timeout": 10, "read_timeout": 60, "retry_backoff_millis": 200, "retry_timeout_seconds": 30, "max_retry_times": 0, "retry_backoff_policy": "constant", "skip_ssl_verification": false, "mutual_tls_enabled": false}}}

$ POST http://localhost:9200/_plugins/_ml/_predict/text_embedding/I21lVqIB62bUTX2Gup9_
{
 "text_docs": [
  "address proof",
  "Electricity bill, March 2026\n\nNorthgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026"
 ],
 "return_number": true,
 "target_response": [
  "sentence_embedding"
 ]
}
HTTP 400
{"error": {"root_cause": [{"type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama"}], "type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama", "caused_by": {"type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama"}}, "status": 400}

$ POST http://localhost:9200/_plugins/_ml/models/I21lVqIB62bUTX2Gup9_/_predict
{
 "parameters": {
  "input": [
   "nevis embedding check"
  ]
 }
}
HTTP 400
{"error": {"root_cause": [{"type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama"}], "type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama", "caused_by": {"type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama"}}, "status": 400}

$ POST http://localhost:9200/_plugins/_ml/models/I21lVqIB62bUTX2Gup9_/_undeploy
HTTP 200
{"cR47DiLnRu6Yo-9IYlpdIQ": {"stats": {"I21lVqIB62bUTX2Gup9_": "undeployed"}}}

$ DELETE http://localhost:9200/_plugins/_ml/models/I21lVqIB62bUTX2Gup9_
HTTP 200
{"_index": ".plugins-ml-model", "_id": "I21lVqIB62bUTX2Gup9_", "_version": 5, "result": "deleted", "forced_refresh": true, "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 514, "_primary_term": 116}

$ PUT http://localhost:9200/_cluster/settings
{
 "persistent": {
  "plugins.ml_commons.connector.private_ip_enabled": true
 }
}
HTTP 200
{"acknowledged": true, "persistent": {"plugins": {"ml_commons": {"connector": {"private_ip_enabled": "true"}}}}, "transient": {}}

$ GET _cluster/settings?include_defaults=true&flat_settings=true (the two settings, per scope)
persistent plugins.ml_commons.trusted_connector_endpoints_regex = ["^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.openai\\.com/.*$", "^https://api\\.cohere\\.ai/.*$", "^https://api\\.deepseek\\.com/.*$", "^https://generativelanguage\\.googleapis\\.com/.*$", "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$", "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^http://ollama:11434/api/embed$", "^http://ollama:11434/v1/embeddings$"]
persistent plugins.ml_commons.connector.private_ip_enabled = "true"
persistent plugins.ml_commons.only_run_on_ml_node = "false"

===== a-custom
$ POST http://localhost:9200/_plugins/_ml/models/_register
{
 "name": "scratch-0046-a-custom",
 "function_name": "remote",
 "description": "scratch model for ticket 0046 phase 1",
 "connector": {
  "name": "scratch-0046-a-custom connector",
  "description": "scratch connector for ticket 0046 phase 1",
  "version": 1,
  "protocol": "http",
  "parameters": {
   "model": "bge-m3"
  },
  "client_config": {
   "read_timeout": 60,
   "connection_timeout": 10
  },
  "actions": [
   {
    "action_type": "predict",
    "method": "POST",
    "url": "http://ollama:11434/api/embed",
    "headers": {
     "content-type": "application/json"
    },
    "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }",
    "pre_process_function": "connector.pre_process.openai.embedding",
    "post_process_function": "\ndef name = \"sentence_embedding\";\ndef embeddings = params.embeddings;\nif (embeddings == null || embeddings.length == 0) { return null; }\nStringBuilder builder = new StringBuilder(\"[\");\nfor (int i = 0; i < embeddings.length; i++) {\n  if (i > 0) { builder.append(\",\"); }\n  builder.append(\"{\\\"name\\\":\\\"\" + name + \"\\\",\\\"data_type\\\":\\\"FLOAT32\\\",\\\"shape\\\":[\" + embeddings[i].length + \"],\\\"data\\\":\" + embeddings[i] + \"}\");\n}\nbuilder.append(\"]\");\nreturn builder.toString();\n"
   }
  ]
 }
}
HTTP 200
{"task_id": "Jm1lVqIB62bUTX2Gxp_g", "status": "CREATED", "model_id": "J21lVqIB62bUTX2Gx58M"}

task Jm1lVqIB62bUTX2Gxp_g -> {"model_id": "J21lVqIB62bUTX2Gx58M", "task_type": "REGISTER_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745840351, "last_update_time": 1796745840422, "is_async": false} after 0.0 s

$ POST http://localhost:9200/_plugins/_ml/models/J21lVqIB62bUTX2Gx58M/_deploy
HTTP 200
{"task_id": "KG1lVqIB62bUTX2Gx583", "task_type": "DEPLOY_MODEL", "status": "COMPLETED"}

task KG1lVqIB62bUTX2Gx583 -> {"model_id": "J21lVqIB62bUTX2Gx58M", "task_type": "DEPLOY_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745840439, "last_update_time": 1796745840559, "is_async": true} after 0.5 s

$ GET http://localhost:9200/_plugins/_ml/models/J21lVqIB62bUTX2Gx58M
HTTP 200
{"name": "scratch-0046-a-custom", "model_group_id": "JW1lVqIB62bUTX2Gxp_L", "algorithm": "REMOTE", "model_version": "1", "description": "scratch model for ticket 0046 phase 1", "model_state": "DEPLOYED", "created_time": 1796745840395, "last_updated_time": 1796745840540, "last_deployed_time": 1796745840540, "auto_redeploy_retry_times": 0, "planning_worker_node_count": 1, "current_worker_node_count": 1, "planning_worker_nodes": ["cR47DiLnRu6Yo-9IYlpdIQ"], "deploy_to_all_nodes": true, "is_hidden": false, "connector": {"name": "scratch-0046-a-custom connector", "version": "1", "description": "scratch connector for ticket 0046 phase 1", "protocol": "http", "parameters": {"model": "bge-m3"}, "actions": [{"action_type": "PREDICT", "method": "POST", "url": "http://ollama:11434/api/embed", "headers": {"content-type": "application/json"}, "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }", "pre_process_function": "connector.pre_process.openai.embedding", "post_process_function": "\ndef name = \"sentence_embedding\";\ndef embeddings = params.embeddings;\nif (embeddings == null || embeddings.length == 0) { return null; }\nStringBuilder builder = new StringBuilder(\"[\");\nfor (int i = 0; i < embeddings.length; i++) {\n  if (i > 0) { builder.append(\",\"); }\n  builder.append(\"{\\\"name\\\":\\\"\" + name + \"\\\",\\\"data_type\\\":\\\"FLOAT32\\\",\\\"shape\\\":[\" + embeddings[i].length + \"],\\\"data\\\":\" + embeddings[i] + \"}\");\n}\nbuilder.append(\"]\");\nreturn builder.toString();\n"}], "client_config": {"max_connection": 30, "connection_timeout": 10, "read_timeout": 60, "retry_backoff_millis": 200, "retry_timeout_seconds": 30, "max_retry_times": 0, "retry_backoff_policy": "constant", "skip_ssl_verification": false, "mutual_tls_enabled": false}}}

$ POST http://localhost:9200/_plugins/_ml/_predict/text_embedding/J21lVqIB62bUTX2Gx58M
{
 "text_docs": [
  "address proof",
  "Electricity bill, March 2026\n\nNorthgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026"
 ],
 "return_number": true,
 "target_response": [
  "sentence_embedding"
 ]
}
HTTP 200
{"inference_results": [{"output": [{"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0047, 0.0267, -0.0074]...>"}, {"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0063, 0.0345, -0.0227]...>"}], "status_code": 200}]}

Traceback (most recent call last):
  File "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneb/p1probe.py", line 227, in <module>
    {"settings": show_settings, "probe": probe, "cleanup": cleanup}[sys.argv[1]]()
  File "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneb/p1probe.py", line 195, in probe
    if predict(model_id, chunk):
       ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneb/p1probe.py", line 118, in predict
    print("dimensions", [len(v) for v in vectors], "cosine(address proof, bill chunk)", round(cosine(*vectors), 4), "probe 0.3863")
                                                                                              ^^^^^^^^^^^^^^^^
TypeError: cosine() missing 1 required positional argument: 'b'

(exit 1)

```

## out-07-p1b2-rerun

`out-07-p1b2-rerun.txt`:

```
$ docker compose up -d --wait opensearch ollama
 Container nevis-opensearch-1  Running
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy

(exit 0)

$ cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneb && python3 p1probe.py cleanup
$ POST http://localhost:9200/_plugins/_ml/models/_search
{
 "size": 50,
 "query": {
  "prefix": {
   "name.keyword": "scratch-0046"
  }
 },
 "_source": [
  "name",
  "model_state"
 ]
}
HTTP 200
{"took": 16, "timed_out": false, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 1, "relation": "eq"}, "max_score": 1.0, "hits": [{"_index": ".plugins-ml-model", "_id": "J21lVqIB62bUTX2Gx58M", "_version": 3, "_seq_no": 517, "_primary_term": 116, "_score": 1.0, "_source": {"name": "scratch-0046-a-custom", "model_state": "DEPLOYED"}}]}}

$ POST http://localhost:9200/_plugins/_ml/models/J21lVqIB62bUTX2Gx58M/_undeploy
HTTP 200
{"cR47DiLnRu6Yo-9IYlpdIQ": {"stats": {"J21lVqIB62bUTX2Gx58M": "undeployed"}}}

$ DELETE http://localhost:9200/_plugins/_ml/models/J21lVqIB62bUTX2Gx58M
HTTP 200
{"_index": ".plugins-ml-model", "_id": "J21lVqIB62bUTX2Gx58M", "_version": 6, "result": "deleted", "forced_refresh": true, "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 520, "_primary_term": 116}

$ POST http://localhost:9200/_plugins/_ml/connectors/_search
{
 "size": 50,
 "query": {
  "match_all": {}
 },
 "_source": [
  "name"
 ]
}
HTTP 200
{"took": 0, "timed_out": false, "_shards": {"total": 0, "successful": 0, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 0, "relation": "eq"}, "max_score": 0.0, "hits": []}}

$ DELETE http://localhost:9200/scratch-0046-a-custom
HTTP 404
{"error": {"root_cause": [{"type": "index_not_found_exception", "reason": "no such index [scratch-0046-a-custom]", "index": "scratch-0046-a-custom", "resource.id": "scratch-0046-a-custom", "resource.type": "index_or_alias", "index_uuid": "_na_"}], "type": "index_not_found_exception", "reason": "no such index [scratch-0046-a-custom]", "index": "scratch-0046-a-custom", "resource.id": "scratch-0046-a-custom", "resource.type": "index_or_alias", "index_uuid": "_na_"}, "status": 404}

$ DELETE http://localhost:9200/_ingest/pipeline/scratch-0046-a-custom-ingest
HTTP 404
{"error": {"root_cause": [{"type": "resource_not_found_exception", "reason": "pipeline [scratch-0046-a-custom-ingest] is missing"}], "type": "resource_not_found_exception", "reason": "pipeline [scratch-0046-a-custom-ingest] is missing"}, "status": 404}

$ DELETE http://localhost:9200/scratch-0046-a2-filter
HTTP 404
{"error": {"root_cause": [{"type": "index_not_found_exception", "reason": "no such index [scratch-0046-a2-filter]", "index": "scratch-0046-a2-filter", "resource.id": "scratch-0046-a2-filter", "resource.type": "index_or_alias", "index_uuid": "_na_"}], "type": "index_not_found_exception", "reason": "no such index [scratch-0046-a2-filter]", "index": "scratch-0046-a2-filter", "resource.id": "scratch-0046-a2-filter", "resource.type": "index_or_alias", "index_uuid": "_na_"}, "status": 404}

$ DELETE http://localhost:9200/_ingest/pipeline/scratch-0046-a2-filter-ingest
HTTP 404
{"error": {"root_cause": [{"type": "resource_not_found_exception", "reason": "pipeline [scratch-0046-a2-filter-ingest] is missing"}], "type": "resource_not_found_exception", "reason": "pipeline [scratch-0046-a2-filter-ingest] is missing"}, "status": 404}

$ DELETE http://localhost:9200/scratch-0046-b-openai
HTTP 404
{"error": {"root_cause": [{"type": "index_not_found_exception", "reason": "no such index [scratch-0046-b-openai]", "index": "scratch-0046-b-openai", "resource.id": "scratch-0046-b-openai", "resource.type": "index_or_alias", "index_uuid": "_na_"}], "type": "index_not_found_exception", "reason": "no such index [scratch-0046-b-openai]", "index": "scratch-0046-b-openai", "resource.id": "scratch-0046-b-openai", "resource.type": "index_or_alias", "index_uuid": "_na_"}, "status": 404}

$ DELETE http://localhost:9200/_ingest/pipeline/scratch-0046-b-openai-ingest
HTTP 404
{"error": {"root_cause": [{"type": "resource_not_found_exception", "reason": "pipeline [scratch-0046-b-openai-ingest] is missing"}], "type": "resource_not_found_exception", "reason": "pipeline [scratch-0046-b-openai-ingest] is missing"}, "status": 404}

$ PUT http://localhost:9200/_cluster/settings
{
 "persistent": {
  "plugins.ml_commons.trusted_connector_endpoints_regex": null,
  "plugins.ml_commons.connector.private_ip_enabled": null
 }
}
HTTP 200
{"acknowledged": true, "persistent": {}, "transient": {}}

$ GET _cluster/settings?include_defaults=true&flat_settings=true (the two settings, per scope)
persistent plugins.ml_commons.only_run_on_ml_node = "false"
defaults plugins.ml_commons.trusted_connector_endpoints_regex = ["^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.openai\\.com/.*$", "^https://api\\.cohere\\.ai/.*$", "^https://api\\.deepseek\\.com/.*$", "^https://generativelanguage\\.googleapis\\.com/.*$", "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$", "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$"]
defaults plugins.ml_commons.connector.private_ip_enabled = "false"

$ GET http://localhost:9200/_cat/indices?format=json&h=index
HTTP 200
[{"index": ".plugins-ml-model-group"}, {"index": ".plugins-ml-config"}, {"index": "top_queries-2026.12.07-19048"}, {"index": "clients-v1"}, {"index": ".plugins-ml-model"}, {"index": "top_queries-2026.12.06-19047"}, {"index": "top_queries-2026.12.08-19049"}, {"index": ".plugins-ml-task"}, {"index": "documents-v1"}, {"index": "client-emails-v1"}]

$ POST http://localhost:9200/_plugins/_ml/models/_search
{
 "size": 50,
 "query": {
  "match_all": {}
 },
 "_source": [
  "name",
  "model_state"
 ]
}
HTTP 200
{"took": 338, "timed_out": false, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 11, "relation": "eq"}, "max_score": 1.0, "hits": [{"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_1", "_version": 1, "_seq_no": 2, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_2", "_version": 1, "_seq_no": 3, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_3", "_version": 1, "_seq_no": 4, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_6", "_version": 1, "_seq_no": 7, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_8", "_version": 1, "_seq_no": 9, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_5", "_version": 1, "_seq_no": 6, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_7", "_version": 1, "_seq_no": 8, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_4", "_version": 1, "_seq_no": 5, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_0", "_version": 1, "_seq_no": 1, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_9", "_version": 1, "_seq_no": 10, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3", "_version": 354, "_seq_no": 509, "_primary_term": 116, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2", "model_state": "DEPLOYED"}}]}}


(exit 0)

$ cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneb && python3 p1probe.py probe
== settings as found
$ GET _cluster/settings?include_defaults=true&flat_settings=true (the two settings, per scope)
persistent plugins.ml_commons.only_run_on_ml_node = "false"
defaults plugins.ml_commons.trusted_connector_endpoints_regex = ["^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.openai\\.com/.*$", "^https://api\\.cohere\\.ai/.*$", "^https://api\\.deepseek\\.com/.*$", "^https://generativelanguage\\.googleapis\\.com/.*$", "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$", "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$"]
defaults plugins.ml_commons.connector.private_ip_enabled = "false"

== a connector before the settings are changed
$ POST http://localhost:9200/_plugins/_ml/connectors/_create
{
 "name": "scratch-0046-b-openai connector",
 "description": "scratch connector for ticket 0046 phase 1",
 "version": 1,
 "protocol": "http",
 "parameters": {
  "model": "bge-m3"
 },
 "client_config": {
  "read_timeout": 60,
  "connection_timeout": 10
 },
 "actions": [
  {
   "action_type": "predict",
   "method": "POST",
   "url": "http://ollama:11434/v1/embeddings",
   "headers": {
    "content-type": "application/json"
   },
   "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }",
   "pre_process_function": "connector.pre_process.openai.embedding",
   "post_process_function": "connector.post_process.openai.embedding"
  }
 ]
}
HTTP 400
{"error": {"root_cause": [{"type": "illegal_argument_exception", "reason": "Connector credential is null or empty list"}], "type": "illegal_argument_exception", "reason": "Connector credential is null or empty list"}, "status": 400}

== settings changed
$ PUT http://localhost:9200/_cluster/settings
{
 "persistent": {
  "plugins.ml_commons.trusted_connector_endpoints_regex": [
   "^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://api\\.openai\\.com/.*$",
   "^https://api\\.cohere\\.ai/.*$",
   "^https://api\\.deepseek\\.com/.*$",
   "^https://generativelanguage\\.googleapis\\.com/.*$",
   "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$",
   "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$",
   "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$",
   "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$",
   "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$",
   "^http://ollama:11434/api/embed$",
   "^http://ollama:11434/v1/embeddings$"
  ]
 }
}
HTTP 200
{"acknowledged": true, "persistent": {"plugins": {"ml_commons": {"trusted_connector_endpoints_regex": ["^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.openai\\.com/.*$", "^https://api\\.cohere\\.ai/.*$", "^https://api\\.deepseek\\.com/.*$", "^https://generativelanguage\\.googleapis\\.com/.*$", "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$", "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^http://ollama:11434/api/embed$", "^http://ollama:11434/v1/embeddings$"]}}}, "transient": {}}

== a connector with only the trusted list changed
$ POST http://localhost:9200/_plugins/_ml/models/_register
{
 "name": "scratch-0046-b-openai",
 "function_name": "remote",
 "description": "scratch model for ticket 0046 phase 1",
 "connector": {
  "name": "scratch-0046-b-openai connector",
  "description": "scratch connector for ticket 0046 phase 1",
  "version": 1,
  "protocol": "http",
  "parameters": {
   "model": "bge-m3"
  },
  "client_config": {
   "read_timeout": 60,
   "connection_timeout": 10
  },
  "actions": [
   {
    "action_type": "predict",
    "method": "POST",
    "url": "http://ollama:11434/v1/embeddings",
    "headers": {
     "content-type": "application/json"
    },
    "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }",
    "pre_process_function": "connector.pre_process.openai.embedding",
    "post_process_function": "connector.post_process.openai.embedding"
   }
  ]
 }
}
HTTP 200
{"task_id": "KW1mVqIB62bUTX2GCp-F", "status": "CREATED", "model_id": "Km1mVqIB62bUTX2GCp-y"}

task KW1mVqIB62bUTX2GCp-F -> {"model_id": "Km1mVqIB62bUTX2GCp-y", "task_type": "REGISTER_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745857669, "last_update_time": 1796745857739, "is_async": false} after 0.0 s

$ POST http://localhost:9200/_plugins/_ml/models/Km1mVqIB62bUTX2GCp-y/_deploy
HTTP 200
{"task_id": "K21mVqIB62bUTX2GCp_W", "task_type": "DEPLOY_MODEL", "status": "COMPLETED"}

task K21mVqIB62bUTX2GCp_W -> {"model_id": "Km1mVqIB62bUTX2GCp-y", "task_type": "DEPLOY_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745857749, "last_update_time": 1796745857861, "is_async": true} after 0.5 s

$ GET http://localhost:9200/_plugins/_ml/models/Km1mVqIB62bUTX2GCp-y
HTTP 200
{"name": "scratch-0046-b-openai", "model_group_id": "IW1lVqIB62bUTX2Gup80", "algorithm": "REMOTE", "model_version": "2", "description": "scratch model for ticket 0046 phase 1", "model_state": "DEPLOYED", "created_time": 1796745857714, "last_updated_time": 1796745857842, "last_deployed_time": 1796745857842, "auto_redeploy_retry_times": 0, "planning_worker_node_count": 1, "current_worker_node_count": 1, "planning_worker_nodes": ["cR47DiLnRu6Yo-9IYlpdIQ"], "deploy_to_all_nodes": true, "is_hidden": false, "connector": {"name": "scratch-0046-b-openai connector", "version": "1", "description": "scratch connector for ticket 0046 phase 1", "protocol": "http", "parameters": {"model": "bge-m3"}, "actions": [{"action_type": "PREDICT", "method": "POST", "url": "http://ollama:11434/v1/embeddings", "headers": {"content-type": "application/json"}, "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }", "pre_process_function": "connector.pre_process.openai.embedding", "post_process_function": "connector.post_process.openai.embedding"}], "client_config": {"max_connection": 30, "connection_timeout": 10, "read_timeout": 60, "retry_backoff_millis": 200, "retry_timeout_seconds": 30, "max_retry_times": 0, "retry_backoff_policy": "constant", "skip_ssl_verification": false, "mutual_tls_enabled": false}}}

$ POST http://localhost:9200/_plugins/_ml/_predict/text_embedding/Km1mVqIB62bUTX2GCp-y
{
 "text_docs": [
  "address proof",
  "Electricity bill, March 2026\n\nNorthgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026"
 ],
 "return_number": true,
 "target_response": [
  "sentence_embedding"
 ]
}
HTTP 400
{"error": {"root_cause": [{"type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama"}], "type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama", "caused_by": {"type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama"}}, "status": 400}

$ POST http://localhost:9200/_plugins/_ml/models/Km1mVqIB62bUTX2GCp-y/_predict
{
 "parameters": {
  "input": [
   "nevis embedding check"
  ]
 }
}
HTTP 400
{"error": {"root_cause": [{"type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama"}], "type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama", "caused_by": {"type": "illegal_argument_exception", "reason": "Remote inference host name has private ip address: ollama"}}, "status": 400}

$ POST http://localhost:9200/_plugins/_ml/models/Km1mVqIB62bUTX2GCp-y/_undeploy
HTTP 200
{"cR47DiLnRu6Yo-9IYlpdIQ": {"stats": {"Km1mVqIB62bUTX2GCp-y": "undeployed"}}}

$ DELETE http://localhost:9200/_plugins/_ml/models/Km1mVqIB62bUTX2GCp-y
HTTP 200
{"_index": ".plugins-ml-model", "_id": "Km1mVqIB62bUTX2GCp-y", "_version": 5, "result": "deleted", "forced_refresh": true, "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 525, "_primary_term": 116}

$ PUT http://localhost:9200/_cluster/settings
{
 "persistent": {
  "plugins.ml_commons.connector.private_ip_enabled": true
 }
}
HTTP 200
{"acknowledged": true, "persistent": {"plugins": {"ml_commons": {"connector": {"private_ip_enabled": "true"}}}}, "transient": {}}

$ GET _cluster/settings?include_defaults=true&flat_settings=true (the two settings, per scope)
persistent plugins.ml_commons.trusted_connector_endpoints_regex = ["^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.openai\\.com/.*$", "^https://api\\.cohere\\.ai/.*$", "^https://api\\.deepseek\\.com/.*$", "^https://generativelanguage\\.googleapis\\.com/.*$", "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$", "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^http://ollama:11434/api/embed$", "^http://ollama:11434/v1/embeddings$"]
persistent plugins.ml_commons.connector.private_ip_enabled = "true"
persistent plugins.ml_commons.only_run_on_ml_node = "false"

===== a-custom
$ POST http://localhost:9200/_plugins/_ml/models/_register
{
 "name": "scratch-0046-a-custom",
 "function_name": "remote",
 "description": "scratch model for ticket 0046 phase 1",
 "connector": {
  "name": "scratch-0046-a-custom connector",
  "description": "scratch connector for ticket 0046 phase 1",
  "version": 1,
  "protocol": "http",
  "parameters": {
   "model": "bge-m3"
  },
  "client_config": {
   "read_timeout": 60,
   "connection_timeout": 10
  },
  "actions": [
   {
    "action_type": "predict",
    "method": "POST",
    "url": "http://ollama:11434/api/embed",
    "headers": {
     "content-type": "application/json"
    },
    "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }",
    "pre_process_function": "connector.pre_process.openai.embedding",
    "post_process_function": "\ndef name = \"sentence_embedding\";\ndef embeddings = params.embeddings;\nif (embeddings == null || embeddings.length == 0) { return null; }\nStringBuilder builder = new StringBuilder(\"[\");\nfor (int i = 0; i < embeddings.length; i++) {\n  if (i > 0) { builder.append(\",\"); }\n  builder.append(\"{\\\"name\\\":\\\"\" + name + \"\\\",\\\"data_type\\\":\\\"FLOAT32\\\",\\\"shape\\\":[\" + embeddings[i].length + \"],\\\"data\\\":\" + embeddings[i] + \"}\");\n}\nbuilder.append(\"]\");\nreturn builder.toString();\n"
   }
  ]
 }
}
HTTP 200
{"task_id": "LG1mVqIB62bUTX2GFZ_R", "status": "CREATED", "model_id": "LW1mVqIB62bUTX2GFZ_6"}

task LG1mVqIB62bUTX2GFZ_R -> {"model_id": "LW1mVqIB62bUTX2GFZ_6", "task_type": "REGISTER_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745860560, "last_update_time": 1796745860624, "is_async": false} after 0.0 s

$ POST http://localhost:9200/_plugins/_ml/models/LW1mVqIB62bUTX2GFZ_6/_deploy
HTTP 200
{"task_id": "Lm1mVqIB62bUTX2GFp8c", "task_type": "DEPLOY_MODEL", "status": "COMPLETED"}

task Lm1mVqIB62bUTX2GFp8c -> {"model_id": "LW1mVqIB62bUTX2GFZ_6", "task_type": "DEPLOY_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745860635, "last_update_time": 1796745860699, "is_async": true} after 0.5 s

$ GET http://localhost:9200/_plugins/_ml/models/LW1mVqIB62bUTX2GFZ_6
HTTP 200
{"name": "scratch-0046-a-custom", "model_group_id": "JW1lVqIB62bUTX2Gxp_L", "algorithm": "REMOTE", "model_version": "2", "description": "scratch model for ticket 0046 phase 1", "model_state": "DEPLOYED", "created_time": 1796745860601, "last_updated_time": 1796745860679, "last_deployed_time": 1796745860679, "auto_redeploy_retry_times": 0, "planning_worker_node_count": 1, "current_worker_node_count": 1, "planning_worker_nodes": ["cR47DiLnRu6Yo-9IYlpdIQ"], "deploy_to_all_nodes": true, "is_hidden": false, "connector": {"name": "scratch-0046-a-custom connector", "version": "1", "description": "scratch connector for ticket 0046 phase 1", "protocol": "http", "parameters": {"model": "bge-m3"}, "actions": [{"action_type": "PREDICT", "method": "POST", "url": "http://ollama:11434/api/embed", "headers": {"content-type": "application/json"}, "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }", "pre_process_function": "connector.pre_process.openai.embedding", "post_process_function": "\ndef name = \"sentence_embedding\";\ndef embeddings = params.embeddings;\nif (embeddings == null || embeddings.length == 0) { return null; }\nStringBuilder builder = new StringBuilder(\"[\");\nfor (int i = 0; i < embeddings.length; i++) {\n  if (i > 0) { builder.append(\",\"); }\n  builder.append(\"{\\\"name\\\":\\\"\" + name + \"\\\",\\\"data_type\\\":\\\"FLOAT32\\\",\\\"shape\\\":[\" + embeddings[i].length + \"],\\\"data\\\":\" + embeddings[i] + \"}\");\n}\nbuilder.append(\"]\");\nreturn builder.toString();\n"}], "client_config": {"max_connection": 30, "connection_timeout": 10, "read_timeout": 60, "retry_backoff_millis": 200, "retry_timeout_seconds": 30, "max_retry_times": 0, "retry_backoff_policy": "constant", "skip_ssl_verification": false, "mutual_tls_enabled": false}}}

$ POST http://localhost:9200/_plugins/_ml/_predict/text_embedding/LW1mVqIB62bUTX2GFZ_6
{
 "text_docs": [
  "address proof",
  "Electricity bill, March 2026\n\nNorthgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026"
 ],
 "return_number": true,
 "target_response": [
  "sentence_embedding"
 ]
}
HTTP 200
{"inference_results": [{"output": [{"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0047, 0.0267, -0.0074]...>"}, {"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0063, 0.0345, -0.0227]...>"}], "status_code": 200}]}

dimensions [1024, 1024] cosine(address proof, bill chunk) 0.3863 probe 0.3863

$ POST http://localhost:9200/_plugins/_ml/models/LW1mVqIB62bUTX2GFZ_6/_predict
{
 "parameters": {
  "input": [
   "nevis embedding check"
  ]
 }
}
HTTP 200
{"inference_results": [{"output": [{"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0294, -0.0105, -0.0059]...>"}], "status_code": 200}]}

$ PUT http://localhost:9200/_ingest/pipeline/scratch-0046-a-custom-ingest
HTTP 200
{"acknowledged": true}

$ PUT http://localhost:9200/scratch-0046-a-custom
HTTP 200
{"acknowledged": true, "shards_acknowledged": true, "index": "scratch-0046-a-custom"}

$ PUT http://localhost:9200/scratch-0046-a-custom/_doc/0001?refresh=wait_for
{
 "id": "0001",
 "client_id": "scratch",
 "title": "Electricity bill, March 2026",
 "content": "Northgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026.",
 "summary": "scratch",
 "created_at": "2026-12-08T21:00:00Z"
}
HTTP 201
{"_index": "scratch-0046-a-custom", "_id": "0001", "_version": 1, "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 0, "_primary_term": 1}

$ GET http://localhost:9200/scratch-0046-a-custom/_doc/0001
HTTP 200
{"_index": "scratch-0046-a-custom", "_id": "0001", "_version": 1, "_seq_no": 0, "_primary_term": 1, "found": true, "_source": {"summary": "scratch", "created_at": "2026-12-08T21:00:00Z", "title": "Electricity bill, March 2026", "embedding_chunks_vector": [{"knn": "<1024 numbers: [-0.0076, 0.0325, -0.0224]...>"}], "client_id": "scratch", "content": "Northgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026.", "embedding_chunks": ["Electricity bill, March 2026\n\nNorthgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026."], "id": "0001"}}

chunks 1 vector dims [1024]

$ POST http://localhost:9200/scratch-0046-a-custom/_search
{
 "_source": [
  "id",
  "title"
 ],
 "query": {
  "nested": {
   "path": "embedding_chunks_vector",
   "score_mode": "max",
   "query": {
    "neural": {
     "embedding_chunks_vector.knn": {
      "query_text": "address proof",
      "model_id": "LW1mVqIB62bUTX2GFZ_6",
      "k": 10
     }
    }
   }
  }
 }
}
HTTP 200
{"took": 109, "timed_out": false, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 1, "relation": "eq"}, "max_score": 0.69236386, "hits": [{"_index": "scratch-0046-a-custom", "_id": "0001", "_score": 0.69236386, "_source": {"id": "0001", "title": "Electricity bill, March 2026"}}]}}

hit 0001 score 0.69236386 cosine 0.3847

===== a2-filter
$ POST http://localhost:9200/_plugins/_ml/models/_register
{
 "name": "scratch-0046-a2-filter",
 "function_name": "remote",
 "description": "scratch model for ticket 0046 phase 1",
 "connector": {
  "name": "scratch-0046-a2-filter connector",
  "description": "scratch connector for ticket 0046 phase 1",
  "version": 1,
  "protocol": "http",
  "parameters": {
   "model": "bge-m3",
   "response_filter": "$.embeddings"
  },
  "client_config": {
   "read_timeout": 60,
   "connection_timeout": 10
  },
  "actions": [
   {
    "action_type": "predict",
    "method": "POST",
    "url": "http://ollama:11434/api/embed",
    "headers": {
     "content-type": "application/json"
    },
    "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }",
    "pre_process_function": "connector.pre_process.openai.embedding",
    "post_process_function": "connector.post_process.default.embedding"
   }
  ]
 }
}
HTTP 200
{"task_id": "MW1mVqIB62bUTX2GHp9W", "status": "CREATED", "model_id": "Mm1mVqIB62bUTX2GHp-B"}

task MW1mVqIB62bUTX2GHp9W -> {"model_id": "Mm1mVqIB62bUTX2GHp-B", "task_type": "REGISTER_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745862741, "last_update_time": 1796745862807, "is_async": false} after 0.0 s

$ POST http://localhost:9200/_plugins/_ml/models/Mm1mVqIB62bUTX2GHp-B/_deploy
HTTP 200
{"task_id": "M21mVqIB62bUTX2GHp-h", "task_type": "DEPLOY_MODEL", "status": "COMPLETED"}

task M21mVqIB62bUTX2GHp-h -> {"model_id": "Mm1mVqIB62bUTX2GHp-B", "task_type": "DEPLOY_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745862817, "last_update_time": 1796745862917, "is_async": true} after 0.5 s

$ GET http://localhost:9200/_plugins/_ml/models/Mm1mVqIB62bUTX2GHp-B
HTTP 200
{"name": "scratch-0046-a2-filter", "model_group_id": "MG1mVqIB62bUTX2GHp9A", "algorithm": "REMOTE", "model_version": "1", "description": "scratch model for ticket 0046 phase 1", "model_state": "DEPLOYED", "created_time": 1796745862784, "last_updated_time": 1796745862897, "last_deployed_time": 1796745862897, "auto_redeploy_retry_times": 0, "planning_worker_node_count": 1, "current_worker_node_count": 1, "planning_worker_nodes": ["cR47DiLnRu6Yo-9IYlpdIQ"], "deploy_to_all_nodes": true, "is_hidden": false, "connector": {"name": "scratch-0046-a2-filter connector", "version": "1", "description": "scratch connector for ticket 0046 phase 1", "protocol": "http", "parameters": {"response_filter": "$.embeddings", "model": "bge-m3"}, "actions": [{"action_type": "PREDICT", "method": "POST", "url": "http://ollama:11434/api/embed", "headers": {"content-type": "application/json"}, "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }", "pre_process_function": "connector.pre_process.openai.embedding", "post_process_function": "connector.post_process.default.embedding"}], "client_config": {"max_connection": 30, "connection_timeout": 10, "read_timeout": 60, "retry_backoff_millis": 200, "retry_timeout_seconds": 30, "max_retry_times": 0, "retry_backoff_policy": "constant", "skip_ssl_verification": false, "mutual_tls_enabled": false}}}

$ POST http://localhost:9200/_plugins/_ml/_predict/text_embedding/Mm1mVqIB62bUTX2GHp-B
{
 "text_docs": [
  "address proof",
  "Electricity bill, March 2026\n\nNorthgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026"
 ],
 "return_number": true,
 "target_response": [
  "sentence_embedding"
 ]
}
HTTP 200
{"inference_results": [{"output": [{"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0047, 0.0267, -0.0074]...>"}, {"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0063, 0.0345, -0.0227]...>"}], "status_code": 200}]}

dimensions [1024, 1024] cosine(address proof, bill chunk) 0.3863 probe 0.3863

$ POST http://localhost:9200/_plugins/_ml/models/Mm1mVqIB62bUTX2GHp-B/_predict
{
 "parameters": {
  "input": [
   "nevis embedding check"
  ]
 }
}
HTTP 200
{"inference_results": [{"output": [{"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0294, -0.0105, -0.0059]...>"}], "status_code": 200}]}

$ PUT http://localhost:9200/_ingest/pipeline/scratch-0046-a2-filter-ingest
HTTP 200
{"acknowledged": true}

$ PUT http://localhost:9200/scratch-0046-a2-filter
HTTP 200
{"acknowledged": true, "shards_acknowledged": true, "index": "scratch-0046-a2-filter"}

$ PUT http://localhost:9200/scratch-0046-a2-filter/_doc/0001?refresh=wait_for
{
 "id": "0001",
 "client_id": "scratch",
 "title": "Electricity bill, March 2026",
 "content": "Northgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026.",
 "summary": "scratch",
 "created_at": "2026-12-08T21:00:00Z"
}
HTTP 201
{"_index": "scratch-0046-a2-filter", "_id": "0001", "_version": 1, "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 0, "_primary_term": 1}

$ GET http://localhost:9200/scratch-0046-a2-filter/_doc/0001
HTTP 200
{"_index": "scratch-0046-a2-filter", "_id": "0001", "_version": 1, "_seq_no": 0, "_primary_term": 1, "found": true, "_source": {"summary": "scratch", "created_at": "2026-12-08T21:00:00Z", "title": "Electricity bill, March 2026", "embedding_chunks_vector": [{"knn": "<1024 numbers: [-0.0076, 0.0325, -0.0224]...>"}], "client_id": "scratch", "content": "Northgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026.", "embedding_chunks": ["Electricity bill, March 2026\n\nNorthgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026."], "id": "0001"}}

chunks 1 vector dims [1024]

$ POST http://localhost:9200/scratch-0046-a2-filter/_search
{
 "_source": [
  "id",
  "title"
 ],
 "query": {
  "nested": {
   "path": "embedding_chunks_vector",
   "score_mode": "max",
   "query": {
    "neural": {
     "embedding_chunks_vector.knn": {
      "query_text": "address proof",
      "model_id": "Mm1mVqIB62bUTX2GHp-B",
      "k": 10
     }
    }
   }
  }
 }
}
HTTP 200
{"took": 50, "timed_out": false, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 1, "relation": "eq"}, "max_score": 0.69236386, "hits": [{"_index": "scratch-0046-a2-filter", "_id": "0001", "_score": 0.69236386, "_source": {"id": "0001", "title": "Electricity bill, March 2026"}}]}}

hit 0001 score 0.69236386 cosine 0.3847

===== b-openai
$ POST http://localhost:9200/_plugins/_ml/models/_register
{
 "name": "scratch-0046-b-openai",
 "function_name": "remote",
 "description": "scratch model for ticket 0046 phase 1",
 "connector": {
  "name": "scratch-0046-b-openai connector",
  "description": "scratch connector for ticket 0046 phase 1",
  "version": 1,
  "protocol": "http",
  "parameters": {
   "model": "bge-m3"
  },
  "client_config": {
   "read_timeout": 60,
   "connection_timeout": 10
  },
  "actions": [
   {
    "action_type": "predict",
    "method": "POST",
    "url": "http://ollama:11434/v1/embeddings",
    "headers": {
     "content-type": "application/json"
    },
    "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }",
    "pre_process_function": "connector.pre_process.openai.embedding",
    "post_process_function": "connector.post_process.openai.embedding"
   }
  ]
 }
}
HTTP 200
{"task_id": "NW1mVqIB62bUTX2GJp-2", "status": "CREATED", "model_id": "Nm1mVqIB62bUTX2GJp_g"}

task NW1mVqIB62bUTX2GJp-2 -> {"model_id": "Nm1mVqIB62bUTX2GJp_g", "task_type": "REGISTER_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745864885, "last_update_time": 1796745864948, "is_async": false} after 0.0 s

$ POST http://localhost:9200/_plugins/_ml/models/Nm1mVqIB62bUTX2GJp_g/_deploy
HTTP 200
{"task_id": "N21mVqIB62bUTX2GJp_9", "task_type": "DEPLOY_MODEL", "status": "COMPLETED"}

task N21mVqIB62bUTX2GJp_9 -> {"model_id": "Nm1mVqIB62bUTX2GJp_g", "task_type": "DEPLOY_MODEL", "function_name": "REMOTE", "state": "COMPLETED", "worker_node": ["cR47DiLnRu6Yo-9IYlpdIQ"], "create_time": 1796745864957, "last_update_time": 1796745865021, "is_async": true} after 0.5 s

$ GET http://localhost:9200/_plugins/_ml/models/Nm1mVqIB62bUTX2GJp_g
HTTP 200
{"name": "scratch-0046-b-openai", "model_group_id": "IW1lVqIB62bUTX2Gup80", "algorithm": "REMOTE", "model_version": "3", "description": "scratch model for ticket 0046 phase 1", "model_state": "DEPLOYED", "created_time": 1796745864928, "last_updated_time": 1796745865002, "last_deployed_time": 1796745865002, "auto_redeploy_retry_times": 0, "planning_worker_node_count": 1, "current_worker_node_count": 1, "planning_worker_nodes": ["cR47DiLnRu6Yo-9IYlpdIQ"], "deploy_to_all_nodes": true, "is_hidden": false, "connector": {"name": "scratch-0046-b-openai connector", "version": "1", "description": "scratch connector for ticket 0046 phase 1", "protocol": "http", "parameters": {"model": "bge-m3"}, "actions": [{"action_type": "PREDICT", "method": "POST", "url": "http://ollama:11434/v1/embeddings", "headers": {"content-type": "application/json"}, "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }", "pre_process_function": "connector.pre_process.openai.embedding", "post_process_function": "connector.post_process.openai.embedding"}], "client_config": {"max_connection": 30, "connection_timeout": 10, "read_timeout": 60, "retry_backoff_millis": 200, "retry_timeout_seconds": 30, "max_retry_times": 0, "retry_backoff_policy": "constant", "skip_ssl_verification": false, "mutual_tls_enabled": false}}}

$ POST http://localhost:9200/_plugins/_ml/_predict/text_embedding/Nm1mVqIB62bUTX2GJp_g
{
 "text_docs": [
  "address proof",
  "Electricity bill, March 2026\n\nNorthgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026"
 ],
 "return_number": true,
 "target_response": [
  "sentence_embedding"
 ]
}
HTTP 200
{"inference_results": [{"output": [{"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0047, 0.0267, -0.0074]...>"}, {"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0063, 0.0345, -0.0227]...>"}], "status_code": 200}]}

dimensions [1024, 1024] cosine(address proof, bill chunk) 0.3863 probe 0.3863

$ POST http://localhost:9200/_plugins/_ml/models/Nm1mVqIB62bUTX2GJp_g/_predict
{
 "parameters": {
  "input": [
   "nevis embedding check"
  ]
 }
}
HTTP 200
{"inference_results": [{"output": [{"name": "sentence_embedding", "data_type": "FLOAT32", "shape": [1024], "data": "<1024 numbers: [-0.0294, -0.0105, -0.0059]...>"}], "status_code": 200}]}

$ PUT http://localhost:9200/_ingest/pipeline/scratch-0046-b-openai-ingest
HTTP 200
{"acknowledged": true}

$ PUT http://localhost:9200/scratch-0046-b-openai
HTTP 200
{"acknowledged": true, "shards_acknowledged": true, "index": "scratch-0046-b-openai"}

$ PUT http://localhost:9200/scratch-0046-b-openai/_doc/0001?refresh=wait_for
{
 "id": "0001",
 "client_id": "scratch",
 "title": "Electricity bill, March 2026",
 "content": "Northgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026.",
 "summary": "scratch",
 "created_at": "2026-12-08T21:00:00Z"
}
HTTP 201
{"_index": "scratch-0046-b-openai", "_id": "0001", "_version": 1, "result": "created", "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 0, "_primary_term": 1}

$ GET http://localhost:9200/scratch-0046-b-openai/_doc/0001
HTTP 200
{"_index": "scratch-0046-b-openai", "_id": "0001", "_version": 1, "_seq_no": 0, "_primary_term": 1, "found": true, "_source": {"summary": "scratch", "created_at": "2026-12-08T21:00:00Z", "title": "Electricity bill, March 2026", "embedding_chunks_vector": [{"knn": "<1024 numbers: [-0.0076, 0.0325, -0.0224]...>"}], "client_id": "scratch", "content": "Northgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026.", "embedding_chunks": ["Electricity bill, March 2026\n\nNorthgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge \u00a314.20. Amount due \u00a3103.43, collected by direct debit on 15 April 2026."], "id": "0001"}}

chunks 1 vector dims [1024]

$ POST http://localhost:9200/scratch-0046-b-openai/_search
{
 "_source": [
  "id",
  "title"
 ],
 "query": {
  "nested": {
   "path": "embedding_chunks_vector",
   "score_mode": "max",
   "query": {
    "neural": {
     "embedding_chunks_vector.knn": {
      "query_text": "address proof",
      "model_id": "Nm1mVqIB62bUTX2GJp_g",
      "k": 10
     }
    }
   }
  }
 }
}
HTTP 200
{"took": 49, "timed_out": false, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 1, "relation": "eq"}, "max_score": 0.69236386, "hits": [{"_index": "scratch-0046-b-openai", "_id": "0001", "_score": 0.69236386, "_source": {"id": "0001", "title": "Electricity bill, March 2026"}}]}}

hit 0001 score 0.69236386 cosine 0.3847


(exit 0)

```

## out-05-p1c-cleanup

`out-05-p1c-cleanup.txt`:

```
$ docker compose up -d --wait opensearch ollama
 Container nevis-ollama-1  Starting
 Container nevis-opensearch-1  Starting
 Container nevis-ollama-1  Started
 Container nevis-opensearch-1  Started
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy

(exit 0)

$ cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneb && python3 p1probe.py cleanup
$ POST http://localhost:9200/_plugins/_ml/models/_search
{
 "size": 50,
 "query": {
  "prefix": {
   "name.keyword": "scratch-0046"
  }
 },
 "_source": [
  "name",
  "model_state"
 ]
}
HTTP 200
{"took": 88, "timed_out": false, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 3, "relation": "eq"}, "max_score": 1.0, "hits": [{"_index": ".plugins-ml-model", "_id": "LW1mVqIB62bUTX2GFZ_6", "_version": 3, "_seq_no": 528, "_primary_term": 116, "_score": 1.0, "_source": {"name": "scratch-0046-a-custom", "model_state": "DEPLOYED"}}, {"_index": ".plugins-ml-model", "_id": "Mm1mVqIB62bUTX2GHp-B", "_version": 3, "_seq_no": 531, "_primary_term": 116, "_score": 1.0, "_source": {"name": "scratch-0046-a2-filter", "model_state": "DEPLOYED"}}, {"_index": ".plugins-ml-model", "_id": "Nm1mVqIB62bUTX2GJp_g", "_version": 3, "_seq_no": 534, "_primary_term": 116, "_score": 1.0, "_source": {"name": "scratch-0046-b-openai", "model_state": "DEPLOYED"}}]}}

$ POST http://localhost:9200/_plugins/_ml/models/LW1mVqIB62bUTX2GFZ_6/_undeploy
HTTP 200
{"cR47DiLnRu6Yo-9IYlpdIQ": {"stats": {"LW1mVqIB62bUTX2GFZ_6": "not_found"}}}

$ DELETE http://localhost:9200/_plugins/_ml/models/LW1mVqIB62bUTX2GFZ_6
HTTP 200
{"_index": ".plugins-ml-model", "_id": "LW1mVqIB62bUTX2GFZ_6", "_version": 5, "result": "deleted", "forced_refresh": true, "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 536, "_primary_term": 117}

$ POST http://localhost:9200/_plugins/_ml/models/Mm1mVqIB62bUTX2GHp-B/_undeploy
HTTP 200
{"cR47DiLnRu6Yo-9IYlpdIQ": {"stats": {"Mm1mVqIB62bUTX2GHp-B": "not_found"}}}

$ DELETE http://localhost:9200/_plugins/_ml/models/Mm1mVqIB62bUTX2GHp-B
HTTP 200
{"_index": ".plugins-ml-model", "_id": "Mm1mVqIB62bUTX2GHp-B", "_version": 5, "result": "deleted", "forced_refresh": true, "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 538, "_primary_term": 117}

$ POST http://localhost:9200/_plugins/_ml/models/Nm1mVqIB62bUTX2GJp_g/_undeploy
HTTP 200
{"cR47DiLnRu6Yo-9IYlpdIQ": {"stats": {"Nm1mVqIB62bUTX2GJp_g": "not_found"}}}

$ DELETE http://localhost:9200/_plugins/_ml/models/Nm1mVqIB62bUTX2GJp_g
HTTP 200
{"_index": ".plugins-ml-model", "_id": "Nm1mVqIB62bUTX2GJp_g", "_version": 5, "result": "deleted", "forced_refresh": true, "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 540, "_primary_term": 117}

$ POST http://localhost:9200/_plugins/_ml/connectors/_search
{
 "size": 50,
 "query": {
  "match_all": {}
 },
 "_source": [
  "name"
 ]
}
HTTP 200
{"took": 0, "timed_out": false, "_shards": {"total": 0, "successful": 0, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 0, "relation": "eq"}, "max_score": 0.0, "hits": []}}

$ DELETE http://localhost:9200/scratch-0046-a-custom
HTTP 200
{"acknowledged": true}

$ DELETE http://localhost:9200/_ingest/pipeline/scratch-0046-a-custom-ingest
HTTP 200
{"acknowledged": true}

$ DELETE http://localhost:9200/scratch-0046-a2-filter
HTTP 200
{"acknowledged": true}

$ DELETE http://localhost:9200/_ingest/pipeline/scratch-0046-a2-filter-ingest
HTTP 200
{"acknowledged": true}

$ DELETE http://localhost:9200/scratch-0046-b-openai
HTTP 200
{"acknowledged": true}

$ DELETE http://localhost:9200/_ingest/pipeline/scratch-0046-b-openai-ingest
HTTP 200
{"acknowledged": true}

$ PUT http://localhost:9200/_cluster/settings
{
 "persistent": {
  "plugins.ml_commons.trusted_connector_endpoints_regex": null,
  "plugins.ml_commons.connector.private_ip_enabled": null
 }
}
HTTP 200
{"acknowledged": true, "persistent": {}, "transient": {}}

$ GET _cluster/settings?include_defaults=true&flat_settings=true (the two settings, per scope)
persistent plugins.ml_commons.only_run_on_ml_node = "false"
defaults plugins.ml_commons.trusted_connector_endpoints_regex = ["^https://runtime\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.sagemaker\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://api\\.openai\\.com/.*$", "^https://api\\.cohere\\.ai/.*$", "^https://api\\.deepseek\\.com/.*$", "^https://generativelanguage\\.googleapis\\.com/.*$", "^https://([a-z0-9][a-z0-9-]*-)?aiplatform\\.googleapis\\.com/.*$", "^https://bedrock-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock-agent-runtime\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://bedrock\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com/.*$", "^https://textract\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://comprehend\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$", "^https://rekognition(-fips)?\\.[a-z]{2,4}-[a-z]+(-[a-z]+)?-[0-9]+\\.amazonaws\\.com$"]
defaults plugins.ml_commons.connector.private_ip_enabled = "false"

== an inline connector to Ollama with the default trusted list
$ POST http://localhost:9200/_plugins/_ml/models/_register
{
 "name": "scratch-0046-b-openai",
 "function_name": "remote",
 "description": "scratch model for ticket 0046 phase 1",
 "connector": {
  "name": "scratch-0046-b-openai connector",
  "description": "scratch connector for ticket 0046 phase 1",
  "version": 1,
  "protocol": "http",
  "parameters": {
   "model": "bge-m3"
  },
  "client_config": {
   "read_timeout": 60,
   "connection_timeout": 10
  },
  "actions": [
   {
    "action_type": "predict",
    "method": "POST",
    "url": "http://ollama:11434/v1/embeddings",
    "headers": {
     "content-type": "application/json"
    },
    "request_body": "{ \"model\": \"${parameters.model}\", \"input\": ${parameters.input} }",
    "pre_process_function": "connector.pre_process.openai.embedding",
    "post_process_function": "connector.post_process.openai.embedding"
   }
  ]
 }
}
HTTP 400
{"error": {"root_cause": [{"type": "illegal_argument_exception", "reason": "Connector URL is not matching the trusted connector endpoint regex"}], "type": "illegal_argument_exception", "reason": "Connector URL is not matching the trusted connector endpoint regex"}, "status": 400}

$ GET http://localhost:9200/_cat/indices?format=json&h=index
HTTP 200
[{"index": ".plugins-ml-model-group"}, {"index": ".plugins-ml-config"}, {"index": "top_queries-2026.12.07-19048"}, {"index": "clients-v1"}, {"index": ".plugins-ml-model"}, {"index": "top_queries-2026.12.06-19047"}, {"index": "top_queries-2026.12.08-19049"}, {"index": ".plugins-ml-task"}, {"index": "documents-v1"}, {"index": "client-emails-v1"}]

$ POST http://localhost:9200/_plugins/_ml/models/_search
{
 "size": 50,
 "query": {
  "match_all": {}
 },
 "_source": [
  "name",
  "model_state"
 ]
}
HTTP 200
{"took": 518, "timed_out": false, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 11, "relation": "eq"}, "max_score": 1.0, "hits": [{"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_1", "_version": 1, "_seq_no": 2, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_2", "_version": 1, "_seq_no": 3, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_3", "_version": 1, "_seq_no": 4, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_6", "_version": 1, "_seq_no": 7, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_8", "_version": 1, "_seq_no": 9, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_5", "_version": 1, "_seq_no": 6, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_7", "_version": 1, "_seq_no": 8, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_4", "_version": 1, "_seq_no": 5, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_0", "_version": 1, "_seq_no": 1, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3_9", "_version": 1, "_seq_no": 10, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model", "_id": "s1MdTKIBsNrceW0Dntz3", "_version": 354, "_seq_no": 509, "_primary_term": 116, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2", "model_state": "DEPLOYED"}}]}}


(exit 0)

$ docker exec nevis-ollama-1 ollama rm bge-m3
[?2026h[?25l[1G[K[?25h[?2026l[?25l[2K[1G[?25hdeleted 'bge-m3'

(exit 0)

$ curl -s http://localhost:11434/api/tags | python3 -c 'import json,sys; [print(m["name"], m["digest"][:12], m["size"]) for m in json.load(sys.stdin)["models"]]'
qwen2.5:1.5b 65ec06548149 986061892

(exit 0)

$ curl -s http://localhost:11434/api/ps
{"models":[]}
(exit 0)

$ docker compose stop opensearch ollama
 Container nevis-ollama-1  Stopping
 Container nevis-opensearch-1  Stopping
 Container nevis-ollama-1  Stopped
 Container nevis-opensearch-1  Stopped

(exit 0)

$ docker compose ps -a
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                      PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          30 minutes ago   Exited (3) 30 minutes ago   
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       3 minutes ago    Exited (0) 1 second ago     
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   3 minutes ago    Exited (143) 1 second ago   

(exit 0)

```

## out-08-p1d-groups

`out-08-p1d-groups.txt`:

```
$ docker compose up -d --wait opensearch ollama
 Container nevis-ollama-1  Starting
 Container nevis-opensearch-1  Starting
 Container nevis-ollama-1  Started
 Container nevis-opensearch-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy

(exit 0)

$ cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneb && python3 groups.py
$ POST http://localhost:9200/_plugins/_ml/model_groups/_search
{
 "size": 100,
 "query": {
  "match_all": {}
 },
 "_source": [
  "name"
 ]
}
HTTP 200
{"took": 53, "timed_out": false, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 4, "relation": "eq"}, "max_score": 1.0, "hits": [{"_index": ".plugins-ml-model-group", "_id": "r1MdTKIBsNrceW0DmNyY", "_version": 2, "_seq_no": 1, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}, {"_index": ".plugins-ml-model-group", "_id": "JW1lVqIB62bUTX2Gxp_L", "_version": 3, "_seq_no": 16, "_primary_term": 116, "_score": 1.0, "_source": {"name": "scratch-0046-a-custom"}}, {"_index": ".plugins-ml-model-group", "_id": "MG1mVqIB62bUTX2GHp9A", "_version": 2, "_seq_no": 18, "_primary_term": 116, "_score": 1.0, "_source": {"name": "scratch-0046-a2-filter"}}, {"_index": ".plugins-ml-model-group", "_id": "IW1lVqIB62bUTX2Gup80", "_version": 4, "_seq_no": 19, "_primary_term": 116, "_score": 1.0, "_source": {"name": "scratch-0046-b-openai"}}]}}

$ DELETE http://localhost:9200/_plugins/_ml/model_groups/JW1lVqIB62bUTX2Gxp_L
HTTP 200
{"_index": ".plugins-ml-model-group", "_id": "JW1lVqIB62bUTX2Gxp_L", "_version": 4, "result": "deleted", "forced_refresh": true, "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 20, "_primary_term": 118}

$ DELETE http://localhost:9200/_plugins/_ml/model_groups/MG1mVqIB62bUTX2GHp9A
HTTP 200
{"_index": ".plugins-ml-model-group", "_id": "MG1mVqIB62bUTX2GHp9A", "_version": 3, "result": "deleted", "forced_refresh": true, "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 21, "_primary_term": 118}

$ DELETE http://localhost:9200/_plugins/_ml/model_groups/IW1lVqIB62bUTX2Gup80
HTTP 200
{"_index": ".plugins-ml-model-group", "_id": "IW1lVqIB62bUTX2Gup80", "_version": 5, "result": "deleted", "forced_refresh": true, "_shards": {"total": 1, "successful": 1, "failed": 0}, "_seq_no": 22, "_primary_term": 118}

$ POST http://localhost:9200/_plugins/_ml/model_groups/_search
{
 "size": 100,
 "query": {
  "match_all": {}
 },
 "_source": [
  "name"
 ]
}
HTTP 200
{"took": 4, "timed_out": false, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0}, "hits": {"total": {"value": 1, "relation": "eq"}, "max_score": 1.0, "hits": [{"_index": ".plugins-ml-model-group", "_id": "r1MdTKIBsNrceW0DmNyY", "_version": 2, "_seq_no": 1, "_primary_term": 1, "_score": 1.0, "_source": {"name": "huggingface/sentence-transformers/all-MiniLM-L6-v2"}}]}}


(exit 0)

$ docker compose stop opensearch ollama
 Container nevis-ollama-1  Stopping
 Container nevis-opensearch-1  Stopping
 Container nevis-ollama-1  Stopped
 Container nevis-opensearch-1  Stopped

(exit 0)

$ docker compose ps -a
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                      PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          31 minutes ago   Exited (3) 31 minutes ago   
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       4 minutes ago    Exited (0) 2 seconds ago    
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   4 minutes ago    Exited (143) 1 second ago   

(exit 0)

```

## out-11-red

`out-11-red.txt`:

```
$ make test-unit
docker compose run --rm tools pytest -m unit
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1307 items / 4 errors / 239 deselected / 1068 selected

==================================== ERRORS ====================================
_____ ERROR collecting tests/unit/steps/test_embedding_cluster_settings.py _____
ImportError while importing test module '/app/tests/unit/steps/test_embedding_cluster_settings.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/steps/test_embedding_cluster_settings.py:8: in <module>
    from app.bootstrap.embedding import EmbeddingModel
E   ModuleNotFoundError: No module named 'app.bootstrap.embedding'
_______________ ERROR collecting tests/unit/steps/test_order.py ________________
ImportError while importing test module '/app/tests/unit/steps/test_order.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/steps/test_order.py:6: in <module>
    from app.bootstrap.steps.remote_embedding_model import ensure_embedding_ollama_model
E   ModuleNotFoundError: No module named 'app.bootstrap.steps.remote_embedding_model'
_______ ERROR collecting tests/unit/steps/test_remote_embedding_model.py _______
ImportError while importing test module '/app/tests/unit/steps/test_remote_embedding_model.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/steps/test_remote_embedding_model.py:13: in <module>
    from app.bootstrap.embedding import BGE_M3, MINILM, EmbeddingModel
E   ModuleNotFoundError: No module named 'app.bootstrap.embedding'
____________ ERROR collecting tests/unit/test_embedding_profiles.py ____________
ImportError while importing test module '/app/tests/unit/test_embedding_profiles.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_embedding_profiles.py:6: in <module>
    from app.bootstrap.embedding import BGE_M3, MINILM, PROFILES, EmbeddingModel, EmbeddingProfile
E   ModuleNotFoundError: No module named 'app.bootstrap.embedding'
=========================== short test summary info ============================
ERROR tests/unit/steps/test_embedding_cluster_settings.py
ERROR tests/unit/steps/test_order.py
ERROR tests/unit/steps/test_remote_embedding_model.py
ERROR tests/unit/test_embedding_profiles.py
!!!!!!!!!!!!!!!!!!! Interrupted: 4 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 239 deselected, 4 errors in 10.71s ======================

make: *** [Makefile:68: test-unit] Error 2

(exit 2)

```

## out-13-check

`out-13-check.txt`:

```
$ make format
docker compose run --rm tools ruff format
133 files left unchanged

(exit 0)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
133 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 133 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1372 items / 81 deselected / 1291 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ...............                        [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_cluster_settings.py ..........           [ 15%]
tests/unit/steps/test_embedding_model.py ........................        [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_remote_embedding_model.py ........................ [ 22%]
.......                                                                  [ 23%]
tests/unit/steps/test_summary_model.py ................                  [ 24%]
tests/unit/test_asgi.py .......                                          [ 24%]
tests/unit/test_client_schemas.py ...................................... [ 27%]
........................................................................ [ 33%]
..........................                                               [ 35%]
tests/unit/test_client_service.py ..........                             [ 36%]
tests/unit/test_config.py .............................................. [ 39%]
........................................................................ [ 45%]
...........................................................              [ 49%]
tests/unit/test_context.py ..                                            [ 50%]
tests/unit/test_dependencies.py ............                             [ 51%]
tests/unit/test_document_dependencies.py .                               [ 51%]
tests/unit/test_document_schemas.py ...................................  [ 53%]
tests/unit/test_document_service.py ...................                  [ 55%]
tests/unit/test_documents_repository.py ................                 [ 56%]
tests/unit/test_domain_errors.py ..........                              [ 57%]
tests/unit/test_embedding_profiles.py .......................            [ 59%]
tests/unit/test_errors.py ...............                                [ 60%]
tests/unit/test_fake_repositories.py ............                        [ 61%]
tests/unit/test_health.py ....................                           [ 62%]
tests/unit/test_indices.py .........................                     [ 64%]
tests/unit/test_logging.py ...................                           [ 66%]
tests/unit/test_main.py ..........                                       [ 66%]
tests/unit/test_middleware.py ...............                            [ 68%]
tests/unit/test_ollama.py ........                                       [ 68%]
tests/unit/test_opensearch.py .....                                      [ 69%]
tests/unit/test_pipelines.py .........                                   [ 69%]
tests/unit/test_redaction.py ........................................... [ 73%]
........................................................................ [ 78%]
...................                                                      [ 80%]
tests/unit/test_repositories.py ........................................ [ 83%]
.............................                                            [ 85%]
tests/unit/test_rrf.py ........                                          [ 86%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 89%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1727      0    312      0   100%

54 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
================ 1291 passed, 81 deselected in 83.55s (0:01:23) ================

(exit 0)

```

## out-14-integration

`out-14-integration.txt`:

```
$ make format
docker compose run --rm tools ruff format
1 file reformatted, 133 files left unchanged

(exit 0)

$ make check
docker compose run --rm tools ruff check
RUF015 Prefer `next(summary.id for summary in found)` over single element slice
   --> tests/integration/test_bge_m3.py:151:12
    |
149 |         "electricity bill", 10, Settings(embedding_model="bge-m3").document_min_similarity
150 |     )
151 |     assert [summary.id for summary in found][0] == bill.id
    |            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
help: Replace with `next(summary.id for summary in found)`
    |
150 |     )
    -     assert [summary.id for summary in found][0] == bill.id
151 +     assert next(summary.id for summary in found) == bill.id
152 |
    |
note: This is an unsafe fix and may change runtime behavior

Found 1 error.
1 unsafe fix available with `--fix --unsafe-fixes`.

make: *** [Makefile:58: lint] Error 1

(exit 2)

$ docker compose -p nevis-test ps -a
NAME      IMAGE     COMMAND   SERVICE   CREATED   STATUS    PORTS

(exit 0)

$ time make test-integration
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Network nevis-test_embed  Creating
 Network nevis-test_embed  Created
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Started
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1375 items / 1291 deselected / 84 selected

tests/integration/test_bge_m3.py ...                                     [  3%]
tests/integration/test_client_mapping.py ...................             [ 26%]
tests/integration/test_clients.py ..                                     [ 28%]
tests/integration/test_documents.py ...                                  [ 32%]
tests/integration/test_documents_repository.py .......                   [ 40%]
tests/integration/test_embedding_model.py ..                             [ 42%]
tests/integration/test_health.py .                                       [ 44%]
tests/integration/test_indices.py ..........                             [ 55%]
tests/integration/test_pipelines.py ....                                 [ 60%]
tests/integration/test_radial_search.py .                                [ 61%]
tests/integration/test_repositories.py ............                      [ 76%]
tests/integration/test_search.py ..........                              [ 88%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py ..                               [ 92%]
tests/integration/test_summarizer.py ...                                 [ 96%]
tests/integration/test_summary_model.py ...                              [100%]

=============== 84 passed, 1291 deselected in 285.29s (0:04:45) ================
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_embed  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_llm  Removed
 Network nevis-test_search  Removed
 Network nevis-test_embed  Removed

real	5m38.794s
user	0m0.819s
sys	0m0.975s

(exit 0)

$ docker compose -p nevis-test ps -a
NAME      IMAGE     COMMAND   SERVICE   CREATED   STATUS    PORTS

(exit 0)

$ docker run --rm -v nevis-test-ollama-models:/m alpine ls /m/models/manifests/registry.ollama.ai/library
Unable to find image 'alpine:latest' locally
latest: Pulling from library/alpine
916b0eb93fde: Pulling fs layer
916b0eb93fde: Verifying Checksum
916b0eb93fde: Download complete
916b0eb93fde: Pull complete
Digest: sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
Status: Downloaded newer image for alpine:latest
all-minilm
bge-m3
qwen2.5

(exit 0)

```

## out-15-integration

`out-15-integration.txt`:

```
$ make format
docker compose run --rm tools ruff format
134 files left unchanged

(exit 0)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
134 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 134 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1375 items / 84 deselected / 1291 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ...............                        [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_cluster_settings.py ..........           [ 15%]
tests/unit/steps/test_embedding_model.py ........................        [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_remote_embedding_model.py ........................ [ 22%]
.......                                                                  [ 23%]
tests/unit/steps/test_summary_model.py ................                  [ 24%]
tests/unit/test_asgi.py .......                                          [ 24%]
tests/unit/test_client_schemas.py ...................................... [ 27%]
........................................................................ [ 33%]
..........................                                               [ 35%]
tests/unit/test_client_service.py ..........                             [ 36%]
tests/unit/test_config.py .............................................. [ 39%]
........................................................................ [ 45%]
...........................................................              [ 49%]
tests/unit/test_context.py ..                                            [ 50%]
tests/unit/test_dependencies.py ............                             [ 51%]
tests/unit/test_document_dependencies.py .                               [ 51%]
tests/unit/test_document_schemas.py ...................................  [ 53%]
tests/unit/test_document_service.py ...................                  [ 55%]
tests/unit/test_documents_repository.py ................                 [ 56%]
tests/unit/test_domain_errors.py ..........                              [ 57%]
tests/unit/test_embedding_profiles.py .......................            [ 59%]
tests/unit/test_errors.py ...............                                [ 60%]
tests/unit/test_fake_repositories.py ............                        [ 61%]
tests/unit/test_health.py ....................                           [ 62%]
tests/unit/test_indices.py .........................                     [ 64%]
tests/unit/test_logging.py ...................                           [ 66%]
tests/unit/test_main.py ..........                                       [ 66%]
tests/unit/test_middleware.py ...............                            [ 68%]
tests/unit/test_ollama.py ........                                       [ 68%]
tests/unit/test_opensearch.py .....                                      [ 69%]
tests/unit/test_pipelines.py .........                                   [ 69%]
tests/unit/test_redaction.py ........................................... [ 73%]
........................................................................ [ 78%]
...................                                                      [ 80%]
tests/unit/test_repositories.py ........................................ [ 83%]
.............................                                            [ 85%]
tests/unit/test_rrf.py ........                                          [ 86%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 89%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1727      0    312      0   100%

54 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
================ 1291 passed, 84 deselected in 81.00s (0:01:21) ================

(exit 0)

$ docker compose -p nevis-test ps -a
NAME      IMAGE     COMMAND   SERVICE   CREATED   STATUS    PORTS

(exit 0)

$ time make test-integration
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Network nevis-test_embed  Creating
 Network nevis-test_embed  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Starting
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1375 items / 1291 deselected / 84 selected

tests/integration/test_bge_m3.py ...                                     [  3%]
tests/integration/test_client_mapping.py ...................             [ 26%]
tests/integration/test_clients.py ..                                     [ 28%]
tests/integration/test_documents.py ...                                  [ 32%]
tests/integration/test_documents_repository.py .......                   [ 40%]
tests/integration/test_embedding_model.py ..                             [ 42%]
tests/integration/test_health.py .                                       [ 44%]
tests/integration/test_indices.py ..........                             [ 55%]
tests/integration/test_pipelines.py ....                                 [ 60%]
tests/integration/test_radial_search.py .                                [ 61%]
tests/integration/test_repositories.py ............                      [ 76%]
tests/integration/test_search.py ..........                              [ 88%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py ..                               [ 92%]
tests/integration/test_summarizer.py ...                                 [ 96%]
tests/integration/test_summary_model.py ...                              [100%]

=============== 84 passed, 1291 deselected in 180.05s (0:03:00) ================
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Network nevis-test_embed  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
 Network nevis-test_embed  Removed

real	3m36.905s
user	0m0.880s
sys	0m0.863s

(exit 0)

$ docker compose -p nevis-test ps -a
NAME      IMAGE     COMMAND   SERVICE   CREATED   STATUS    PORTS

(exit 0)

$ docker run --rm -v nevis-test-ollama-models:/m alpine ls /m/models/manifests/registry.ollama.ai/library
all-minilm
bge-m3
qwen2.5

(exit 0)

```

