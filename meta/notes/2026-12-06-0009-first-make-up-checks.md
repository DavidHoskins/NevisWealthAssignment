---
date: "2026-12-06"
type: note
ticket: "0009"
plan: meta/plans/2026-12-06-0009-first-make-up-checks.md
---

# 0009: First Make Up Checks

## Summary

1. **MiniLM:** `huggingface/sentence-transformers/all-MiniLM-L6-v2` is in
   the pretrained list at `1.0.1` and `1.0.2`. Version `1.0.2`
   (`TORCH_SCRIPT`) registers and deploys in OpenSearch 3.10.1 and returns
   384-dim vectors. No change to the native memory threshold was needed.
2. **qwen2.5:1.5b:** Ollama 0.40.19 pulls it under that name (986 MB).
3. **`vm.max_map_count`:** no host change needed. WSL Ubuntu has 1048576
   (from Ubuntu's `/etc/sysctl.d/10-map-count.conf`), above OpenSearch's
   262144, and OpenSearch starts healthy with no warnings.

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
against the dev stack (`nevis`). Long outputs are filtered; the filter is
shown in the command. `OS=http://127.0.0.1:9200`. `wait_task <id>` polls
`GET $OS/_plugins/_ml/tasks/<id>` every 5 s until `state` is `COMPLETED` or
`FAILED`, for at most 300 s.

## 1. MiniLM in ML Commons

The name is correct. Registering needs a version and a format as well as the
name, so the design gets `EMBEDDING_MODEL_VERSION=1.0.2`. The model's
`model_version` in ML Commons is `1`: its own counter in the model group,
not the pretrained version.

```
$ curl -s https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json | python3 -c '<print the all-MiniLM-L6-v2 entry>'
{
 "name": "huggingface/sentence-transformers/all-MiniLM-L6-v2",
 "version": [
  "1.0.1",
  "1.0.2"
 ],
 "format": [
  "torch_script",
  "onnx"
 ],
 "description": "This is a sentence-transformers model: It maps sentences & paragraphs to a 384 dimensional dense vector space and can be used for tasks like clustering or semantic search."
}
(exit 0)

$ curl -s -XPUT $OS/_cluster/settings -H 'Content-Type: application/json' -d '{"persistent":{"plugins.ml_commons.only_run_on_ml_node":false}}'
{"acknowledged":true,"persistent":{"plugins":{"ml_commons":{"only_run_on_ml_node":"false"}}},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/_register -H 'Content-Type: application/json' -d '{"name":"huggingface/sentence-transformers/all-MiniLM-L6-v2","version":"1.0.2","model_format":"TORCH_SCRIPT"}'
{"task_id":"sVMdTKIBsNrceW0DmtwI","status":"CREATED"}
(exit 0)

$ wait_task sVMdTKIBsNrceW0DmtwI
{"model_id":"s1MdTKIBsNrceW0Dntz3","task_type":"REGISTER_MODEL","function_name":"TEXT_EMBEDDING","state":"COMPLETED","worker_node":["cR47DiLnRu6Yo-9IYlpdIQ"],"create_time":1796573337816,"last_update_time":1796573357454,"is_async":true}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/s1MdTKIBsNrceW0Dntz3/_deploy
{"task_id":"tFMdTKIBsNrceW0D6tym","task_type":"DEPLOY_MODEL","status":"CREATED"}
(exit 0)

$ wait_task tFMdTKIBsNrceW0D6tym
{"model_id":"s1MdTKIBsNrceW0Dntz3","task_type":"DEPLOY_MODEL","function_name":"TEXT_EMBEDDING","state":"COMPLETED","worker_node":["cR47DiLnRu6Yo-9IYlpdIQ"],"create_time":1796573358754,"last_update_time":1796573376467,"is_async":true}
(exit 0)

$ curl -s $OS/_plugins/_ml/models/s1MdTKIBsNrceW0Dntz3 | python3 -c '<print name, model_version, model_state, embedding_dimension>'
huggingface/sentence-transformers/all-MiniLM-L6-v2 1 DEPLOYED 384
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/_predict/text_embedding/s1MdTKIBsNrceW0Dntz3 -H 'Content-Type: application/json' -d '{"text_docs":["proof of address"],"return_number":true,"target_response":["sentence_embedding"]}' | python3 -c '<print name, shape, length of data>'
sentence_embedding [384] 384
(exit 0)
```

Register took about 20 s and deploy about 18 s.

## 2. qwen2.5:1.5b in Ollama

The name is correct.

```
$ docker compose exec ollama ollama --version
ollama version is 0.40.19
(exit 0)

$ docker compose exec -T ollama ollama pull qwen2.5:1.5b 2>&1 | tail -3
verifying sha256 digest
writing manifest
success
(exit 0)

$ docker compose exec ollama ollama list
NAME            ID              SIZE      MODIFIED
qwen2.5:1.5b    65ec06548149    986 MB    1 second ago
(exit 0)
```

## 3. `vm.max_map_count` on WSL2

No change needed. The value comes from Ubuntu, not WSL, so any Ubuntu host
has it. The `(exit 1)` on the last command is `grep -c` finding no matches.

```
$ cat /proc/sys/vm/max_map_count
1048576
(exit 0)

$ grep -rs max_map_count /etc/sysctl.conf /etc/sysctl.d /usr/lib/sysctl.d
/etc/sysctl.d/10-map-count.conf:vm.max_map_count=1048576
(exit 0)

$ docker compose exec opensearch cat /proc/sys/vm/max_map_count
1048576
(exit 0)

$ docker compose ps opensearch
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED             STATUS                       PORTS
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   About an hour ago   Up About an hour (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)

$ docker compose logs opensearch | grep -icE 'max_map_count|bootstrap check'
0
(exit 1)
```

## Left in the dev stack

The `only_run_on_ml_node=false` cluster setting, MiniLM `1.0.2` registered
and deployed (`s1MdTKIBsNrceW0Dntz3`), and `qwen2.5:1.5b` in the
`nevis_ollama-models` volume. `make clean` removes all of it.
