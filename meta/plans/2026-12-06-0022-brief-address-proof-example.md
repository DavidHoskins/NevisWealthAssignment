---
date: "2026-12-06T20:37:33+00:00"
type: plan
skill: create-plan
ticket: "0022"
status: approved
---

# 0022: Brief's Address Proof Example Implementation Plan

## Overview

Try the ticket's three candidates by hand on the dev stack. The goal: "address
proof" finds the utility bill, while "NevisWealth" returns no documents
(design 4.4).

1. **Candidate 1:** embed the LLM `summary` with the chunks, at the 0.35
   threshold.
2. **Candidate 2:** a different pretrained embedding model, with its own
   threshold. Two models are tried: 2a `multi-qa-MiniLM-L6-cos-v1` and 2b
   `all-mpnet-base-v2`.
3. **Candidate 3 (option D):** a cross-encoder `rerank` in the search
   pipeline. The radial cut is replaced by top `k`, and the absolute check
   moves to the re-rank score.

Each candidate is measured the same way, against the same five documents
and ten queries:

- **Raw scores** for every query and document pair. 0012's pairs (the bill
  and the garden notes, against "address proof", "NevisWealth" and 0012's
  controls) are the **judged** pairs, and any threshold is set from them.
  Three new documents and five new queries give **held-out** pairs, labelled
  in this plan before anything is measured. They show whether a threshold
  tuned on the judged pairs holds up elsewhere (0012 review 2, finding 6).
- **The brief's example:** the real query, through the real pipelines.
- **Cost:** memory against the 6 GB budget, ingest time and search latency.

The notes compare the candidates and end with a recommendation. Then the
agent stops with `QUESTIONS:`, because the ticket reserves the choice for
the user. The design and ADR edits for the chosen candidate are planned per
candidate in the last phase, which runs after the user chooses. Everything
the spike creates is deleted, and MiniLM stays deployed.

This is a spike: no app code and no tests. Under CLAUDE.md rule 3, **no
phase is tested first**; every phase is checked by commands. The dev stack's
before and after state goes in `meta/validations/`, and the findings, with
their commands and output, in `meta/notes/`. The tickets that build the
chosen candidate cover it with tests.

## Current State Analysis

Checked in WSL Ubuntu on 2026-12-06, while planning:

- The dev stack (`nevis`) is up: `opensearch` 3.10.1 and `ollama` healthy,
  `api` running.
- Cluster settings: only `plugins.ml_commons.only_run_on_ml_node: "false"`
  (persistent). ML Commons defaults: `max_model_on_node` 10,
  `native_memory_threshold` 90, `jvm_heap_memory_threshold` 85.
- MiniLM (`huggingface/sentence-transformers/all-MiniLM-L6-v2`) is
  `DEPLOYED` as `s1MdTKIBsNrceW0Dntz3`, 384 dimensions, `TORCH_SCRIPT`,
  91,789,778 bytes. There is one model group (`r1MdTKIBsNrceW0DmNyY`) and
  two ML tasks, its register and deploy, both `COMPLETED`.
- No ingest or search pipelines (`{}` for both), no `spike-*` index.
- Ollama has `qwen2.5:1.5b`, reachable from WSL at `127.0.0.1:11434`.
- `docker stats`: `opensearch` 3.23 GiB, `ollama` 250 MiB (no model
  loaded), `api` 40 MiB. The containers have no memory limit (the WSL VM has
  15.8 GB), so the 6 GB budget (1.5) is checked by measuring.
- **OpenSearch's pretrained list**
  (`https://artifacts.opensearch.org/models/ml-models/model_listing/pre_trained_models.json`):
  - Dense embedding models: `all-distilroberta-v1` (768),
    `all-MiniLM-L12-v2` (384), `all-MiniLM-L6-v2` (384),
    `all-mpnet-base-v2` (768), `msmarco-distilbert-base-tas-b` (768, dot
    product), `multi-qa-MiniLM-L6-cos-v1` (384),
    `multi-qa-mpnet-base-dot-v1` (768, dot product),
    `paraphrase-MiniLM-L3-v2` (384),
    `paraphrase-multilingual-MiniLM-L12-v2` (384),
    `paraphrase-mpnet-base-v2` (768),
    `distiluse-base-multilingual-cased-v1` (512).
  - Cross-encoders: `huggingface/cross-encoders/ms-marco-MiniLM-L-6-v2`
    and `ms-marco-MiniLM-L-12-v2`, both at `1.0.2`, `torch_script` and
    `onnx`.
  - Also neural sparse models and a semantic highlighter. None of the
    ticket's candidates uses them.
- **Search pipeline processors on the node:**
  - phase results: `normalization-processor`, `score-ranker-processor`
  - response: `rerank`, `truncate_hits`, `sort`, `collapse`, `split`,
    `rename_field`, `ml_inference`, `hybrid_score_explanation`,
    `retrieval_augmented_generation`, `agentic_context`

  **None of the response processors drops hits below a score.**
  `truncate_hits` cuts by count. So with candidate 3, the absolute check on
  the re-rank score would have to sit in the API, like fallback B (4.4).

### Key Discoveries:

- **Candidate 2's models.**
  - 2a `multi-qa-MiniLM-L6-cos-v1`: the same size and dimension as MiniLM
    (384), trained on question and passage pairs. That is the task here: a
    short query against a document. The mapping wouldn't change.
  - 2b `all-mpnet-base-v2`: 768 dimensions. ADR-0004 names it as the next
    model to try, and it is the strongest general model on the list.
  - Not tried: `msmarco-distilbert-base-tas-b` and
    `multi-qa-mpnet-base-dot-v1`. ADR-0004 also names tas-b, but both are
    trained for dot product, so their scores have no fixed range. The
    design's threshold is a cosine value (4.4, 6.7).
- **Candidate 3's model:** `ms-marco-MiniLM-L-6-v2`, the one design 4.4
  names and the smaller of the two. L-12 isn't tried.
- **D's ordering problem** (ticket): the radial cut runs in the query phase,
  and `rerank` runs later, as a response processor. At 0.35 the bill
  (cosine 0.093) is cut before it is re-ranked. So D uses top `k` on the
  neural sub-query. One control query keeps `min_score` 0.675 to show the
  problem.
