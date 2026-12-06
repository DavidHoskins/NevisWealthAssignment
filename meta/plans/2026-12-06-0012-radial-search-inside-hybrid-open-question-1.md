---
date: "2026-12-06T17:25:10+00:00"
type: plan
skill: create-plan
ticket: "0012"
status: approved
---

# 0012: Radial Search Inside Hybrid (Open Question 1) Implementation Plan

## Overview

Answer design open question 1 by hand on the running dev stack: in
OpenSearch 3.10.1, does radial `min_score` work on the nested `lucene`
`knn_vector` inside a `hybrid` query, run through the index's default search
pipeline? Set up scratch copies of the 2.4 ingest pipeline, the 2.5 search
pipeline and the 2.2 `documents` index, save two documents, and run the 4.3
query. Record the proof in `meta/notes/`, the before and after state of the
dev stack in `meta/validations/`, then update the design. Delete what the
spike created; MiniLM stays deployed.

This is a spike: no app code and no tests (ticket drafting notes). Under
CLAUDE.md rule 3, **no phase is tested first**; every phase is checked by
commands. The before and after state of the dev stack goes in
`meta/validations/`, and the findings, with their commands and output, go
in `meta/notes/`. Ticket 0021 turns the finding into a lasting integration
test.

## Current State Analysis

Checked in WSL Ubuntu on 2026-12-06, while planning:

- The dev stack (`nevis`) is up: `opensearch` (3.10.1, Lucene 10.6.0) and
  `ollama` healthy, `api` running.
- The `opensearch-knn`, `opensearch-ml` and `opensearch-neural-search`
  plugins are installed (3.10.1.0).
- `plugins.ml_commons.only_run_on_ml_node` is `false` (persistent, from
  0009).
- MiniLM `1.0.2` is `DEPLOYED` as model `s1MdTKIBsNrceW0Dntz3`, 384
  dimensions.
- There are no ingest or search pipelines (`{}` for both), and only system
  indices (`.plugins-ml-*`, `top_queries-*`).

### Key Discoveries:

- **The brief's pair must be kept apart from the lexical sub-query.** With
  two words, `minimum_should_match: "2<75%"` needs both "address" and
  "proof" (design 4.4). If the utility bill contains neither word, only the
  neural sub-query can return it, so the result is a clean test of radial
  search.
- **The pipeline is proved by a negative control.** The `neural` query in
  4.3 has no `model_id`; the search pipeline's `neural_query_enricher`
  supplies it (design 1.2, "The model ID stays internal"). The same query
  run with `?search_pipeline=_none` should fail for lack of a model ID,
  which shows the default pipeline is what makes it work.
- **The threshold is proved by two controls.** Without `min_score` (top `k`
  instead), the unrelated document should come back, so it's the threshold
  that keeps it out. With `min_score` just above the utility bill's measured
  score, the bill should drop out, so the value is applied and not ignored.
- **Lucene `cosinesimil` scores are `(1 + cos) / 2`** (design 4.4), so a raw
  cosine is `2 × score − 1`. The neural-only query (question 4) reads them
  that way. The normalization processor only acts on `hybrid` queries, so it
  leaves the neural-only scores raw.
- **Scratch names** (`spike-documents-ingest`, `spike-documents-hybrid`,
  `spike-documents`) keep the real names free for the startup check (ticket
  technical notes). The definitions otherwise match 2.2, 2.4 and 2.5
  exactly, including `dynamic: strict`, `_meta.schema_version: 1` and
  `version: 1` on the pipelines, so 0017 and 0018 can reuse them.
- Precedent: 0009 (`meta/plans/2026-12-06-0009-first-make-up-checks.md`,
  `meta/notes/2026-12-06-0009-first-make-up-checks.md`), a spike run by hand
  in the same way. 0009 had no validation file; this one adds one for the
  before and after state, as rule 3 asks for changes with no code.

## Desired End State

- `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
  answers the four research questions, each with the commands and output,
  and holds the pipeline and mapping definitions that worked.
- `meta/validations/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
  shows the dev stack before and after: no `spike-*` resources, and MiniLM
  `DEPLOYED`.
- The design marks open question 1 resolved (0012) and replaces the
  "⚠️ Early test" in 4.4 with the result. If radial search fails, 4.3, 4.4,
  7.3 and ADR-0003 record the switch to fallback B instead (after raising it
  with the user).

## What We're NOT Doing

- No app code, no JSON resource files in `app/bootstrap/resources/`, no
  tests. 0017 and 0018 write the definitions as code; 0021 writes the test.
