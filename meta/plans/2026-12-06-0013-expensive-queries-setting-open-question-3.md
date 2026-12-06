---
date: "2026-12-06T19:57:11+00:00"
type: plan
skill: create-plan
ticket: "0013"
status: complete
---

# 0013: Expensive Queries Setting (Open Question 3) Implementation Plan

## Overview

Answer design open question 3 by hand on the running dev stack: with
`search.allow_expensive_queries: false`, do the query shapes the design
uses still run? The shapes are the 4.2 client clauses (`term` on the
normalised `email`, `multi_match` with and without `fuzziness`, `match` on a
trigram subfield) and the 4.3 `hybrid` query with its nested `neural`
sub-query. Each shape is run twice: with the setting at its default (`true`)
as a baseline, then with it `false`. A `wildcard` and a `script` query show
that the setting is really in force. The proof goes in `meta/notes/`, the
dev stack's before and after state in `meta/validations/`. Then the design
records the answer, and a last phase fixes four documentation items left
open by 0012's review.

This is a spike: no app code and no tests (ticket drafting notes). Under
CLAUDE.md rule 3, **no phase is tested first**; every phase is checked by
commands. The before and after state goes in `meta/validations/`, and the
findings, with their commands and output, in `meta/notes/`. 0016 applies
the outcome and covers it with tests.

## Current State Analysis

Checked in WSL Ubuntu on 2026-12-06, while planning:

- The dev stack (`nevis`) is up: `opensearch` (3.10.1, Lucene 10.6.0) and
  `ollama` healthy, `api` running. `opensearch-knn`, `opensearch-ml` and
  `opensearch-neural-search` are installed (3.10.1.0).
- Cluster settings: only `plugins.ml_commons.only_run_on_ml_node: "false"`
  (persistent, from 0009). `search.allow_expensive_queries` is unset, so it
  has its default, `true` (`include_defaults=true`).
- MiniLM `1.0.2` is `DEPLOYED` as model `s1MdTKIBsNrceW0Dntz3`, 384
  dimensions.
- No ingest or search pipelines (`{}` for both), and only system indices:
  0012's spike resources were deleted, so the documents set-up is recreated
  from its notes (ticket assumption).

### Key Discoveries:

- **Every positive result must come from the shape under test only** (0012
  review, round 1 major 1 and round 2 minor 7). Each shape gets a query that
  no other clause could match, and a control that shows it:
  - `fuzzy`: "neviswelth" and "Jhon". The same `multi_match` without
    `fuzziness` returns nothing (control), so only fuzziness finds John Doe.
  - `infix`: "wealth" on `email.trigram`. "wealth" isn't an `email_parts`
    token (`john`, `doe`, `neviswealth`, `com`), so the `token` shape
    returns nothing for it (control).
  - `exact_email`: `JOHN.DOE@NEVISWEALTH.COM` in upper case, so the match
    needs the lowercase normaliser. `doe@neviswealth.com` returns nothing
    (control: it's an exact match, not a token match).
  - `hybrid`: "utility bill" against 0012's electricity bill (neural-only
    cosine 0.579, Lucene 0.7893). `2<75%` needs both terms and "utility"
    isn't in the bill, so `multi_match` alone returns nothing (control),
    and the bill can only come from the nested `neural` sub-query. The
    garden notes (cosine 0.0072) stay below the 0.675 radial cut.
  - The second client (Maria Garcia, `maria.garcia@harbourlane.co.uk`)
    shares no token, trigram or near-spelling with any query, so a shape
    that returns everyone shows up.
- **Two shapes prove the setting is in force.** OpenSearch, like
  Elasticsearch, rejects `wildcard` and `script` queries with the setting
  `false`. Both are named in 4.1 as what the setting guards against. Each
  returns John Doe in the baseline and must be rejected with the setting
  off; otherwise a "still runs" result means nothing.
- **Likely outcome: the `fuzzy` clause is rejected.** In Elasticsearch,
  `fuzziness` on `match`/`multi_match` goes through the same check as the
  `fuzzy` query (ticket context). If OpenSearch 3.10.1 does the same, one
  rejected clause fails the whole 4.2 `bool` query (one shard, so the error
  is the whole response). The spike runs the full four-clause query too, to
  show what the API would see.