- **The rerank processor reads `_source`** (`document_fields`). The API
  leaves `content` out of search results (4.6), so the spike also runs one
  query with `content` excluded from `_source` to see what the processor
  does then.
- **The cross-encoder reads at most 512 tokens.** For a long document it
  only sees the start of `content`, and the rest is dropped without notice
  (against ADR-0008). The spike documents are all short, so this isn't
  measured; the notes list it as a cost of D.
- **Candidate 1's summary is generated with Ollama `qwen2.5:1.5b`**, with
  the 3.3 system prompt and options. The candidate stands or falls on what
  the real summariser writes. A hand-written summary that says "proof of
  address" would assume the answer.
  - A hand-written bill summary is also measured, separately, as an upper
    bound: it shows whether a summary that names the use would be enough.
  - Under 3.3's "Use only facts stated in the text", qwen may not name the
    use. The upper bound then shows whether changing the prompt is worth
    raising with the user. That change isn't made here.
  - The summary isn't searched lexically (`index: false`, 2.2), so neither
    summary changes the lexical side.
- **The held-out pairs must not match lexically by accident.** Phase 2 runs
  the `multi_match` sub-query alone for every query. Only "electricity
  bill" may match: it matches the bill's title, as in 0012, and it is only
  used for raw scores. If any other query matches, the document's wording
  changes, not the query, and the check runs again.
- **The 0012 and 0013 recording lessons apply:**
  - Every command is recorded as it ran, by a `run` helper, under
    `pipefail`, with its `(exit N)`.
  - Every request body is real JSON, either in a named file shown in full
    or built by `body.py`, which is shown in full.
  - Every filter is shown in full.
  - `spike-` names only; everything is deleted at the end. No cluster
    setting is changed, so nothing needs restoring.
  - The ingest script uses `'\n\n'` as a JSON escape, which is a real
    newline in Painless, not `'\\n\\n'` (0013 notes, section 1).
  - The chunk vectors stay `nested`, as 0013 showed is needed.
- **Thresholds and margins.**
  - Lucene scores are `(1 + cos) / 2`, so a cosine is `2 × score − 1`.
  - Candidate 1 uses 0.35 (ticket assumption).
  - Candidates 2 and 3 put their threshold at the midpoint between the
    lowest judged relevant score and the highest judged irrelevant score.
  - A threshold must be clear of every judged pair by a margin: at least
    0.05 cosine for candidates 1 and 2. For candidate 3, at least 1.0 if the
    cross-encoder returns unbounded logits, or 0.05 if it returns scores
    from 0 to 1.
  - Without the margin, a threshold can always be squeezed between two
    pairs, so the brief's example "passes" by construction (0012 review 2,
    finding 6). The held-out pairs are then scored at that same threshold,
    and nothing is retuned.

## Desired End State

- `meta/notes/2026-12-06-0022-brief-address-proof-example.md` holds:
  - for each candidate, the commands and outputs, the raw score matrix, the
    judged gap and margin, the held-out results, and the 4.3 query for
    "address proof" and for "NevisWealth"
  - each candidate's memory, ingest time and search latency
  - each candidate's effect on the design and ADRs
  - a comparison table and a recommendation
  - every body file and filter, in full
- `meta/validations/2026-12-06-0022-brief-address-proof-example.md` shows
  the dev stack before and after. They match: MiniLM the only model, still
  `DEPLOYED`; the same model groups and ML tasks; no `spike-*` index or
  pipeline; the same cluster settings.
- After the user's choice, the design and the affected ADRs record it
  (Phase 8).

## What We're NOT Doing

- No app code, no resource files in `app/bootstrap/resources/`, no tests.
  The tickets that build the chosen candidate (0014, 0016–0018, 0021)
  write and test it.
- No calibration of `SEARCH_DOCUMENT_MIN_SIMILARITY` beyond what each
  candidate needs to be judged. The evaluation set (7.4) calibrates it.
  Candidate 1 stays at 0.35.
- No change to the 3.3 summary prompt. The hand-written bill summary only
  shows whether a change would be worth raising.
- No dot-product embedding models, no L-12 cross-encoder, no neural sparse
  models.
- No combination of candidates (for example 1 with 3). If none works alone,
  the notes may propose one, and the user decides whether to spike it.
- No cluster setting changes, and nothing under the real resource names.
- No edits to tickets or the design before the user chooses (Phase 8).
- No simplify run, review or ticket closing: the orchestrator does those.

## Implementation Approach

Every command runs in WSL Ubuntu through script files
(`MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`), against the dev
stack's localhost ports. Scripts, body files and filters live in
`C:\Users\David\AppData\Local\Temp\claude\s\869521755405\scratchpad\s22\`
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s22`
in WSL). Every script starts with:

```bash
set -o pipefail
cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s22
OS=http://127.0.0.1:9200
OL=http://127.0.0.1:11434
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
```

The script's output is pasted into the notes or validation as it is. Model
IDs are looked up by name at the start of each script that needs them.

### Filters and helpers

All are shown in full in the notes.

`hits.py`, for result lists. It is 0013's, but prints `title` only:

```python
import json, sys
d = json.load(sys.stdin)
if "error" in d:
    causes = [{"type": c["type"], "reason": c["reason"]} for c in d["error"].get("root_cause", [])]
    print("ERROR", d.get("status"), json.dumps(causes))
    sys.exit(0)
print("total", d["hits"]["total"]["value"], "shards_failed", d["_shards"]["failed"])
for h in d["hits"]["hits"]:
    print(h["_id"], "|", h["_source"]["title"], "|", h["_score"])
```

`model_id.py NAME [STATE]` prints the IDs of models with that name (and
state, if given) from an ML Commons model search:

```python
import json, sys
name = sys.argv[1]
state = sys.argv[2] if len(sys.argv) > 2 else None
hits = json.load(sys.stdin)["hits"]["hits"]
print(" ".join(h["_id"] for h in hits if h["_source"]["name"] == name and (state is None or h["_source"]["model_state"] == state)))
```

It is called as
`curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 model_id.py <NAME> DEPLOYED`.

`task.py` prints an ML task's state, model ID and error:

```python
import json, sys
t = json.load(sys.stdin)
print(t.get("state"), t.get("model_id"), t.get("error", ""))
```

