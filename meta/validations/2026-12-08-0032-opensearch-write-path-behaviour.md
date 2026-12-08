---
date: "2026-12-08"
type: validation
ticket: "0032"
plan: meta/plans/2026-12-08-0032-opensearch-write-path-behaviour.md
---

# 0032: OpenSearch Write Path Behaviour — Validation

The dev stack (`nevis`) before and after the spike. Commands run in WSL
Ubuntu (`MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`), from the
scratch directory that holds the filters
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s32`).
Every script starts by sourcing `pre.sh`:

```bash
exec 2>&1
set -o pipefail
S=/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s32
REPO="/mnt/f/Nevis - Backend Home Assignment"
OS=http://127.0.0.1:9200
PY="docker run --rm --network nevis_search -v $S:/s:ro -w /s nevis-search-api:dev python"
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
cd "$REPO" && make up >/dev/null 2>&1 || { echo "make up failed"; exit 1; }
cd "$S"
MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d @models-query.json | python3 model_id.py huggingface/sentence-transformers/all-MiniLM-L6-v2)
```

`exec 2>&1` was added after the first Phase 3 run (see the notes): WSL
relays stdout and stderr separately, so a script's stderr overwrote parts
of its stdout in the output file. The Before script ran without it; it
prints nothing on stderr, so its output is complete.

Then `wait.sh`, the recorded wait for the model:

```bash
run 'for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s'
```

`run` prints the command as written, runs it in the same shell and prints
its exit code. The state commands are in `state.sh`, sourced by the Before
script (`p1.sh`: `pre.sh`, `wait.sh`, `state.sh`) and the After script
(`p7.sh`: `pre.sh`, `wait.sh`, the clean-up, `state.sh`):

```bash
run 'echo $MODEL'
run 'curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"'
run 'curl -s "$OS/_cluster/settings?flat_settings=true"'
run 'curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d @models-query.json | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"'
run 'curl -s "$OS/_cat/indices/client-emails-v1,clients-v1,documents-v1?v&h=index,uuid,health,docs.count,docs.deleted&s=index"'
run 'curl -s "$OS/_cat/aliases/client-emails,clients,documents?v&s=alias"'
run 'curl -s $OS/_ingest/pipeline | python3 -c "import json,sys; [print(k, v.get(\"version\"), [p[\"text_embedding\"][\"model_id\"] for p in v[\"processors\"] if \"text_embedding\" in p]) for k, v in json.load(sys.stdin).items()]"'
run 'curl -s $OS/_search/pipeline | python3 -c "import json,sys; [print(k, v.get(\"version\"), [p[\"neural_query_enricher\"][\"default_model_id\"] for p in v[\"request_processors\"] if \"neural_query_enricher\" in p]) for k, v in json.load(sys.stdin).items()]"'
run 'curl -s "$OS/_cat/indices/spike-*?v"'
run 'curl -s "$OS/_cat/aliases/spike-*?v"'
run 'cd "$REPO" && make ps; cd "$S"'
run '$PY -c "import opensearchpy; print(opensearchpy.__version__)"'
```

`models-query.json`:

```json
{"size": 100, "query": {"bool": {"must_not": {"exists": {"field": "chunk_number"}}}}, "_source": ["name", "model_state"]}
```

`model_id.py` (0022's, unchanged):

```python
import json, sys
name = sys.argv[1]
state = sys.argv[2] if len(sys.argv) > 2 else None
hits = json.load(sys.stdin)["hits"]["hits"]
print(" ".join(h["_id"] for h in hits if h["_source"]["name"] == name and (state is None or h["_source"]["model_state"] == state)))
```

`state.py`:

```python
import json, sys
try:
    print(json.load(sys.stdin).get("model_state"))
except ValueError:
    print("-")
```

The plugin's `top_queries-*` indices grow by themselves and are left out.

## Before

`p1.sh`, exit 0:

```
$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s
s1MdTKIBsNrceW0Dntz3 DEPLOYED

(exit 0)

$ echo $MODEL
s1MdTKIBsNrceW0Dntz3

(exit 0)

$ curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"
3.10.1