- **The setting is cluster-wide and dynamic.** It's set `persistent`, as
  the startup check would, and restored by setting it to `null`, so
  `_cluster/settings` reads exactly as before (the key unset, default
  `true`), not as an explicit `true`.
- **The 0012 recording lessons** (review 1 findings 11 and 13, review 2
  findings 2, 9 and 10): every command is recorded as it ran, from the same
  script that ran it; every request body is real JSON, inline or in a named
  file shown in full; every Python filter is shown in full; each command has
  its `(exit N)`, under `pipefail`, so a failing `curl` isn't hidden by the
  filter; the `MODEL` lookup is recorded both Before and After.
- **`max_expansions`:** 4.2 says "capped" without a number. The spike uses
  10; the client query ticket (a later step) sets the real value. It doesn't
  affect whether the query is allowed.
- Precedent: 0012 (`meta/plans/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`,
  its notes, validation and `meta/prs/0012-radial-search-inside-hybrid-open-question-1.md`).

## Desired End State

- `meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
  answers both research questions: a table of each shape's result with the
  setting `true` and `false`, each backed by the commands and output, and,
  if a shape is rejected, the options with evidence and a recommendation. It
  holds the scratch client mapping that worked, for 0019.
- `meta/validations/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
  shows the dev stack before and after: the same cluster settings
  (`search.allow_expensive_queries` unset, default `true`), no `spike-*`
  resources, MiniLM `DEPLOYED`.
- The design marks open question 3 resolved (0013); 4.1's ⚠️ note is
  replaced by the answer; 1.2 row 2 is final. If a shape is blocked, the
  user's choice (drop the setting, or replace the clause) is in 4.1 or 4.2.
- Tickets 0011, 0012, 0014 and 0022 carry the four approved fixes from
  0012's review.

## What We're NOT Doing

- No app code, no JSON resource files, no tests. 0016 applies the setting
  (or not) as code; 0019 writes the client mapping; the client query is a
  later step.
- No full 2.1 client mapping: no `.prefix` fields, `description`,
  `social_links` or `url_parts`. Their queries are `multi_match`/`match`
  without fuzziness, the same types as the `token` shape. The scratch
  mapping has only what the shapes need (ticket technical notes).
- No tuning of boosts, `max_expansions` or `minimum_should_match`.
- No answer to 0016's open question on a setting already `true` at startup.
- No change to the ML Commons setting or the model, and nothing under the
  real resource names.
- No `simplify` run, PR walkthrough or ticket closing: the orchestrator does
  those.
- 0012's plan record (its review's item 10) is closed history and stays as
  it is.

## Implementation Approach

The agent runs every command in WSL Ubuntu from `/mnt/f/Nevis - Backend Home
Assignment`, through script files (`wsl -d Ubuntu -- bash <script>`),
against the dev stack's localhost port. Scripts and body files live in the
session scratchpad, not the repo.

Each script starts with `set -o pipefail`, `OS=http://127.0.0.1:9200`, and
a helper that prints the command as written, runs it in the same shell
(so `MODEL=$(…)` stays set) and prints its exit code, so the record is the
run:

```bash
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
```

The script's output is pasted into the notes and validation as it is.
`MODEL` is looked up by name at the start of each script that needs it,
with the recorded command.

**Filters** (in the scratchpad, shown in full in the notes):

`hits.py`, for every `_search`:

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

`models.py`, for the `MODEL` lookup:

```python
import json, sys
name = "huggingface/sentence-transformers/all-MiniLM-L6-v2"
hits = json.load(sys.stdin)["hits"]["hits"]
print(" ".join(h["_id"] for h in hits if h["_source"]["name"] == name and h["_source"]["model_state"] == "DEPLOYED"))
```

A rejected query is an expected outcome, so `hits.py` prints `ERROR` with
the HTTP status and exits 0; the printed line is the evidence.

**Plan commit** (on `ticket/0013-expensive-queries-setting-open-question-3`,
before any work): this plan only.

**Later commit points:** the notes and validation after Phase 4; the design
after Phase 5; the ticket fixes after Phase 6. Each is staged and returned
for the user's OK.

## Phase 1: Before State

### Overview

Record the dev stack's state before the spike touches it.

### Commands