Polling: `for i in $(seq 120); do s=$(curl -s $OS/_plugins/_ml/tasks/$T | python3 task.py); case $s in COMPLETED*|FAILED*) break;; esac; sleep 5; done; echo $s`.

`body.py KIND TEXT [MIN_SCORE]` prints a search body. The 4.3 query is
`hybrid`; `raw` is the neural-only query 0012 used for raw scores; `rerank`
is candidate 3's query:

```python
import json, sys
kind, text = sys.argv[1], sys.argv[2]
src = {"excludes": ["embedding_chunks*"]}
lex = {"multi_match": {"query": text, "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}
def neural(p):
    return {"nested": {"path": "embedding_chunks_vector", "score_mode": "max",
            "query": {"neural": {"embedding_chunks_vector.knn": dict(query_text=text, **p)}}}}
if kind == "lexical":
    b = {"_source": src, "query": lex}
elif kind == "raw":
    b = {"_source": src, "size": 10, "query": neural({"k": 20})}
elif kind == "hybrid":
    b = {"_source": src, "query": {"hybrid": {"queries": [lex, neural({"min_score": float(sys.argv[3])})]}}}
elif kind == "rerank":
    b = {"_source": src, "size": 10, "query": {"hybrid": {"queries": [lex, neural({"k": 20})]}},
         "ext": {"rerank": {"query_context": {"query_text": text}}}}
print(json.dumps(b))
```

It is used as `-d "$(python3 body.py hybrid "address proof" 0.675)"`. Each
kind is printed once (`python3 body.py <kind> "address proof" …`) and
recorded. The four acceptance queries are also saved as files (named in
the phases) and shown in full.

`scores.py QUERY` prints one tab-separated line per hit: query, the last
four digits of the ID, title, score, and `2 × score − 1` (the cosine, which
only means something for Lucene scores):

```python
import json, sys
q = sys.argv[1]
d = json.load(sys.stdin)
if "error" in d:
    print(q, "ERROR", d.get("status"), json.dumps(d["error"].get("root_cause", [])), sep="\t")
    sys.exit(0)
for h in d["hits"]["hits"]:
    s = h["_score"]
    print(q, h["_id"][-4:], h["_source"]["title"], s, round(2 * s - 1, 4), sep="\t")
```

`judge.py ROWS LABELS COLUMN THRESHOLD MARGIN` applies the labels to a score
matrix. `COLUMN` is `cos` or `score`, and `THRESHOLD` is a number or
`auto` (the judged midpoint):

```python
import json, sys
rows, labels, col, thr, margin = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
idx = {"score": 3, "cos": 4}[col]
got = {}
for line in open(rows):
    f = line.rstrip("\n").split("\t")
    if len(f) == 5:
        got[(f[0], f[1])] = float(f[idx])
lab = json.load(open(labels))
rel = [got[(q, d)] for q, d, r in lab["judged"] if r == 1]
irr = [got[(q, d)] for q, d, r in lab["judged"] if r == 0]
lo, hi = min(rel), max(irr)
print("judged: lowest relevant", lo, "highest irrelevant", hi, "gap", round(lo - hi, 4))
t = (lo + hi) / 2 if thr == "auto" else float(thr)
m = min(lo - t, t - hi)
print("threshold", round(t, 4), "margins", round(lo - t, 4), round(t - hi, 4), "OK" if m >= margin else "BELOW MARGIN")
for name in ("judged", "heldout"):
    wrong = 0
    for q, d, r in lab[name]:
        s = got.get((q, d))
        ok = (r == 0) if s is None else ((s >= t) == (r == 1))
        wrong += not ok
        print(name, q, d, r, "missing" if s is None else s, "ok" if ok else "WRONG", sep="\t")
    print(name, "wrong", wrong, "of", len(lab[name]))
```

`took.py` prints `json.load(sys.stdin)["took"]`. Latency is the median of
ten runs, after one warm-up run that is recorded but not counted:
`for i in $(seq 10); do curl … | python3 took.py; done | sort -n | tr '\n' ' '`.

`keep.py THRESHOLD` stands in for candidate 3's check in the API. It prints
the hits at or above the threshold:

```python
import json, sys
t = float(sys.argv[1])
d = json.load(sys.stdin)
if "error" in d:
    print("ERROR", d.get("status"), json.dumps(d["error"].get("root_cause", [])))
    sys.exit(0)
kept = [h for h in d["hits"]["hits"] if h["_score"] >= t]
print("returned", len(d["hits"]["hits"]), "kept", len(kept))
for h in kept:
    print(h["_id"], "|", h["_source"]["title"], "|", h["_score"])
```

**Memory** is read with
`docker stats --no-stream --format "{{.Name}} {{.MemUsage}}"` (all three
containers). **Ingest time** is the `time_total` of five
`_ingest/pipeline/<name>/_simulate` calls on the garden notes (the longest
document, 3 chunks), using `curl -s -o /dev/null -w "%{time_total}\n"`.
`_simulate` runs the chunking and embedding without the `refresh=wait_for`
wait, which would otherwise dominate the time.

### The documents

IDs are `00000000-0000-4000-8000-00000000000N`. Every document has
`client_id` `11111111-1111-4111-8111-111111111111`, `created_at`
`2026-12-06T00:00:00Z`, and `summary` "A fixed summary sentence for the
spike." (candidate 1 replaces it). `id` in the body equals the `_create`
path.

| N | Title | Content | Role |
|---|---|---|---|
| 1 | Electricity bill, March 2026 | exactly as in 0012's notes ("The documents") | judged |
| 2 | Garden maintenance notes | exactly as in 0012's notes (the passage repeated 10 times, joined by a single space) | judged |
| 3 | Council tax bill 2026/27 | `Leeds City Council. Council tax for the year 1 April 2026 to 31 March 2027. Property: 14 Elm Street, Leeds LS6 2QT, valuation band C. Liable person: Ms Anika Patel. Annual charge £1,912.40, payable in ten monthly instalments of £191.24 from 1 April 2026. No single person discount applied.` | held out: a second proof of address |
| 4 | Passport scan | `United Kingdom of Great Britain and Northern Ireland. Passport number 533401872. Surname: Patel. Given names: Anika. Nationality: British citizen. Date of birth: 12 May 1984. Place of birth: Leeds. Date of issue: 3 June 2021. Date of expiry: 3 June 2031. Issuing authority: HMPO.` | held out: an identity document that doesn't show an address |
| 5 | Portfolio review, first quarter 2026 | `Holdings at 31 March 2026: global equity fund 58%, UK government gilts 22%, corporate bonds 12%, cash 8%. Return for the quarter 2.4% against a benchmark of 2.1%. Recommendation: reduce equities by 3 points and add to gilts. Next review in July 2026.` | held out: a wealth-management document |