- No calibration of `SEARCH_DOCUMENT_MIN_SIMILARITY`. The raw cosines are an
  early signal for open question 2 only; the threshold stays 0.35 until the
  evaluation set (7.4) exists.
- No `search.allow_expensive_queries` change: that is 0013.
- No changes under the real resource names, and no change to the model or
  the ML Commons setting.
- No `_msearch`, `inner_hits` or `explain`: not needed to answer the
  questions.

## Implementation Approach

The agent runs every command in WSL Ubuntu from `/mnt/f/Nevis - Backend Home
Assignment`, through a script file (`wsl -d Ubuntu -- bash <script>`),
against the dev stack's localhost port. Scripts live in the session
scratchpad, not the repo. Long outputs are trimmed with `python3 -c`, and
the filter appears in the command. Each command is followed by `(exit N)`,
as in `meta/validations/`.

`OS=http://127.0.0.1:9200`, `MODEL=s1MdTKIBsNrceW0Dntz3` (looked up again
at the start, by name, in case the stack was rebuilt).

**Plan commit** (on `ticket/0012-radial-search-inside-hybrid-open-question-1`,
before any work): this plan only.

## Phase 1: Before State

### Overview

Record the dev stack's state before the spike touches it.

### Commands

```bash
curl -s $OS | python3 -c '<print version.number>'
curl -s "$OS/_cluster/settings?flat_settings=true"
curl -s $OS/_plugins/_ml/models/$MODEL | python3 -c '<print name, model_state, embedding_dimension>'
curl -s "$OS/_cat/indices/spike-*?v"
curl -s $OS/_ingest/pipeline/spike-documents-ingest
curl -s $OS/_search/pipeline/spike-documents-hybrid
```