```bash
run 'MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 models.py); echo $MODEL'
run 'curl -s $OS | python3 -c "import json,sys; print(json.load(sys.stdin)[\"version\"][\"number\"])"'
run 'curl -s "$OS/_cluster/settings?flat_settings=true"'
run 'curl -s "$OS/_cluster/settings?flat_settings=true&include_defaults=true" | python3 -c "import json,sys; d=json.load(sys.stdin); [print(k, s.get(\"search.allow_expensive_queries\")) for k, s in d.items()]"'
run 'curl -s $OS/_plugins/_ml/models/$MODEL | python3 -c "import json,sys; d=json.load(sys.stdin); print(d[\"name\"], d[\"model_state\"], d[\"model_config\"][\"embedding_dimension\"])"'
run 'curl -s "$OS/_cat/indices/spike-*?v"'
run 'curl -s $OS/_ingest/pipeline/spike-documents-ingest'
run 'curl -s $OS/_search/pipeline/spike-documents-hybrid'
```

**File**:
`meta/validations/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
(new). Front matter (`date`, `type: validation`, `ticket: "0013"`, `plan`),
title "0013: Expensive Queries Setting (Open Question 3) — Validation", a
header stating `OS`, `pipefail` and the two filters, then a "Before"
section with the output.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] `MODEL` is found; version `3.10.1`; MiniLM `DEPLOYED` with 384.
- [x] `_cluster/settings` shows only `only_run_on_ml_node`;
      `search.allow_expensive_queries` is `None` in `persistent` and
      `transient`, and `true` in `defaults`.
- [x] No `spike-*` index, and both pipeline lookups return `{}`.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

---

## Phase 2: Scratch Resources and the Baseline

### Overview

Create the scratch resources and run every shape and control with the
setting at its default. This proves each test pair finds what it should, so
a result in Phase 3 is meaningful.

### Definitions

**Documents side:** `ingest.json`, `search.json` and `index.json` exactly as
in "Definitions that worked" in
`meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
(`<MODEL>` filled in by the script), and `doc-1.json` (the electricity bill)
and `doc-2.json` (the garden notes) exactly as in its "The documents". The
notes refer to them there, not repeat them.

**`spike-clients.json`**, the scratch client index (design 2.0, 2.1, the
fields the shapes use):

```json
{
  "settings": {
    "number_of_shards": 1, "number_of_replicas": 0,
    "analysis": {
      "normalizer": {
        "email_lowercase": {"type": "custom", "filter": ["lowercase"]}
      },
      "tokenizer": {
        "email_parts": {"type": "pattern", "pattern": "[^\\p{L}\\p{N}]+"},
        "trigram": {"type": "ngram", "min_gram": 3, "max_gram": 3}
      },
      "analyzer": {
        "email_parts": {"type": "custom", "tokenizer": "email_parts",
                        "filter": ["lowercase", "asciifolding"]},
        "name_text": {"type": "custom", "tokenizer": "standard",
                      "filter": ["lowercase", "asciifolding"]},
        "trigram": {"type": "custom", "tokenizer": "trigram",
                    "filter": ["lowercase", "asciifolding"]}
      }
    }
  },
  "mappings": {
    "dynamic": "strict",
    "_meta": {"schema_version": 1},
    "properties": {
      "id": {"type": "keyword"},
      "first_name": {"type": "text", "analyzer": "name_text", "copy_to": "full_name"},
      "last_name": {"type": "text", "analyzer": "name_text", "copy_to": "full_name"},
      "full_name": {"type": "text", "analyzer": "name_text",
                    "fields": {"trigram": {"type": "text", "analyzer": "trigram"}}},
      "email": {"type": "keyword", "normalizer": "email_lowercase",
                "fields": {
                  "parts": {"type": "text", "analyzer": "email_parts"},
                  "trigram": {"type": "text", "analyzer": "trigram"}}}
    }
  }
}
```

If 3.10.1 rejects it, the agent records the error, makes the smallest
change that works, and says so in the notes.

**Clients** (saved with `PUT spike-clients/_create/<id>?refresh=wait_for`,
`id` in the body equal to the path):

| ID | Body |
|---|---|
| `00000000-0000-4000-8000-000000000101` | `{"id": "00000000-0000-4000-8000-000000000101", "first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com"}` |
| `00000000-0000-4000-8000-000000000102` | `{"id": "00000000-0000-4000-8000-000000000102", "first_name": "Maria", "last_name": "Garcia", "email": "maria.garcia@harbourlane.co.uk"}` |

### Shapes and controls