None of documents 3–5 contains "address", "proof", "residence", "identity",
"document", "investment", "performance", "utility", "electricity",
"cryptocurrency", "mining", "rig", "holiday", "Portugal", "Nevis" or
"wealth".

### Queries and labels

`queries.txt`, one per line:

- Judged: `address proof`, `NevisWealth`, `utility bill`,
  `electricity bill`, `proof of address`
- Held out: `proof of residence`, `identity document`,
  `investment performance`, `cryptocurrency mining rig`,
  `holiday in Portugal`

`labels.json`, fixed here before anything is measured. 1 means relevant
and 0 irrelevant; documents are named by the last four digits of their ID:

```json
{
  "judged": [
    ["address proof", "0001", 1], ["address proof", "0002", 0],
    ["NevisWealth", "0001", 0], ["NevisWealth", "0002", 0],
    ["utility bill", "0001", 1], ["utility bill", "0002", 0],
    ["electricity bill", "0001", 1], ["electricity bill", "0002", 0],
    ["proof of address", "0001", 1], ["proof of address", "0002", 0]
  ],
  "heldout": [
    ["address proof", "0003", 1], ["address proof", "0004", 0], ["address proof", "0005", 0],
    ["NevisWealth", "0003", 0], ["NevisWealth", "0004", 0], ["NevisWealth", "0005", 0],
    ["proof of address", "0003", 1], ["proof of address", "0004", 0], ["proof of address", "0005", 0],
    ["proof of residence", "0001", 1], ["proof of residence", "0002", 0], ["proof of residence", "0003", 1],
    ["proof of residence", "0004", 0], ["proof of residence", "0005", 0],
    ["identity document", "0001", 0], ["identity document", "0002", 0], ["identity document", "0003", 0],
    ["identity document", "0004", 1], ["identity document", "0005", 0],
    ["investment performance", "0001", 0], ["investment performance", "0002", 0], ["investment performance", "0003", 0],
    ["investment performance", "0004", 0], ["investment performance", "0005", 1],
    ["cryptocurrency mining rig", "0001", 0], ["cryptocurrency mining rig", "0002", 0], ["cryptocurrency mining rig", "0003", 0],
    ["cryptocurrency mining rig", "0004", 0], ["cryptocurrency mining rig", "0005", 0],
    ["holiday in Portugal", "0001", 0], ["holiday in Portugal", "0002", 0], ["holiday in Portugal", "0003", 0],
    ["holiday in Portugal", "0004", 0], ["holiday in Portugal", "0005", 0]
  ]
}
```

"utility bill" and "electricity bill" against documents 3–5 are measured
but not labelled: a council tax bill is arguably either.

The matrix for an index is one recorded command:
`run 'while IFS= read -r q; do curl -s -XPOST $OS/<index>/_search -H "Content-Type: application/json" -d "$(python3 body.py raw "$q")" | python3 scores.py "$q"; done < queries.txt | tee m-<label>.tsv'`,
then `run 'python3 judge.py m-<label>.tsv labels.json cos <threshold> 0.05'`.

### Commits

The orchestrator commits this plan on its own on
`ticket/0022-brief-address-proof-example`. Later commit points: the notes
and validation after Phase 7, and the design and ADR edits after Phase 8.

## Phase 1: Before State

### Overview

Record the dev stack's state before the spike touches it.

### Commands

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

**File**: `meta/validations/2026-12-06-0022-brief-address-proof-example.md`
(new). Front matter (`date`, `type: validation`, `ticket: "0022"`, `plan`),
the title "0022: Brief's Address Proof Example — Validation", a header
giving the script preamble and `model_id.py`, then a "Before" section with
the output.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] `MODEL` is found, version `3.10.1`, and MiniLM is the only model,
      `DEPLOYED`.
- [x] One model group and two ML tasks; no `spike-*` index; both pipeline
      lists are `{}`.
- [x] Ollama lists `qwen2.5:1.5b`.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

---

## Phase 2: Shared Set-up and the MiniLM Baseline

### Overview

Rebuild 0012's set-up with all five documents, check the queries are clean
lexically, and measure MiniLM as designed. This re-measures 0012's numbers,
gives the held-out baseline, and is the index candidate 3 re-ranks.

### Definitions

- `ingest.json`, `search.json` and `index.json`: exactly as in "Definitions
  that worked" in
  `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`,
  with the corrected `'\n\n'` script line. `<MODEL>` is filled in by `sed`
  into `*.run.json`, as in 0013.
- Resources: `spike-documents-ingest`, `spike-documents-hybrid`,
  `spike-documents`.
- `doc-1.json` to `doc-5.json`: as in "The documents".
- `q-ap-0675.json` = `python3 body.py hybrid "address proof" 0.675` and
  `q-nw-0675.json` = `python3 body.py hybrid "NevisWealth" 0.675`, written
  to files and shown in full.

### Commands

1. Put both pipelines, create the index, and `_create` the five documents
   with `?refresh=wait_for`. Read each document back and print its chunk
   count and vector lengths, as 0013 did.
2. **Lexical check:**
   `while IFS= read -r q; do echo "$q"; curl … -d "$(python3 body.py lexical "$q")" | python3 hits.py; done < queries.txt`.
3. **Matrix:** `m-base.tsv`, then `judge.py m-base.tsv labels.json cos 0.35 0.05`.
   For reference, also `judge.py … cos auto 0.05`, which shows where
   MiniLM's own gap would put the threshold.
4. **The brief's example:** `q-ap-0675.json` and `q-nw-0675.json` through
   the index's default pipeline, with `hits.py`.
5. **Cost:**
   - ingest time on `spike-documents-ingest`
   - latency of `q-ap-0675.json`
   - `docker stats`

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Every create is acknowledged. Documents 1, 3, 4 and 5 have 1 chunk
      and document 2 has 3; every vector has 384 values.
