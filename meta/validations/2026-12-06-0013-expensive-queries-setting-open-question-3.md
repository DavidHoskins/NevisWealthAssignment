---
date: "2026-12-06"
type: validation
ticket: "0013"
plan: meta/plans/2026-12-06-0013-expensive-queries-setting-open-question-3.md
---

# 0013: Expensive Queries Setting (Open Question 3) — Validation

The dev stack (`nevis`) before and after the spike. Commands run in WSL
Ubuntu, from the scratch directory that holds the filters
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s13`),
each script starting with:

```bash
set -o pipefail
cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s13
OS=http://127.0.0.1:9200
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
```

`run` prints the command as written, runs it in the same shell (so `MODEL`
stays set) and prints its exit code. The two filters, shown in full:

`models.py`, for the `MODEL` lookup:

```python
import json, sys
name = "huggingface/sentence-transformers/all-MiniLM-L6-v2"
hits = json.load(sys.stdin)["hits"]["hits"]
print(" ".join(h["_id"] for h in hits if h["_source"]["name"] == name and h["_source"]["model_state"] == "DEPLOYED"))
```

`hits.py`, for the `_search` calls in the After script:

```python
import json, sys
d = json.load(sys.stdin)
if "error" in d:
    causes = [{"type": c["type"], "reason": c["reason"]} for c in d["error"].get("root_cause", [])]
    print("ERROR", d.get("status"), json.dumps(causes))
    sys.exit(0)
print("total", d["hits"]["total"]["value"], "shards_failed", d["_shards"]["failed"])
for h in d["hits"]["hits"]:
    s = h["_source"]
    print(h["_id"], "|", s.get("email") or s.get("title"), "|", h["_score"], "|", ",".join(h.get("matched_queries", [])))
```

A pipeline lookup that finds nothing returns `{}`.

## Before

```
$ MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 models.py); echo $MODEL
s1MdTKIBsNrceW0Dntz3

(exit 0)

$ curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"
3.10.1

(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true&include_defaults=true" | python3 -c "import json,sys; d=json.load(sys.stdin); [print(k, s.get(\"search.allow_expensive_queries\")) for k, s in d.items()]"
persistent None
transient None
defaults true

(exit 0)

$ curl -s $OS/_plugins/_ml/models/$MODEL | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"name\"], d[\"model_state\"], d[\"model_config\"][\"embedding_dimension\"])"
huggingface/sentence-transformers/all-MiniLM-L6-v2 DEPLOYED 384

(exit 0)

$ curl -s "$OS/_cat/indices/spike-*?v"
health status index uuid pri rep docs.count docs.deleted store.size pri.store.size

(exit 0)

$ curl -s $OS/_ingest/pipeline/spike-documents-ingest
{}
(exit 0)

$ curl -s $OS/_search/pipeline/spike-documents-hybrid
{}
(exit 0)

```

## After

The setting restored first (set to `null`, so it's unset again), then the
spike's resources deleted, the documents index before the pipelines it
names, then the eight Before commands. The three `_search` calls between
the restore and the deletes go beyond the plan; they are explained in the
notes (`meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md`,
section 2). The state matches Before.

```
$ curl -s -XPUT $OS/_cluster/settings -H "Content-Type: application/json" -d "{\"persistent\": {\"search.allow_expensive_queries\": null}}"
{"acknowledged":true,"persistent":{},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-nested-neural.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 0.7893356 | 

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-neural-direct-k.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-hybrid-neural-direct.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XDELETE $OS/spike-clients
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/spike-documents
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_search/pipeline/spike-documents-hybrid
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_ingest/pipeline/spike-documents-ingest
{"acknowledged":true}
(exit 0)

$ MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 models.py); echo $MODEL
s1MdTKIBsNrceW0Dntz3

(exit 0)

$ curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"
3.10.1

(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true&include_defaults=true" | python3 -c "import json,sys; d=json.load(sys.stdin); [print(k, s.get(\"search.allow_expensive_queries\")) for k, s in d.items()]"
persistent None
transient None
defaults true

(exit 0)

$ curl -s $OS/_plugins/_ml/models/$MODEL | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"name\"], d[\"model_state\"], d[\"model_config\"][\"embedding_dimension\"])"
huggingface/sentence-transformers/all-MiniLM-L6-v2 DEPLOYED 384

(exit 0)

$ curl -s "$OS/_cat/indices/spike-*?v"
health status index uuid pri rep docs.count docs.deleted store.size pri.store.size

(exit 0)

$ curl -s $OS/_ingest/pipeline/spike-documents-ingest
{}
(exit 0)

$ curl -s $OS/_search/pipeline/spike-documents-hybrid
{}
(exit 0)

```
