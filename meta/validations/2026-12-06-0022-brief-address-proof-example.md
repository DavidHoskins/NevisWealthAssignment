---
date: "2026-12-06"
type: validation
ticket: "0022"
plan: meta/plans/2026-12-06-0022-brief-address-proof-example.md
---

# 0022: Brief's Address Proof Example — Validation

The dev stack (`nevis`) before and after the spike. Commands run in WSL
Ubuntu, from the scratch directory that holds the filters
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s22`).
Every script starts by sourcing `pre.sh`:

```bash
set -o pipefail
cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s22
OS=http://127.0.0.1:9200
OL=http://127.0.0.1:11434
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
```

`run` prints the command as written, runs it in the same shell (so `MODEL`
stays set) and prints its exit code. The state commands are in `state.sh`,
sourced by the Before and After scripts:

```bash
run 'MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 model_id.py huggingface/sentence-transformers/all-MiniLM-L6-v2 DEPLOYED); echo $MODEL'
run 'curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"'
run 'curl -s "$OS/_cluster/settings?flat_settings=true"'
run 'curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\",\"model_content_size_in_bytes\"]}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"'
run 'curl -s -XPOST $OS/_plugins/_ml/model_groups/_search -H "Content-Type: application/json" -d "{\"query\":{\"match_all\":{}}}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"][\"name\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"'
run 'curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"match_all\":{}}}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"][\"task_type\"], h[\"_source\"][\"state\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"'
run 'curl -s "$OS/_cat/indices/spike-*?v"'
run 'curl -s $OS/_ingest/pipeline'
run 'curl -s $OS/_search/pipeline'
run 'curl -s "$OS/_nodes?filter_path=nodes.*.search_pipelines" | python3 -c "import json,sys; n=list(json.load(sys.stdin)[\"nodes\"].values())[0][\"search_pipelines\"]; [print(k, sorted(p[\"type\"] for p in v)) for k, v in n.items()]"'
run 'curl -s $OL/api/tags | python3 -c "import json,sys; print([m[\"name\"] for m in json.load(sys.stdin)[\"models\"]])"'
run 'docker stats --no-stream --format "{{.Name}} {{.MemUsage}}"'
```

`model_id.py`, for the `MODEL` lookup:

```python
import json, sys
name = sys.argv[1]
state = sys.argv[2] if len(sys.argv) > 2 else None
hits = json.load(sys.stdin)["hits"]["hits"]
print(" ".join(h["_id"] for h in hits if h["_source"]["name"] == name and (state is None or h["_source"]["model_state"] == state)))
```

A pipeline lookup that finds nothing returns `{}`.

## Before

`p1.sh`: `source .../pre.sh` then `source ./state.sh`.

```
$ MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 model_id.py huggingface/sentence-transformers/all-MiniLM-L6-v2 DEPLOYED); echo $MODEL
s1MdTKIBsNrceW0Dntz3

(exit 0)

$ curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"
3.10.1