- [x] The lexical check returns no documents for every query except
      "electricity bill" (the bill only).
- [x] The matrix has a row for every query and document pair (5 × 10).
- [x] The bill's cosines match 0012's: 0.093 for "address proof" and 0.226
      for "NevisWealth", to two decimals.
- [x] `q-ap-0675.json` returns no documents, as in 0012.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**If a query matches lexically** (other than "electricity bill"), the
agent changes the document's wording, not the query, re-runs steps 1–2,
and notes the change. **If the bill's cosines differ from 0012's**, the
agent records it and stops to raise it: the set-up isn't 0012's.

---

## Phase 3: Candidate 1, the Summary Embedded with the Chunks

### Overview

Generate the five summaries with the real summariser, embed each with its
document's chunks, and measure at 0.35. Then the upper bound: the same with
a hand-written bill summary that names the use.

### Summaries

`sumreq.py DOC` prints the Ollama request (3.3's model, system prompt and
options, with the content between markers, 4.1):

```python
import json, sys
d = json.load(open(sys.argv[1]))
print(json.dumps({
    "model": "qwen2.5:1.5b",
    "system": "Summarise the document in 2–3 sentences. Use only facts stated in the text. No preamble.",
    "prompt": "<document>\n" + d["title"] + "\n\n" + d["content"] + "\n</document>",
    "stream": False,
    "options": {"temperature": 0.2, "num_predict": 150, "num_ctx": 8192},
}, ensure_ascii=False))
```

`sumres.py RESPONSE DOC OUT` prints the summary, `done_reason`,
`eval_count` and the seconds taken, and writes the document with that
summary:

```python
import json, sys
r = json.load(open(sys.argv[1]))
d = json.load(open(sys.argv[2]))
s = r["response"].strip()
print(repr(s))
print("done_reason", r["done_reason"], "eval_count", r["eval_count"], "seconds", round(r["total_duration"] / 1e9, 1))
assert s, "empty summary"
d["summary"] = s
json.dump(d, open(sys.argv[3], "w"), ensure_ascii=False)
```

For N in 1–5:

```bash
run 'python3 sumreq.py doc-N.json > sum-N.req.json && cat sum-N.req.json'
run 'curl -s -XPOST $OL/api/generate -H "Content-Type: application/json" -d @sum-N.req.json > sum-N.res.json; python3 sumres.py sum-N.res.json doc-N.json doc-N-c1.json'
```

then `docker stats`, with the summary model loaded.

**Hand-written bill summary** (`doc-1-c1h.json`: `doc-1.json` with this
`summary`): "An electricity bill from Northgrid Energy for March 2026, for
the supply at 14 Elm Street, Leeds LS6 2QT. It shows 312 kWh used and
£103.43 due by direct debit on 15 April 2026. As a recent utility bill
showing the holder's address, it can serve as proof of address."

### Definitions

`ingest-c1.json`, ingest pipeline `spike-c1-ingest`. It is `ingest.json`
with only the `script` line changed, so that the summary comes after the
title and lands in the first chunk:

```json
{"script": {"source": "ctx.embedding_source = ctx.title + '\n\n' + ctx.summary + '\n\n' + ctx.content"}}
```

Two indices from `index.json`, each with `index.default_pipeline:
spike-c1-ingest` and the search pipeline `spike-documents-hybrid`:

- `spike-c1-documents`: `doc-1-c1.json` to `doc-5-c1.json`
- `spike-c1h-documents`: `doc-1-c1h.json` and `doc-2-c1.json` to
  `doc-5-c1.json`

### Commands, for each index

1. Create the index, `_create` the documents, and read each back. The
   first chunk should start with the title, then the summary.
2. Matrix, `m-c1.tsv` or `m-c1h.tsv`, then `judge.py … cos 0.35 0.05`. For
   reference, also `judge.py … cos auto 0.05`.
3. `q-ap-0675.json` and `q-nw-0675.json`, with `hits.py`.
4. Ingest time on `spike-c1-ingest` (once, for `spike-c1-documents` only)
   and latency of `q-ap-0675.json`.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Five summaries, none empty, each request and response recorded in
      full, with `done_reason` and the time taken.
- [x] Both indices hold five documents, and each first chunk contains the
      summary.
- [x] Both matrices and both `judge.py` reports at 0.35 are recorded.
- [x] The 4.3 queries for "address proof" and "NevisWealth" are recorded
      for both indices.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

---

## Phase 4: Candidate 2, Another Embedding Model

### Overview

For 2a (`huggingface/sentence-transformers/multi-qa-MiniLM-L6-cos-v1`, 384)
and then 2b (`huggingface/sentence-transformers/all-mpnet-base-v2`, 768),
each at version `1.0.2`, `TORCH_SCRIPT`: register and deploy the model next
to MiniLM, set up its pipelines and index, measure, set the threshold from
the judged pairs, run the brief's example at that threshold, then undeploy
the model.

### Commands, per model (`<m>` = `c2a` or `c2b`)

1. `docker stats`.
2. Register:
   `curl -s -XPOST $OS/_plugins/_ml/models/_register -H "Content-Type: application/json" -d "{\"name\": \"<NAME>\", \"version\": \"1.0.2\", \"model_format\": \"TORCH_SCRIPT\"}"`.
   Poll the task until `COMPLETED`, which gives `M2`, the model ID. Then
   `POST $OS/_plugins/_ml/models/$M2/_deploy` and poll again. Record:
   - both task IDs and the model group, if one was created (from
     `GET $OS/_plugins/_ml/models/$M2`), for clean-up
   - `model_content_size_in_bytes` and `embedding_dimension`
3. `ingest-<m>.json` and `search-<m>.json`: `ingest.json` and
   `search.json` with `<MODEL>` set to `M2`, named
   `spike-<m>-ingest` and `spike-<m>-hybrid`. `index-<m>.json` is
   `index.json` with those pipeline names and `dimension` set to the
   model's. Create all three, then `_create` `doc-1.json` to `doc-5.json`
   into `spike-<m>-documents` and read them back.
4. A warm-up `raw` query, then `docker stats`. The difference from step 1
   is the model's cost.
5. Matrix, `m-<m>.tsv`, then `judge.py m-<m>.tsv labels.json cos auto 0.05`.
   This gives `T`, the candidate's threshold, rounded to two decimals.