**File**:
`meta/validations/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
(new). Front matter (`date`, `type: validation`, `ticket: "0012"`, `plan`),
then a "Before" section with these commands and their output.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Version `3.10.1`; `only_run_on_ml_node` is `false`; MiniLM is
      `DEPLOYED` with dimension 384.
- [x] No `spike-*` index, and both pipeline lookups return not found.

#### Manual Verification:

- None; reviewed with the rest in Phase 4.

---

## Phase 2: Run the Spike and Write the Notes

### Overview

Create the scratch resources, save two documents, run the queries, and
record each answer with its proof.

### Definitions

**Ingest pipeline** `spike-documents-ingest` (design 2.4):

```json
{
  "description": "documents-ingest v1",
  "version": 1,
  "processors": [
    {"script": {"source": "ctx.embedding_source = ctx.title + '\\n\\n' + ctx.content"}},
    {"text_chunking": {
      "algorithm": {"fixed_token_length": {"token_limit": 150, "overlap_rate": 0.2}},
      "field_map": {"embedding_source": "embedding_chunks"}}},
    {"text_embedding": {
      "model_id": "<MODEL>",
      "field_map": {"embedding_chunks": "embedding_chunks_vector"}}},
    {"remove": {"field": "embedding_source"}}
  ]
}
```

**Search pipeline** `spike-documents-hybrid` (design 2.5):

```json
{
  "description": "documents-hybrid v1",
  "version": 1,
  "request_processors": [
    {"neural_query_enricher": {"default_model_id": "<MODEL>"}}
  ],
  "phase_results_processors": [
    {"normalization-processor": {
      "normalization": {"technique": "min_max"},
      "combination": {"technique": "arithmetic_mean",
                      "parameters": {"weights": [0.3, 0.7]}}}}
  ]
}
```

**Index** `spike-documents` (design 2.0 and 2.2):

```json
{
  "settings": {
    "number_of_shards": 1, "number_of_replicas": 0,
    "index.knn": true,
    "index.default_pipeline": "spike-documents-ingest",
    "index.search.default_pipeline": "spike-documents-hybrid"
  },
  "mappings": {
    "dynamic": "strict",
    "_meta": {"schema_version": 1},
    "properties": {
      "id": {"type": "keyword"},
      "client_id": {"type": "keyword"},
      "title": {"type": "text", "analyzer": "english"},
      "content": {"type": "text", "analyzer": "english"},
      "summary": {"type": "text", "index": false},
      "created_at": {"type": "date"},
      "embedding_chunks": {"type": "text", "index": false},
      "embedding_chunks_vector": {
        "type": "nested",
        "properties": {
          "knn": {"type": "knn_vector", "dimension": 384,
                  "method": {"name": "hnsw", "engine": "lucene",
                             "space_type": "cosinesimil"}}
        }
      }
    }
  }
}
```

If 3.10.1 rejects a definition, the agent records the error, makes the
smallest change that works, and notes the difference from the design for
Phase 4.

**Documents** (saved with `PUT spike-documents/_create/<id>?refresh=wait_for`,
all fields set, `summary` a fixed sentence):

| ID | Title | Content | Purpose |
|---|---|---|---|
| `…0001` | Electricity bill, March 2026 | A short bill (~45 words): supplier, account number, billing period, a street address, kWh used, amount due, direct debit date. Neither "address" nor "proof" appears | The brief's example: found only through the neural sub-query |
| `…0002` | Garden maintenance notes | Two sentences about hedges and seedlings, repeated to ~320 words with `python3 -c` | An unrelated topic, long enough for several chunks |

IDs are fixed UUIDs (`00000000-0000-4000-8000-00000000000N`) and
`client_id` is one fixed UUID.

### Commands, by research question

**Question 1: setup, chunks and vectors**

```bash
curl -s -XPUT $OS/_ingest/pipeline/spike-documents-ingest -H 'Content-Type: application/json' -d @<ingest>
curl -s -XPUT $OS/_search/pipeline/spike-documents-hybrid -H 'Content-Type: application/json' -d @<search>
curl -s -XPUT $OS/spike-documents -H 'Content-Type: application/json' -d @<index>
curl -s "$OS/spike-documents/_settings?flat_settings=true" | python3 -c '<print the two pipeline settings>'
curl -s -XPUT "$OS/spike-documents/_create/<id>?refresh=wait_for" -H 'Content-Type: application/json' -d @<doc>   # for each document
curl -s $OS/spike-documents/_doc/<id> | python3 -c '<print number of chunks, number of vectors, length of each vector, embedding_source present?>'
```

Expected: the bill has 1 chunk, the garden document 3 (≈ 320 words with a
150-word window and a 120-word step), every vector has 384 values, and
`embedding_source` is gone.

**Question 2: the 4.3 query through the default pipeline**

`Q(text, radial)` is the 4.3 query, with `_source` excluding
`embedding_chunks*`:

```json
{"query": {"hybrid": {"queries": [
  {"multi_match": {"query": "<text>", "fields": ["title^2", "content"],
                   "minimum_should_match": "2<75%"}},
  {"nested": {"path": "embedding_chunks_vector", "score_mode": "max",
    "query": {"neural": {"embedding_chunks_vector.knn":
      {"query_text": "<text>", <radial>}}}}}
]}}}
```

```bash
curl -s -XPOST $OS/spike-documents/_search -d @<Q("address proof", "min_score": 0.675)> | python3 -c '<print total, then id, title, score per hit>'
curl -s -XPOST "$OS/spike-documents/_search?search_pipeline=_none" -d @<same query> | python3 -c '<print the error type and reason>'
```

Expected: the first runs with no pipeline named and no `model_id`; the
second fails for lack of a model ID.

**Question 3: the brief's example, with controls**

```bash
curl ... -d @<Q("address proof", "min_score": 0.675)>   # from question 2: the bill only
curl ... -d @<Q("address proof", "k": 10)>               # control: no threshold, the garden document comes back
curl ... -d @<Q("address proof", "min_score": <just above the bill's Lucene score from question 4>)>  # control: no documents
curl ... -d @<Q("NevisWealth", "min_score": 0.675)>      # design 4.4's example: no documents
```

**Question 4: raw cosine similarities**

```bash
curl -s -XPOST $OS/spike-documents/_search -d '{"size": 10, "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "address proof", "k": 10}}}}}}' \
  | python3 -c '<print id, title, Lucene score, cosine = 2 × score − 1>'
```

Run for "address proof" and "NevisWealth". Question 4 is run before the
second control in question 3, which needs the bill's score.

### Notes file

**File**:
`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
(new). Front matter (`date`, `type: note`, `ticket: "0012"`, `plan`). A short
summary at the top gives the four answers and the verdict (approach A or
fallback B). Then one section per question: the answer in a sentence or
two, then the commands and their output. A last section, "Definitions that
worked", holds the three definitions as applied (with `<MODEL>` in place of
the model ID), for 0017 and 0018. Long JSON request bodies are shown once
and referred to by name.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Both pipelines and the index are created (`acknowledged: true`), and
      the index settings name both pipelines.
- [x] Both documents save; the bill has ≥ 1 chunk, the garden document > 1,
      every vector has 384 values, and `embedding_source` is gone.
- [ ] `Q("address proof", min_score 0.675)` runs with no pipeline named and
      returns the bill and not the garden document.