(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\",\"model_content_size_in_bytes\"]}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
s1MdTKIBsNrceW0Dntz3 {'name': 'huggingface/sentence-transformers/all-MiniLM-L6-v2', 'model_state': 'DEPLOYED', 'model_content_size_in_bytes': 91789778}

(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/model_groups/_search -H "Content-Type: application/json" -d "{\"query\":{\"match_all\":{}}}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"][\"name\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
r1MdTKIBsNrceW0DmNyY huggingface/sentence-transformers/all-MiniLM-L6-v2

(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"match_all\":{}}}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"][\"task_type\"], h[\"_source\"][\"state\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
sVMdTKIBsNrceW0DmtwI REGISTER_MODEL COMPLETED
tFMdTKIBsNrceW0D6tym DEPLOY_MODEL COMPLETED

(exit 0)

$ curl -s "$OS/_cat/indices/spike-*?v"
health status index uuid pri rep docs.count docs.deleted store.size pri.store.size

(exit 0)

$ curl -s $OS/_ingest/pipeline
{}
(exit 0)

$ curl -s $OS/_search/pipeline
{}
(exit 0)

$ curl -s "$OS/_nodes?filter_path=nodes.*.search_pipelines" | python3 -c "import json,sys; n=list(json.load(sys.stdin)[\"nodes\"].values())[0][\"search_pipelines\"]; [print(k, sorted(p[\"type\"] for p in v)) for k, v in n.items()]"
phase_results_processors ['normalization-processor', 'score-ranker-processor']
request_processors ['acl_routing_search', 'agentic_query_translator', 'filter_query', 'hierarchical_routing_search', 'ml_inference', 'neural_query_enricher', 'neural_sparse_two_phase_processor', 'oversample', 'question_rewrite', 'script', 'temporal_routing_search']
response_processors ['agentic_context', 'collapse', 'hybrid_score_explanation', 'ml_inference', 'rename_field', 'rerank', 'retrieval_augmented_generation', 'sort', 'split', 'truncate_hits']

(exit 0)

$ curl -s $OL/api/tags | python3 -c "import json,sys; print([m[\"name\"] for m in json.load(sys.stdin)[\"models\"]])"
['qwen2.5:1.5b']

(exit 0)

$ docker stats --no-stream --format "{{.Name}} {{.MemUsage}}"
nevis-api-1 39.82MiB / 15.46GiB
nevis-ollama-1 251.1MiB / 15.46GiB
nevis-opensearch-1 3.236GiB / 15.46GiB

(exit 0)
```

## After

The spike's resources deleted (`p6a.sh`): indices first, since they name
the pipelines, then the search and ingest pipelines, then the cross-encoder
undeployed (the two embedding models were undeployed in Phase 4) and all
three spike models deleted. The model group and task lists at the end of
`p6a.sh` give the IDs left to delete.

```
$ curl -s -XDELETE "$OS/spike-*"
{"acknowledged":true}
(exit 0)

$ curl -s "$OS/_cat/indices/spike-*?v"
health status index uuid pri rep docs.count docs.deleted store.size pri.store.size

(exit 0)

$ curl -s -XDELETE $OS/_search/pipeline/spike-documents-hybrid
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_search/pipeline/spike-c2a-hybrid
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_search/pipeline/spike-c2b-hybrid
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_search/pipeline/spike-c3-rerank
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_ingest/pipeline/spike-documents-ingest
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_ingest/pipeline/spike-c1-ingest
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_ingest/pipeline/spike-c2a-ingest
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_ingest/pipeline/spike-c2b-ingest
{"acknowledged":true}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/yFMpTaIBsNrceW0DhNxg/_undeploy
{"cR47DiLnRu6Yo-9IYlpdIQ":{"stats":{"yFMpTaIBsNrceW0DhNxg":"undeployed"}}}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/models/vlMmTaIBsNrceW0D0Nyo
{"_index":".plugins-ml-model","_id":"vlMmTaIBsNrceW0D0Nyo","_version":6,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":93,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/models/w1MnTaIBsNrceW0Dkty_
{"_index":".plugins-ml-model","_id":"w1MnTaIBsNrceW0Dkty_","_version":6,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":104,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/models/yFMpTaIBsNrceW0DhNxg
{"_index":".plugins-ml-model","_id":"yFMpTaIBsNrceW0DhNxg","_version":6,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":149,"_primary_term":1}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/model_groups/_search -H "Content-Type: application/json" -d "{\"query\":{\"match_all\":{}}}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"][\"name\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
r1MdTKIBsNrceW0DmNyY huggingface/sentence-transformers/all-MiniLM-L6-v2
vFMmTaIBsNrceW0DzdwO huggingface/sentence-transformers/multi-qa-MiniLM-L6-cos-v1
wVMnTaIBsNrceW0DkNx0 huggingface/sentence-transformers/all-mpnet-base-v2
xlMpTaIBsNrceW0DgtxR huggingface/cross-encoders/ms-marco-MiniLM-L-6-v2

(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"match_all\":{}}}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"][\"task_type\"], h[\"_source\"][\"state\"], h[\"_source\"].get(\"model_id\")) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
sVMdTKIBsNrceW0DmtwI REGISTER_MODEL COMPLETED s1MdTKIBsNrceW0Dntz3
tFMdTKIBsNrceW0D6tym DEPLOY_MODEL COMPLETED s1MdTKIBsNrceW0Dntz3
vVMmTaIBsNrceW0DzdxJ REGISTER_MODEL COMPLETED vlMmTaIBsNrceW0D0Nyo
v1MnTaIBsNrceW0DHtwE DEPLOY_MODEL COMPLETED vlMmTaIBsNrceW0D0Nyo
wlMnTaIBsNrceW0DkNyt REGISTER_MODEL COMPLETED w1MnTaIBsNrceW0Dkty_
xFMoTaIBsNrceW0D5Nzd DEPLOY_MODEL COMPLETED w1MnTaIBsNrceW0Dkty_
x1MpTaIBsNrceW0DgtyH REGISTER_MODEL COMPLETED yFMpTaIBsNrceW0DhNxg
yVMpTaIBsNrceW0D59xg DEPLOY_MODEL COMPLETED yFMpTaIBsNrceW0DhNxg

(exit 0)
```

Then (`p6b.sh`) the three model groups and six ML tasks the spike created,
and `state.sh` again.

```
$ curl -s -XDELETE $OS/_plugins/_ml/model_groups/vFMmTaIBsNrceW0DzdwO
{"_index":".plugins-ml-model-group","_id":"vFMmTaIBsNrceW0DzdwO","_version":3,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":8,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/model_groups/wVMnTaIBsNrceW0DkNx0
{"_index":".plugins-ml-model-group","_id":"wVMnTaIBsNrceW0DkNx0","_version":3,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":9,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/model_groups/xlMpTaIBsNrceW0DgtxR
{"_index":".plugins-ml-model-group","_id":"xlMpTaIBsNrceW0DgtxR","_version":3,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":10,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/tasks/vVMmTaIBsNrceW0DzdxJ
{"_index":".plugins-ml-task","_id":"vVMmTaIBsNrceW0DzdxJ","_version":4,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":24,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/tasks/v1MnTaIBsNrceW0DHtwE
{"_index":".plugins-ml-task","_id":"v1MnTaIBsNrceW0DHtwE","_version":4,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":25,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/tasks/wlMnTaIBsNrceW0DkNyt
{"_index":".plugins-ml-task","_id":"wlMnTaIBsNrceW0DkNyt","_version":4,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":26,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/tasks/xFMoTaIBsNrceW0D5Nzd
{"_index":".plugins-ml-task","_id":"xFMoTaIBsNrceW0D5Nzd","_version":4,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":27,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/tasks/x1MpTaIBsNrceW0DgtyH
{"_index":".plugins-ml-task","_id":"x1MpTaIBsNrceW0DgtyH","_version":4,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":28,"_primary_term":1}
(exit 0)

$ curl -s -XDELETE $OS/_plugins/_ml/tasks/yVMpTaIBsNrceW0D59xg
{"_index":".plugins-ml-task","_id":"yVMpTaIBsNrceW0D59xg","_version":4,"result":"deleted","forced_refresh":true,"_shards":{"total":1,"successful":1,"failed":0},"_seq_no":29,"_primary_term":1}
(exit 0)

$ MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 model_id.py huggingface/sentence-transformers/all-MiniLM-L6-v2 DEPLOYED); echo $MODEL
s1MdTKIBsNrceW0Dntz3

(exit 0)

$ curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"
3.10.1

(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\",\"model_content_size_in_bytes\"]}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
s1MdTKIBsNrceW0Dntz3 {'name': 'huggingface/sentence-transformers/all-MiniLM-L6-v2', 'model_state': 'DEPLOYED', 'model_content_size_in_bytes': 91789778}

(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/model_groups/_search -H "Content-Type: application/json" -d "{\"query\":{\"match_all\":{}}}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"][\"name\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
r1MdTKIBsNrceW0DmNyY huggingface/sentence-transformers/all-MiniLM-L6-v2

(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/tasks/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"match_all\":{}}}" | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"][\"task_type\"], h[\"_source\"][\"state\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
sVMdTKIBsNrceW0DmtwI REGISTER_MODEL COMPLETED
tFMdTKIBsNrceW0D6tym DEPLOY_MODEL COMPLETED

(exit 0)

$ curl -s "$OS/_cat/indices/spike-*?v"
health status index uuid pri rep docs.count docs.deleted store.size pri.store.size

(exit 0)

$ curl -s $OS/_ingest/pipeline
{}
(exit 0)

$ curl -s $OS/_search/pipeline
{}
(exit 0)

$ curl -s "$OS/_nodes?filter_path=nodes.*.search_pipelines" | python3 -c "import json,sys; n=list(json.load(sys.stdin)[\"nodes\"].values())[0][\"search_pipelines\"]; [print(k, sorted(p[\"type\"] for p in v)) for k, v in n.items()]"
phase_results_processors ['normalization-processor', 'score-ranker-processor']
request_processors ['acl_routing_search', 'agentic_query_translator', 'filter_query', 'hierarchical_routing_search', 'ml_inference', 'neural_query_enricher', 'neural_sparse_two_phase_processor', 'oversample', 'question_rewrite', 'script', 'temporal_routing_search']
response_processors ['agentic_context', 'collapse', 'hybrid_score_explanation', 'ml_inference', 'rename_field', 'rerank', 'retrieval_augmented_generation', 'sort', 'split', 'truncate_hits']

(exit 0)

$ curl -s $OL/api/tags | python3 -c "import json,sys; print([m[\"name\"] for m in json.load(sys.stdin)[\"models\"]])"
['qwen2.5:1.5b']

(exit 0)

$ docker stats --no-stream --format "{{.Name}} {{.MemUsage}}"
nevis-api-1 39.82MiB / 15.46GiB
nevis-ollama-1 261.1MiB / 15.46GiB
nevis-opensearch-1 4.842GiB / 15.46GiB

(exit 0)
```

The state matches Before: the same `MODEL` (`s1MdTKIBsNrceW0Dntz3`), the
only model and `DEPLOYED`; the same model group and two tasks; no `spike-*`
index; `{}` for both pipeline lists; the same cluster settings, version,
processors and Ollama model.

`docker stats` differs: OpenSearch is at 4.842 GiB against 3.236 GiB
before. It did not give back the memory the spike's models and indices
took, after undeploying and deleting them (notes, section 5). Ollama is back
to 261.1 MiB, with no model loaded.

## Phase 8 checks

After the edits for the user's choice (none now; query expansion as ticket
0023). Run from the repo root (`/mnt/f/Nevis - Backend Home Assignment`) with
the same `run` helper. `grep` exits 1 when it finds nothing, the expected
result for the second and third commands. The candidate-specific grep
doesn't apply to "none". `git status` ran before this section and the plan's
ticks were added, so it lists the design, the two ADRs and the new ticket
only.

```
$ grep -n "0022" meta/research/2026-12-01-search-api-architecture.md
49:    the fixes tried in 0022 made it (open question 2, 8.7).
576:  "address proof" and 0.226 for the unrelated "NevisWealth". 0022 tried
581:  `meta/notes/2026-12-06-0022-brief-address-proof-example.md`).
587:**Tried in 0022, not taken: D, re-rank with a cross-encoder.** A `rerank`
600:Notes in `meta/notes/2026-12-06-0022-brief-address-proof-example.md`.
1122:    tested, since no set-up tried in 0022 passes it (8.7)
1390:  the fixes tried in 0022 did either. LLM query expansion is the next
1392:  `meta/notes/2026-12-06-0022-brief-address-proof-example.md`.
1427:| 2 | Is MiniLM good enough for the brief's "address proof" → "utility bill" example, and what's the right `SEARCH_DOCUMENT_MIN_SIMILARITY`? | The threshold: the evaluation set and calibration report (7.4); 0.35 until then. The example: **not met (0022).** "address proof" gives the bill a cosine of 0.093 and "NevisWealth" 0.226 (0012). None of the fixes tried in 0022 (the summary embedded with the chunks, two other embedding models, a cross-encoder re-rank) separated them, so no fix was chosen (8.7). LLM query expansion is spiked in 0023, with document search. Notes in `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md` and `meta/notes/2026-12-06-0022-brief-address-proof-example.md` |

(exit 0)

$ grep -n "is reviewing this\|depends on 0022" meta/research/2026-12-01-search-api-architecture.md meta/decisions/*.md

(exit 1)

$ grep -n "A and B use the same variable\|threshold filter probably still in the API" meta/research/2026-12-01-search-api-architecture.md

(exit 1)

$ grep -n "0023" meta/research/2026-12-01-search-api-architecture.md meta/decisions/*.md
meta/research/2026-12-01-search-api-architecture.md:1391:  candidate (0023, with document search). Notes in
meta/research/2026-12-01-search-api-architecture.md:1427:| 2 | Is MiniLM good enough for the brief's "address proof" → "utility bill" example, and what's the right `SEARCH_DOCUMENT_MIN_SIMILARITY`? | The threshold: the evaluation set and calibration report (7.4); 0.35 until then. The example: **not met (0022).** "address proof" gives the bill a cosine of 0.093 and "NevisWealth" 0.226 (0012). None of the fixes tried in 0022 (the summary embedded with the chunks, two other embedding models, a cross-encoder re-rank) separated them, so no fix was chosen (8.7). LLM query expansion is spiked in 0023, with document search. Notes in `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md` and `meta/notes/2026-12-06-0022-brief-address-proof-example.md` |
meta/decisions/ADR-0003-hybrid-search-strategy.md:103:- Each kind of data is searched in the way that suits it. "NevisWealth" is handled by design; "address proof" isn't: MiniLM doesn't link it to a utility bill, and none of the fixes tried in 0022 did (open question 2; query expansion in 0023)

(exit 0)

$ make check 2>&1 | tail -15
collected 7 items / 2 deselected / 5 selected

tests/component/test_app.py ...                                          [ 60%]
tests/unit/test_main.py ..                                               [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL       4      0      0      0   100%

2 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
======================= 5 passed, 2 deselected in 2.74s ========================

(exit 0)

$ git status --porcelain
 M meta/decisions/ADR-0003-hybrid-search-strategy.md
 M meta/decisions/ADR-0004-local-embedding-model.md
 M meta/research/2026-12-01-search-api-architecture.md
?? meta/tickets/0023-query-expansion-for-document-search.md

(exit 0)
```