6. `q-ap-<m>.json` and `q-nw-<m>.json` = `body.py hybrid` with `min_score`
   `(1 + T) / 2`, written to files, run with `hits.py`.
7. Ingest time on `spike-<m>-ingest` and latency of `q-ap-<m>.json`.
8. `POST $OS/_plugins/_ml/models/$M2/_undeploy`, then `docker stats`.
   Undeploying first keeps the next measurement clean. The model and its
   resources are deleted in Phase 6.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Each model registers and deploys (`COMPLETED`), with its dimension
      as listed.
- [x] Each index holds five documents with vectors of the model's
      dimension.
- [x] Each matrix, `judge.py` report (gap, `T`, margins, held-out errors)
      and the two 4.3 queries at `T` are recorded.
- [x] Memory before, deployed and after undeploying; ingest time and
      latency, for each model.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**If a model fails to register or deploy** (download error, memory circuit
breaker), the agent records the error and moves on to the next model. It
changes no setting to get past it: a tripped breaker is itself a result
about the budget. **If the judged pairs have no gap** (gap ≤ 0), there is
no `T`. Step 6 is then run at the midpoint anyway, to record the failure,
and the candidate is marked as not working.

---

## Phase 5: Candidate 3, Cross-Encoder Re-rank (Option D)

### Overview

Deploy `huggingface/cross-encoders/ms-marco-MiniLM-L-6-v2` (`1.0.2`,
`TORCH_SCRIPT`). Re-rank `spike-documents` (MiniLM, from Phase 2) through a
search pipeline with a `rerank` step. Replace the radial cut with top `k`,
and put the absolute check on the re-rank score.

### Definitions

`search-c3.json`, search pipeline `spike-c3-rerank`. It is `search.json`
plus:

```json
"response_processors": [
  {"rerank": {"ml_opensearch": {"model_id": "<RERANK>"},
              "context": {"document_fields": ["title", "content"]}}}
]
```

Queries are sent with `?search_pipeline=spike-c3-rerank`. The index's
default stays the baseline pipeline, so the Phase 2 queries still mean the
same.

### Commands

1. `docker stats`. Register and deploy, as in Phase 4 step 2 (`R` = the
   model ID; task IDs and model group recorded). Create the pipeline.
2. **Does `rerank` work after `hybrid` in 3.10.1?**
   `body.py rerank "address proof"` with `hits.py`. If it is rejected,
   record the error. Then measure the scores without the pipeline, with
   `POST $OS/_plugins/_ml/_predict/text_similarity/$R` and the body
   `{"query_text": "<q>", "text_docs": ["<title>\n\n<content>", …]}` for
   the five documents (built by a small script, shown in full). The notes
   then say the re-rank would need API code (against principle 1).
3. A warm-up rerank query, then `docker stats`.
4. **Matrix:**
   `while … body.py rerank "$q" … ?search_pipeline=spike-c3-rerank | python3 scores.py "$q"`
   into `m-c3.tsv`, then `judge.py m-c3.tsv labels.json score auto <margin>`.
   The margin is 1.0 if the scores go outside 0–1 (logits), otherwise 0.05.
   This gives `T3`.
5. **The brief's example, with the check in the API:**
   - `q-ap-c3.json` = `body.py rerank "address proof"`, piped to
     `keep.py T3`
   - `q-nw-c3.json` = `body.py rerank "NevisWealth"`, piped to
     `keep.py T3`
6. **Ordering control** (ticket): `q-ap-0675.json` with
   `?search_pipeline=spike-c3-rerank`. Expected: no documents, because the
   radial cut drops the bill before the re-rank.
7. **`content` left out of `_source`:** `q-ap-c3.json` with `_source`
   excluding `content` as well (`q-ap-c3-nocontent.json`, shown in full),
   with `scores.py`. Record whether the scores match step 5's, change, or
   the processor fails.
8. **Latency:** `q-ap-c3.json` through `spike-c3-rerank`, and
   `body.py hybrid "address proof"` with `k` (no `min_score`, no re-rank)
   through the default pipeline, so the difference is the re-rank alone.
9. The cross-encoder stays deployed until Phase 6.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] The cross-encoder registers and deploys (`COMPLETED`).
- [x] Step 2's result is recorded: re-ranked hits, or the error and the
      `_predict` scores.
- [x] The matrix, the `judge.py` report (gap, `T3`, margins, held-out
      errors), and `keep.py` for both brief queries are recorded.
- [x] The ordering control and the `content` check are recorded.
- [x] Memory (before and deployed) and both latencies are recorded.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

---

## Phase 6: Clean Up and After State

### Overview

Delete everything the spike created, and record the state. It should match
Phase 1.

### Commands

```bash
run 'curl -s -XDELETE "$OS/spike-*"'
run 'curl -s -XDELETE $OS/_search/pipeline/<each spike search pipeline>'
run 'curl -s -XDELETE $OS/_ingest/pipeline/<each spike ingest pipeline>'
run 'curl -s -XPOST $OS/_plugins/_ml/models/$R/_undeploy'
run 'curl -s -XDELETE $OS/_plugins/_ml/models/<each spike model: c2a, c2b, R>'
run 'curl -s -XDELETE $OS/_plugins/_ml/model_groups/<each group the spike created>'
run 'curl -s -XDELETE $OS/_plugins/_ml/tasks/<each task the spike created>'
```

Each line is written out per resource. The indices go first, since they
name the pipelines. Models are undeployed before they are deleted. Then all
the Phase 1 commands run again, `MODEL` lookup first, under "After" in the
validation file. If `DELETE "$OS/spike-*"` is refused (wildcard deletes can
be disabled), each index is deleted by name.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Every delete is acknowledged (or `"result":"deleted"`).
- [x] After matches Before: the same `MODEL`, the only model and
      `DEPLOYED`; the same model group and two tasks; no `spike-*` index;
      `{}` for both pipeline lists; the same cluster settings.
- [x] `docker stats` is recorded. OpenSearch may not give all its native
      memory back after undeploying; the notes say so if it doesn't, but
      it isn't a criterion.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

---

## Phase 7: Notes, Recommendation and the User's Choice

### Overview

Write up the comparison and recommend a candidate, then stop for the
user's choice.

### Notes file