- [x] With `?search_pipeline=_none` the same query fails.
- [x] The `k: 10` control returns the garden document; the high-threshold
      control and "NevisWealth" return no documents.
- [x] The neural-only query gives a cosine for each document and query.

#### Manual Verification:

- None; reviewed with the rest in Phase 4.

**If a check fails** (a definition rejected, `min_score` refused or ignored
on the nested field, the bill below 0.35 cosine), the agent records the
error or the numbers in the notes and stops to raise it with the user before
Phase 4. A bill below 0.35 with radial search working is a threshold signal
(open question 2), not a question 1 failure: the controls tell the two
apart.

---

## Phase 3: Clean Up and After State

### Overview

Delete the spike's resources and record the stack's state, which should
match Phase 1.

### Commands

```bash
curl -s -XDELETE $OS/spike-documents
curl -s -XDELETE $OS/_search/pipeline/spike-documents-hybrid
curl -s -XDELETE $OS/_ingest/pipeline/spike-documents-ingest
```

then the six Phase 1 commands again, under an "After" section in the
validation file. The index goes first, as it names both pipelines.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] The three deletes return `acknowledged: true`.
- [x] The After output matches the Before output: no `spike-*` resources,
      MiniLM `DEPLOYED`, the cluster setting unchanged.

#### Manual Verification:

- None; reviewed with the rest in Phase 4.

---

## Phase 4: Documents

### Overview

Bring the design in line with the answer.

### Changes Required:

#### 1. Design

**File**: `meta/research/2026-12-01-search-api-architecture.md`

**If radial search works (approach A):**

- **4.4:** replace the "⚠️ **Early test:** confirm radial search works on a
  **nested** `lucene` `knn_vector` inside a `hybrid` query in OpenSearch
  3.x." sentence with: confirmed in OpenSearch 3.10.1 (0012), through the
  index's default search pipeline. Notes in
  `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`.
- **Open question 1:** "Resolve by" becomes **Resolved (0012):** yes, with
  the one-line answer, in the style of questions 4 and 6.
- **2.2, 2.4, 2.5:** only if a definition had to change in Phase 2 (raised
  with the user first, rule 7).

**If it fails (fallback B, after the user agrees):**

- **4.4:** the decision becomes B, with A recorded as tried and why it
  failed.
- **4.3:** the neural sub-query loses `min_score` and uses `k`, and the
  second, neural-only query is shown.
- **7.3:** the radial test bullet names fallback B.
- **Open question 1:** **Resolved (0012):** no, fallback B.
- **ADR-0003** (`meta/decisions/ADR-0003-hybrid-search-strategy.md`): the
  "Absolute relevance check" paragraph names the raw-score filter in the API
  as the decision.

### Success Criteria:

#### Automated Verification:

- [ ] `grep -n 'Resolved (0012)' meta/research/2026-12-01-search-api-architecture.md`
      finds the open question 1 row.
- [ ] `grep -n 'Early test' meta/research/2026-12-01-search-api-architecture.md`
      finds nothing.
- [ ] `git status --porcelain` shows only the design (and ADR-0003 if B),
      the notes and the validation.

#### Manual Verification:

- [ ] The user reads the notes and the design change and agrees with them.
- [ ] The agent commits after the user's OK.

---

## Testing Strategy

No tests: a spike with no code (rule 3 applies to code). The proof is the
recorded command output, checked by controls rather than by a single
positive result:

- the pipeline: the same query fails with `search_pipeline=_none`
- the threshold: `k` without `min_score` lets the unrelated document back
  in, and a threshold just above the bill's score drops the bill
- the semantic path: the bill shares no words with "address proof", so only
  the neural sub-query can find it

0021 turns the positive result and the threshold control into an
integration test on the real resources.

## Performance Considerations

Two documents and a handful of queries on the dev stack; the embedding calls
run on the already deployed model. Nothing lasting is added.

## Migration Notes

None. Everything the spike creates is deleted in Phase 3; the model and the
ML Commons setting from 0009 stay. `make clean` removes all of it anyway.

## References

- Ticket: `meta/tickets/0012-radial-search-inside-hybrid-open-question-1.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Research: `meta/research/2026-12-01-search-api-architecture.md` (2.0, 2.2,
  2.4, 2.5, 4.3, 4.4, 7.3, open questions 1 and 2)
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`
- Precedent: `meta/plans/2026-12-06-0009-first-make-up-checks.md`,
  `meta/notes/2026-12-06-0009-first-make-up-checks.md`
- Follow-ups: 0013, 0017, 0018, 0021