(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"action.auto_create_index":"-client-emails*,-clients*,-documents*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d @models-query.json | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
s1MdTKIBsNrceW0Dntz3 {'name': 'huggingface/sentence-transformers/all-MiniLM-L6-v2', 'model_state': 'DEPLOYED'}

(exit 0)

$ curl -s "$OS/_cat/indices/client-emails-v1,clients-v1,documents-v1?v&h=index,uuid,health,docs.count,docs.deleted&s=index"
index            uuid                   health docs.count docs.deleted
client-emails-v1 ej_rs-ejRc2W_ZGJnnb2qg green           0            0
clients-v1       1TNpA5_GRSCoF_ynLaUtHQ green           0            0
documents-v1     Ht1ylQUOQ2q8ks0q5_h2Kw green           0            0

(exit 0)

$ curl -s "$OS/_cat/aliases/client-emails,clients,documents?v&s=alias"
alias         index            filter routing.index routing.search is_write_index
client-emails client-emails-v1 -      -             -              -
clients       clients-v1       -      -             -              -
documents     documents-v1     -      -             -              -

(exit 0)

$ curl -s $OS/_ingest/pipeline | python3 -c "import json,sys; [print(k, v.get(\"version\"), [p[\"text_embedding\"][\"model_id\"] for p in v[\"processors\"] if \"text_embedding\" in p]) for k, v in json.load(sys.stdin).items()]"
documents-ingest 1 ['s1MdTKIBsNrceW0Dntz3']

(exit 0)

$ curl -s $OS/_search/pipeline | python3 -c "import json,sys; [print(k, v.get(\"version\"), [p[\"neural_query_enricher\"][\"default_model_id\"] for p in v[\"request_processors\"] if \"neural_query_enricher\" in p]) for k, v in json.load(sys.stdin).items()]"
documents-hybrid 1 ['s1MdTKIBsNrceW0Dntz3']

(exit 0)

$ curl -s "$OS/_cat/indices/spike-*?v"
health status index uuid pri rep docs.count docs.deleted store.size pri.store.size

(exit 0)

$ curl -s "$OS/_cat/aliases/spike-*?v"
alias index filter routing.index routing.search is_write_index

(exit 0)

$ cd "$REPO" && make ps; cd "$S"
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          51 seconds ago   Up 18 seconds (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       7 hours ago      Up 51 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   7 hours ago      Up 51 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp

(exit 0)

$ $PY -c "import opensearchpy; print(opensearchpy.__version__)"
(3, 2, 0)

(exit 0)
```

## Clean-up

`p7.sh`, exit 0. The spike made one index more than the plan
(`spike-documents-tokens-v1`, see the notes, question 5), so the delete
loop names it too. Indices go before the pipelines they name.

```
$ for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/models/$MODEL | python3 state.py); [ "$s" = DEPLOYED ] && break; sleep 1; done; echo $MODEL $s
s1MdTKIBsNrceW0Dntz3 DEPLOYED

(exit 0)

$ for n in client-emails clients documents documents-tokens; do curl -s -XDELETE $OS/spike-$n-v1; echo; done
{"acknowledged":true}
{"acknowledged":true}
{"acknowledged":true}
{"acknowledged":true}

(exit 0)

$ curl -s -XDELETE $OS/_search/pipeline/spike-documents-hybrid; echo; curl -s -XDELETE $OS/_ingest/pipeline/spike-documents-ingest
{"acknowledged":true}
{"acknowledged":true}
(exit 0)
```

## After

The rest of `p7.sh`:

```
$ echo $MODEL
s1MdTKIBsNrceW0Dntz3

(exit 0)

$ curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"
3.10.1

(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"action.auto_create_index":"-client-emails*,-clients*,-documents*,+*","plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d @models-query.json | python3 -c "import json,sys; [print(h[\"_id\"], h[\"_source\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]"
s1MdTKIBsNrceW0Dntz3 {'name': 'huggingface/sentence-transformers/all-MiniLM-L6-v2', 'model_state': 'DEPLOYED'}

(exit 0)

$ curl -s "$OS/_cat/indices/client-emails-v1,clients-v1,documents-v1?v&h=index,uuid,health,docs.count,docs.deleted&s=index"
index            uuid                   health docs.count docs.deleted
client-emails-v1 ej_rs-ejRc2W_ZGJnnb2qg green           0            0
clients-v1       1TNpA5_GRSCoF_ynLaUtHQ green           0            0
documents-v1     Ht1ylQUOQ2q8ks0q5_h2Kw green           0            0

(exit 0)

$ curl -s "$OS/_cat/aliases/client-emails,clients,documents?v&s=alias"
alias         index            filter routing.index routing.search is_write_index
client-emails client-emails-v1 -      -             -              -
clients       clients-v1       -      -             -              -
documents     documents-v1     -      -             -              -

(exit 0)

$ curl -s $OS/_ingest/pipeline | python3 -c "import json,sys; [print(k, v.get(\"version\"), [p[\"text_embedding\"][\"model_id\"] for p in v[\"processors\"] if \"text_embedding\" in p]) for k, v in json.load(sys.stdin).items()]"
documents-ingest 1 ['s1MdTKIBsNrceW0Dntz3']

(exit 0)

$ curl -s $OS/_search/pipeline | python3 -c "import json,sys; [print(k, v.get(\"version\"), [p[\"neural_query_enricher\"][\"default_model_id\"] for p in v[\"request_processors\"] if \"neural_query_enricher\" in p]) for k, v in json.load(sys.stdin).items()]"
documents-hybrid 1 ['s1MdTKIBsNrceW0Dntz3']

(exit 0)

$ curl -s "$OS/_cat/indices/spike-*?v"
health status index uuid pri rep docs.count docs.deleted store.size pri.store.size

(exit 0)

$ curl -s "$OS/_cat/aliases/spike-*?v"
alias index filter routing.index routing.search is_write_index

(exit 0)

$ cd "$REPO" && make ps; cd "$S"
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          51 seconds ago   Up 17 seconds (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       7 hours ago      Up 50 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   7 hours ago      Up 50 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp

(exit 0)

$ $PY -c "import opensearchpy; print(opensearchpy.__version__)"
(3, 2, 0)

(exit 0)
```

## Comparison

| Item | Before | After |
|---|---|---|
| `MODEL`, state | `s1MdTKIBsNrceW0Dntz3`, `DEPLOYED` | same |
| Version | 3.10.1 | same |
| Cluster settings | `auto_create_index` deny list, `only_run_on_ml_node: false` | same |
| Real indices (UUID, docs) | `ej_rs-…`, `1TNpA5…`, `Ht1ylQ…`, 0 each | same |
| Aliases | three, each on its `-v1` | same |
| Pipelines | `documents-ingest` 1, `documents-hybrid` 1, both with `MODEL` | same |
| `spike-*` indices and aliases | none | none |
| `make ps` | three services healthy | same |
| opensearch-py | `(3, 2, 0)` | same |

The After state matches the Before. The model was undeployed and deployed
again (question 4, part A) and OpenSearch restarted once (part B); neither
left a trace. The `api` container's "created" time differs because every
`make up` recreates it.