**File**: `meta/notes/2026-12-06-0022-brief-address-proof-example.md`
(new). Front matter (`date`, `type: note`, `ticket: "0022"`, `plan`).

- **Summary:** a table with one row per candidate (baseline, 1, 1 upper
  bound, 2a, 2b, 3) and these columns:
  - threshold
  - judged gap and margin
  - "address proof" → bill? garden notes out?
  - "NevisWealth" → no documents?
  - held-out errors (wrong of 34)
  - memory added
  - ingest time
  - search latency

  Then the verdict for each candidate. A candidate **works** if, at its
  threshold:
  - the 4.3 query (for candidate 3, the re-rank query and `keep.py`)
    returns the bill and not the garden notes for "address proof"
  - it returns no documents for "NevisWealth"
  - the threshold clears every judged pair by the margin

  Held-out errors don't decide "works"; they weigh in the recommendation.
  A header paragraph gives the script preamble and where the bodies are.
- **1. Baseline**, **2. Candidate 1**, **3. Candidate 2**, **4. Candidate
  3:** the commands and output from Phases 2–5, each with a short answer
  first.
- **5. Cost:**
  - memory per container at each `docker stats` point, summed against 6 GB
    (1.5)
  - ingest time per pipeline, plus the summary time already paid by 3.3
  - median latency per query shape
- **6. Effect on the design:** for each candidate, the sections, ADRs and
  tickets it changes (as in Phase 8) and the risks:
  - candidate 1: search depends on the LLM's output; it conflicts with
    2.2; prompt injection (4.1) now reaches the ranking too
  - candidate 2: a reindex, and the dimension if it is 768
  - candidate 3: a second model; the check moves to the API; long
    documents are cut at 512 tokens; `content` in `_source`
- **7. Recommendation:** one candidate (or none, with the reason), its
  threshold, and whether it should land in this step (0016–0018) or with
  document search, which the ticket leaves to the user.
- **Bodies and filters:** every body file, filter and helper, in full.

### Success Criteria:

#### Automated Verification:

- [x] `grep -c "(exit " meta/notes/2026-12-06-0022-brief-address-proof-example.md`
      is at least the number of recorded commands. Every command block
      has its exit code.
- [x] Every body file the commands name (`grep -o "@[a-z0-9.-]*\.json"`) is
      shown under "Bodies and filters".
- [x] `git status --porcelain` shows only the plan, the notes and the
      validation.

#### Manual Verification:

- [x] The user chooses a candidate (or none) in the PR walkthrough, or at
      the stop below.

**Stop:** the agent returns `QUESTIONS:` to the orchestrator with:

1. **Which candidate** (1, 2a, 2b, 3, or none), with the notes' comparison
   table and the recommendation first. Reserved for the user by the ticket.
2. **When it lands:** in this step, so that 0016–0018 build it, or with
   document search (ticket open question). If it is deferred, 0016–0018
   build the current design, and the later step changes it under the
   version-1-and-wipe rule (1.2).
3. **The ticket edits Phase 8 lists for that candidate** (rule 7), to
   approve with the choice.

Phase 8 runs only after the answer.

---

## Phase 8: Design and ADRs for the Chosen Candidate

### Overview

Record the user's choice. The edits depend on the candidate. `<T>` is the
candidate's threshold, and "notes" means
`meta/notes/2026-12-06-0022-brief-address-proof-example.md`.

### In every case

**File**: `meta/research/2026-12-01-search-api-architecture.md`

- **Summary** (lines 44–49): the "address proof" sentence states the
  result and the chosen fix, and drops "with MiniLM alone it didn't in
  0012 (open question 2, 0022)".
- **4.4, Threshold** (lines 570–578): add the 0022 result, with a pointer to
  the notes, and keep "calibrated with the test set (section 7)".
- **4.4, option D** (lines 582–589; 0012 review 2, finding 1, still open):
  - D was tried in 0022 (the notes).
  - The radial cut runs before the re-rank, so D needs top `k` instead.
  - No response processor drops hits by score, so the check sits in the
    API.
  - If D is chosen, this becomes the decision (below); otherwise it is the
    measured option not taken.
  - Drop "A and B use the same variable" (line 572), or keep it only if B
    is still mentioned.
- **7.3** (lines 1110–1111): "(depends on 0022)" becomes the chosen
  candidate's set-up.
- **Open question 2** (line 1411): the early signal becomes the 0022 result
  and the choice. The calibration stays with 7.4.
- **ADR-0003** Positive bullet ("though 0012 found…") and **ADR-0004**
  decision driver ("0022 is reviewing this"): state the outcome.

### If candidate 1 (summary embedded)

- **2.2:** the `summary` row becomes "Shown in results; not searched
  lexically; embedded with the chunks (2.4)".
- **2.4:** step 1 becomes `embedding_source = title + "\n\n" + summary +
  "\n\n" + content`. A sentence says why: the summary names what the
  document is, and it lands in the first chunk.
- **3.2 / 3.3:** a sentence that the summary now also feeds document
  search, so a summary failure also blocks searchability (already true:
  nothing is saved without one).
- **4.1, LLM prompt injection row:** the remaining risk now includes a
  misleading or injected summary steering the semantic ranking, not just
  what is shown.
- **8.7:** the same limitation, for the README.
- **ADR-0006:** Consequences (Negative): search relevance depends on the
  summariser's output. Neutral: a change of summary model or prompt changes
  the embeddings, so it needs a reindex.
- **ADR-0004:** a line in Decision that the embedded text includes the
  summary (0022).
- **Tickets** (rule 7, approved with the choice):
  - 0017: the ingest pipeline's script includes `summary`, and its check
    names it.
  - 0020 is unaffected.
  - 0021 is unaffected: same model and threshold.

### If candidate 2 (model 2a or 2b, threshold `<T>`)

- **6.7:** the `EMBEDDING_MODEL_NAME` and `EMBEDDING_MODEL_VERSION`
  defaults; `SEARCH_DOCUMENT_MIN_SIMILARITY` default `<T>`.
- **Summary, 1.1 diagram, 1.5:** the model's name; memory and download size
  from the notes.
- **2.2:** the vector dimension (768 for 2b).
- **2.4, "Why 150 words":** the new model's token limit (from its model
  config, recorded in Phase 4). Check that 150 words still fits, and change
  the text, not the chunk size, unless the notes show otherwise.