All against `spike-clients` except S5 and C5. Each runs as
`run 'curl -s -XPOST $OS/<index>/_search -H "Content-Type: application/json" -d @<file> | python3 hits.py'`,
with the body file named after its label and shown in full in the notes.

| Label | Body | Baseline expected |
|---|---|---|
| S1 `exact_email` | `{"query": {"term": {"email": {"value": "JOHN.DOE@NEVISWEALTH.COM", "_name": "exact_email"}}}}` | John only |
| C1 | `{"query": {"term": {"email": {"value": "doe@neviswealth.com", "_name": "exact_email"}}}}` | none |
| S2 `token` | `{"query": {"multi_match": {"query": "NevisWealth", "fields": ["email.parts", "full_name", "first_name", "last_name"], "operator": "and", "_name": "token"}}}` | John only |
| S3a `fuzzy` | `{"query": {"multi_match": {"query": "neviswelth", "fields": ["email.parts", "full_name"], "operator": "and", "fuzziness": "AUTO", "prefix_length": 1, "max_expansions": 10, "_name": "fuzzy"}}}` | John only |
| S3b `fuzzy` | as S3a, `"query": "Jhon"` | John only |
| C3a, C3b | S3a and S3b without `fuzziness`, `prefix_length` and `max_expansions` | none |
| S4 `infix` | `{"query": {"match": {"email.trigram": {"query": "wealth", "operator": "and", "_name": "infix"}}}}` | John only |
| C4 | S2 with `"query": "wealth"` | none |
| S5 `hybrid` | the 4.3 query for "utility bill": `{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "utility bill", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}, {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "utility bill", "min_score": 0.675}}}}}]}}}` on `spike-documents` | the bill only |
| C5 | `{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"multi_match": {"query": "utility bill", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}}` on `spike-documents` | none |
| S6 full client query | `{"query": {"bool": {"should": [<S1, S2, S3a, S4 clauses with "query"/"value" set to "neviswelth">], "minimum_should_match": 1}}}`, written out in full | John only, `matched_queries` `fuzzy` |
| L1 `wildcard` | `{"query": {"wildcard": {"email": {"value": "*wealth*"}}}}` | John only |
| L2 `script` | `{"query": {"bool": {"filter": {"script": {"script": {"source": "doc['email'].value.contains('wealth')"}}}}}}` | John only |

S5 needs no pipeline named and no `model_id`: the index's default search
pipeline supplies it (0012).

### Commands (setup)

```bash
run 'curl -s -XPUT $OS/_ingest/pipeline/spike-documents-ingest -H "Content-Type: application/json" -d @ingest.json'
run 'curl -s -XPUT $OS/_search/pipeline/spike-documents-hybrid -H "Content-Type: application/json" -d @search.json'
run 'curl -s -XPUT $OS/spike-documents -H "Content-Type: application/json" -d @index.json'
run 'curl -s -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000001?refresh=wait_for" -H "Content-Type: application/json" -d @doc-1.json'
run 'curl -s -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000002?refresh=wait_for" -H "Content-Type: application/json" -d @doc-2.json'
run 'curl -s -XPUT $OS/spike-clients -H "Content-Type: application/json" -d @spike-clients.json'
run 'curl -s -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000101?refresh=wait_for" -H "Content-Type: application/json" -d @client-1.json'
run 'curl -s -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000102?refresh=wait_for" -H "Content-Type: application/json" -d @client-2.json'
```

then the table, in order.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] Every create returns `acknowledged: true` or `"result":"created"`.
- [x] Every shape and control gives its "Baseline expected" result, with
      `shards_failed 0`.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**If a baseline result is wrong** (a control matches, or a shape misses),
the pair proves nothing. The agent records it, changes the pair (not the
shape), runs the baseline again and notes the change. Phase 3 starts only
once every row matches.

---

## Phase 3: With the Setting `false`, and the Notes

### Overview

Turn the setting off, run every shape again, and write the notes.

### Commands

```bash
run 'curl -s -XPUT $OS/_cluster/settings -H "Content-Type: application/json" -d "{\"persistent\": {\"search.allow_expensive_queries\": false}}"'
run 'curl -s "$OS/_cluster/settings?flat_settings=true"'
```

then S1, S2, S3a, S3b, S4, S5, S6, L1 and L2 again, with the same body
files. The controls aren't repeated: they show the pairs are clean, which
doesn't depend on the setting.