- **2.4 alternatives table**, the "512-subword limit" row: updated if 2b is
  chosen.
- **4.4, Threshold:** the expected similarity ranges and the conversion
  example (`<T>` → `(1 + <T>) / 2`).
- **ADR-0004:** Decision names the chosen model and says why (0022); the
  "Model choice is checked" bullet records the result; Consequences note
  the dimension.
- **Tickets** (rule 7):
  - 0014: model defaults and threshold.
  - 0016: model name and version.
  - 0017: 384 → the dimension, if 768.
  - 0018: the `knn_vector` dimension.
  - 0021: re-measure the "utility bill" pair and the 0.80 control for the
    new model, and use `<T>` instead of 0.35. Its note already covers a
    model or threshold change.

### If candidate 3 (cross-encoder re-rank, threshold `<T3>`)

- **4.4:**
  - The decision becomes D: top `k` on the neural sub-query, a `rerank`
    response processor, and the absolute check on the re-rank score in the
    API.
  - A is recorded as tried: it works as a mechanism, but its cut comes
    before the re-rank.
  - B's paragraph is dropped or marked superseded.
  - The threshold paragraph moves to the re-rank score.
- **4.3:** the query shows `k` instead of `<relevance check>`, plus
  `ext.rerank.query_context.query_text`. A note that the API filters the
  re-ranked hits by `<T3>`.
- **2.5:** the pipeline adds the `rerank` processor (`document_fields`
  `title` and `content`). The startup check covers both model IDs.
- **1.2, row 3:** two models, the embedding model and the cross-encoder,
  each looked up, registered and deployed the same way.
- **1.1 diagram, 1.5:** the second model and its memory.
- **4.6 / 5:** the documents query must fetch `content` for the
  processor, if the Phase 5 `content` check showed that. The API still
  leaves it out of the response.
- **6.7:**
  - `RERANK_MODEL_NAME` and `RERANK_MODEL_VERSION`
  - `SEARCH_DOCUMENT_MIN_RERANK_SCORE` (`<T3>`), replacing
    `SEARCH_DOCUMENT_MIN_SIMILARITY`
  - `SEARCH_DOCUMENT_CANDIDATES` (the `k`)
- **7.1:** a unit test for the API's score filter.
- **7.3:** the radial bullet becomes the re-rank threshold test.
- **8.7:** long documents are judged by their first 512 tokens, a silent
  cut (ADR-0008). Mitigation or acceptance as the user decides; the notes
  give the options.
- **ADR-0003:** "Absolute relevance check" becomes the re-rank decision,
  with the 0022 reason; Negative: an extra model and latency.
- **ADR-0004:** a second model hosted in ML Commons (a cross-encoder),
  registered by the same bootstrap.
- **ADR-0008:** referenced from 8.7 for the 512-token cut, if accepted.
- **Tickets** (rule 7):
  - 0014: new settings.
  - 0016: the second model.
  - 0017: the search pipeline and `k`.
  - 0021: rewritten to test the re-rank check. The "radial `min_score`"
    premise goes; 0012 review 2, finding 3.

### If the user chooses none, or defers

- Only the "In every case" edits. Open question 2 and 4.4 say that no fix
  was chosen, or that it lands with document search, and what was measured.

### Success Criteria:

#### Automated Verification:

- [x] `grep -n "0022" meta/research/2026-12-01-search-api-architecture.md`
      shows the Summary, 4.4, 7.3 and open question 2 lines with the result
      and the notes path.
- [x] `grep -n "is reviewing this\|depends on 0022" meta/research/2026-12-01-search-api-architecture.md meta/decisions/*.md`
      finds nothing.
- [x] `grep -n "A and B use the same variable\|threshold filter probably still in the API" meta/research/2026-12-01-search-api-architecture.md`
      finds nothing.
- [x] Candidate-specific: for 2, `grep -n "<model name>"` in 6.7 and
      ADR-0004; for 3, `grep -n "rerank"` in 2.5 and 4.3, and
      `grep -n "SEARCH_DOCUMENT_MIN_RERANK_SCORE"` in 6.7; for 1,
      `grep -n "summary"` in 2.4.
- [x] `make check` passes (only `meta/` changed).
- [x] `git status --porcelain` shows only the design, the ADRs and the
      tickets listed for the chosen candidate.

#### Manual Verification:

- [ ] The user reviews the wording in the PR walkthrough.

---

## Testing Strategy

No tests: a spike with no code (rule 3 applies to code). The proof is the
recorded output, checked by controls rather than by one positive result:

- **Clean pairs:** the lexical check shows that only the semantic side (or
  the re-rank) can find each pair.
- **The same set-up as 0012:** the baseline re-measures 0012's cosines.
- **No threshold tuned to pass:** thresholds come from the judged pairs
  only, need a margin, and are then scored on held-out pairs labelled in
  advance.
- **The real queries:** the 4.3 query (or D's version of it) for the
  brief's example and for "NevisWealth", through the pipelines.
- **D's ordering problem:** the control with `min_score` and the re-rank.
- **State restored:** After matches Before.

## Performance Considerations

Five documents per index, six indices, three extra models deployed one at a
time (the cross-encoder last), and about 200 requests. The models are about
90 MB (2a, the cross-encoder) and 420 MB (2b) to download. Memory is
measured, not assumed. Undeploying each embedding model after its phase
keeps the node near its usual footprint.

## Migration Notes

None. Phase 6 deletes everything; `make clean` would remove it anyway.
The chosen candidate is built by later tickets under the version-1-and-wipe
rule (1.2).

## References

- Ticket: `meta/tickets/0022-brief-address-proof-example.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2,
  1.5, 1.6, 2.2–2.5, 3.3, 4.1, 4.3, 4.4, 6.6, 6.7, 7.3, 7.4, open question 2)
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Precedents:
  - `meta/plans/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
  - `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
  - `meta/reviews/prs/0012-radial-search-inside-hybrid-open-question-1-review-1.md`
  - `meta/reviews/prs/0012-radial-search-inside-hybrid-open-question-1-review-2.md`
  - `meta/plans/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
  - `meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
  - `meta/validations/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
- Follow-ups: 0014, 0016, 0017, 0018, 0021, document search (a later step)