**Other calls the startup check and the API make**, with the setting off:

- The `MODEL` lookup from Phase 1 (0016's step 3 searches ML Commons).
- A third document saved through the ingest pipeline (its `script`
  processor and `text_embedding`), as the API does on every upload:
  `doc-3.json` = `{"id": "00000000-0000-4000-8000-000000000003", "client_id": "11111111-1111-4111-8111-111111111111", "title": "Write check", "content": "Saved while search.allow_expensive_queries is false.", "summary": "A fixed summary sentence for the spike.", "created_at": "2026-12-06T00:00:00Z"}`,
  then read back with
  `run 'curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000003 | python3 -c "import json,sys; s=json.load(sys.stdin)[\"_source\"]; print(\"chunks\", len(s[\"embedding_chunks\"]), \"vectors\", len(s[\"embedding_chunks_vector\"]), \"lengths\", [len(v[\"knn\"]) for v in s[\"embedding_chunks_vector\"]])"'`.

**Only if a shape the design uses is rejected** (research question 2):

- S6 without the rejected clause (written out in full), to show the rest of
  the query runs.
- If `fuzzy` is rejected, the obvious replacement within the setting: a
  trigram match with a share of fragments instead of all,
  `{"query": {"multi_match": {"query": "<q>", "fields": ["email.trigram", "full_name.trigram"], "minimum_should_match": "75%", "_name": "fuzzy_trigram"}}}`,
  for "neviswelth" and "Jhon". ("jhon" and "john" share no trigram, so the
  second is expected to miss: that's the evidence for the options.)

### Notes file

**File**:
`meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
(new). Front matter (`date`, `type: note`, `ticket: "0013"`, `plan`).

- **Summary:** both answers, a table (shape, design reference, baseline,
  setting `false`), and the verdict. A header paragraph gives `OS`,
  `pipefail`, the `run` helper, and where the bodies are.
- **1. Which shapes run:** the commands and output, baseline then `false`,
  including L1/L2 and the other calls.
- **2. Options** (if a shape is rejected): for each option, what changes
  (design sections, tickets), what it costs and what it protects; then the
  agent's recommendation. The options are at least:
  - **Drop the setting.** 1.2 row 2 keeps only the ML Commons setting.
    4.1's protection against expensive query types becomes "by
    construction": the query builders only emit `term`, `match`,
    `multi_match`, `nested`, `neural` and `hybrid`, and their unit tests
    (7.1) check the clause types. The risk left is a future change that
    adds an expensive type and a test that allows it.
  - **Keep the setting and replace the rejected clause**, with the measured
    replacement (if any) and which design examples it loses (4.2,
    7.3: "neviswelth", "Jhon").
  - The provisional recommendation, if only `fuzzy` is rejected and the
    trigram replacement misses "Jhon": drop the setting, since typo
    tolerance is a design feature with examples in 4.2 and 7.3, and the
    setting only backs up what the query builders already guarantee. The
    notes give the final recommendation from the evidence.
- **Scratch client mapping that worked:** `spike-clients.json` as applied,
  for 0019.
- **Bodies and filters:** every body file and both filters, in full.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] The setting reads back as `"search.allow_expensive_queries":"false"`
      in `persistent`.
- [x] L1 and L2 are rejected, with an error naming
      `search.allow_expensive_queries` (the setting is in force).
- [x] Every shape S1–S6 has a recorded result: hits, or the error.
- [x] The `MODEL` lookup and the third document's write and read-back have
      recorded results.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**If L1 or L2 still runs**, the setting isn't in force and the other
results mean nothing: the agent records it and stops to raise it before
Phase 4.

---

## Phase 4: Restore, Clean Up and After State

### Overview

Put the setting back as it was, delete what the spike created, and record
the state, which should match Phase 1.

### Commands

```bash
run 'curl -s -XPUT $OS/_cluster/settings -H "Content-Type: application/json" -d "{\"persistent\": {\"search.allow_expensive_queries\": null}}"'
run 'curl -s -XDELETE $OS/spike-clients'
run 'curl -s -XDELETE $OS/spike-documents'
run 'curl -s -XDELETE $OS/_search/pipeline/spike-documents-hybrid'
run 'curl -s -XDELETE $OS/_ingest/pipeline/spike-documents-ingest'
```

then the eight Phase 1 commands, `MODEL` lookup first, under an "After"
section in the validation file. The setting is restored first, so a failed
delete can't leave the cluster with it off; the documents index goes before
the pipelines it names.

### Success Criteria:

#### Automated Verification (agent runs, output recorded):

- [x] The restore and the four deletes return `acknowledged: true`.
- [x] The After output matches the Before output: the same
      `_cluster/settings`, `search.allow_expensive_queries` `true` only in
      `defaults`, no `spike-*` resources, the same `MODEL` `DEPLOYED` with
      384.

#### Manual Verification:

- None; reviewed in the PR walkthrough.

**If a shape the design uses was rejected**, the agent stops here and
returns `QUESTIONS:` to the orchestrator: the user chooses between dropping
the setting and replacing the clause (ticket acceptance criteria), with the
notes' options and recommendation. Phase 5 follows the choice.

---

## Phase 5: Design

### Overview

Record the answer in the design.

### Changes Required:

**File**: `meta/research/2026-12-01-search-api-architecture.md`

**In every case:**

- **Open question 3** (line 1411): "Resolve by" becomes **Resolved
  (0013):** with a one-line answer and the notes path, in the style of
  questions 1, 4 and 6.

**If no shape the design uses is rejected:**

- **1.2, row 2** (line 168): drop "subject to open question 3" (keep
  "(4.1)").
- **4.1, "Expensive query types"** (line 496): replace the ⚠️ sentence with:
  checked in 0013 with OpenSearch 3.10.1: every query type the design uses
  runs with the setting on, and `wildcard` and `script` queries are
  rejected. Notes path.

**If the user drops the setting:**

- **1.2, row 2:** only the ML Commons setting.
- **4.1, "Expensive query types":** the protection is by construction (the
  builders' clause types, unit-tested in 7.1); the setting was dropped
  because it rejects `<the shape>` (0013), with the notes path.
- **Tickets that assume the setting** (rule 7, part of the user's choice):
  0016's Summary, Context and its third open question, and 0021's Summary
  ("with the expensive-queries setting as 0016 applies it"), drop the
  setting. 0016's technical note on the dropped setting becomes the plain
  statement.

**If the user keeps the setting and replaces the clause:**

- **1.2, row 2:** drop "subject to open question 3".
- **4.2:** the `fuzzy` row (line 511) and the `fuzziness: AUTO` bullet
  (lines 517–519) describe the replacement and what it doesn't cover.
- **4.1, "Expensive query types":** the ⚠️ sentence becomes the answer, and
  says the clause was replaced (4.2).
- **7.3:** the "neviswelth" (typo) example is kept or changed to match the
  replacement.

### Success Criteria:

#### Automated Verification:

- [x] `grep -n 'Resolved (0013)' meta/research/2026-12-01-search-api-architecture.md`
      finds the open question 3 row.
- [x] `grep -n 'subject to open question 3\|still work with it on' meta/research/2026-12-01-search-api-architecture.md`
      finds nothing (1.2 row 2 and the 4.1 ⚠️ note are gone).
- [x] `grep -n 'Expensive query types' meta/research/2026-12-01-search-api-architecture.md`
      shows a row with no ⚠️ and with the notes path.

#### Manual Verification:

- [x] The user reads the notes and the design change in the PR walkthrough.

---

## Phase 6: Documentation Fixes from 0012's Review

### Overview

Four items left open by 0012's review, approved by the user (rule 7).

### Changes Required:

#### 1. Ticket 0012: Blocks (review 1, item 14)

**File**: `meta/tickets/0012-radial-search-inside-hybrid-open-question-1.md`

- Line 69: `- Blocks: 0013, 0017, 0018` → `- Blocks: 0013, 0017, 0018, 0022`.

#### 2. Epic 0011: step 1 also spikes the brief's example (review 1, item 15)

**File**: `meta/tickets/0011-step-1-search-engine-foundations.md`

- **Summary** (line 22): "Answer open questions 1 and 3 by hand against the
  dev stack, then build the startup check" → "Answer open questions 1 and 3
  by hand against the dev stack, and spike the brief's "address proof"
  example (0022), then build the startup check".
- **Context** (lines 33–34): "Question 2 needs the synthetic dataset (7.4)
  and belongs to a later step." → "0022 then spikes the brief's "address
  proof" example, raised by 0012, before 0016–0018, since each of its
  candidates changes what they build. Question 2's calibration needs the
  synthetic dataset (7.4) and belongs to a later step."
- **Requirements** (line 38): add a bullet after the first: "The brief's
  "address proof" example is spiked by hand (0022), and the design records
  the user's choice of candidate."
- **Acceptance criteria** (line 58): "Open questions 1 and 3 are marked
  resolved in the design." → "Open questions 1 and 3 are marked resolved in
  the design, and it records the choice for the brief's "address proof"
  example (0022)."

#### 3. Epic 0011: References (review 1, item 18)

- **References → Notes** (line 121): add
  `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
  and `meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md`.

#### 4. Ticket 0014: blocked by 0022 (review 2, item 5)

**Files**: `meta/tickets/0014-settings-and-configuration-validation.md`,
`meta/tickets/0022-brief-address-proof-example.md`

Decision: 0014 is blocked by 0022. It sets the `EMBEDDING_MODEL_NAME` and
`EMBEDDING_MODEL_VERSION` defaults, which 0022's candidate 2 would change,
and the epic order already puts 0022 first.

- 0014, **Dependencies** (line 59): `- Blocked by: 0013` → `- Blocked by:
  0013, 0022`.
- 0014, **Drafting Notes** (lines 76–77): "Blocked by 0013 only so that both
  spikes come first (decided with the user); it doesn't depend on their
  answers." → "Blocked by 0013 and 0022 so that the spikes (0012, 0013,
  0022) come first (decided with the user). Only its embedding-model
  defaults depend on an answer: 0022's, if it changes the model."
- 0022, **Dependencies** (line 70): `- Blocks: 0016, 0017, 0018; …` →
  `- Blocks: 0014, 0016, 0017, 0018; …`, so the links stay symmetric.

### Success Criteria:

#### Automated Verification:

- [x] `grep -n 'Blocks: 0013, 0017, 0018, 0022' meta/tickets/0012-*.md`
      matches.
- [x] `grep -n '(0022)' meta/tickets/0011-*.md` matches the Summary, the
      Requirements bullet and the acceptance criterion;
      `grep -n 'notes/2026-12-06-001[23]' meta/tickets/0011-*.md` matches
      both notes in References.
- [x] `grep -n 'Blocked by: 0013, 0022' meta/tickets/0014-*.md` and
      `grep -n 'Blocks: 0014, 0016' meta/tickets/0022-*.md` match;
      `grep -n 'both spikes' meta/tickets/0014-*.md` finds nothing.
- [x] `make check` passes (only `meta/` changed).
- [x] `git status --porcelain` shows only: the notes, the validation, the
      design, tickets 0011, 0012, 0014 and 0022, and, if the user dropped
      the setting, 0016 and 0021.

#### Manual Verification:

- [x] The user reviews the wording in the PR walkthrough.

---

## Testing Strategy

No tests: a spike with no code (rule 3 applies to code). The proof is the
recorded output, checked by controls rather than one positive result:

- **Each pair is clean:** every shape finds John Doe (or the bill) in the
  baseline, and its control, the same query without the feature under test,
  finds nothing. So a hit with the setting off comes from that shape.
- **The setting is in force:** `wildcard` and `script` run in the baseline
  and are rejected with it off.
- **The composed query:** S6 shows what the API would get from the full
  client query, not just from each clause alone.
- **The state is restored:** the After output matches the Before.

0016 tests the setting as code (or its absence, if dropped).

## Performance Considerations

Three documents, three clients and about thirty requests on the dev stack.
The setting is off for a few minutes, on a local cluster nothing else uses.

## Migration Notes

None. Everything is restored or deleted in Phase 4; `make clean` removes all
of it anyway.

## References

- Ticket: `meta/tickets/0013-expensive-queries-setting-open-question-3.md`
- Epic: `meta/tickets/0011-step-1-search-engine-foundations.md`
- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 2.1,
  4.1, 4.2, 4.3, 7.1, 7.3, open question 3)
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Precedent: `meta/plans/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`,
  `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`,
  `meta/validations/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`,
  `meta/prs/0012-radial-search-inside-hybrid-open-question-1.md`,
  `meta/reviews/prs/0012-radial-search-inside-hybrid-open-question-1-review-1.md`,
  `meta/reviews/prs/0012-radial-search-inside-hybrid-open-question-1-review-2.md`
- Follow-ups: 0016, 0019, 0021
