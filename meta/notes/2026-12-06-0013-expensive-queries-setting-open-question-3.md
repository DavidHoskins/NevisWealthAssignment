---
date: "2026-12-06"
type: note
ticket: "0013"
plan: meta/plans/2026-12-06-0013-expensive-queries-setting-open-question-3.md
---

# 0013: Expensive Queries Setting (Open Question 3)

## Summary

1. **Which shapes run with `search.allow_expensive_queries: false`?** The
   `term`, the `multi_match` without `fuzziness` and the trigram `match` run.
   Two shapes the design uses are rejected: the `multi_match` with
   `fuzziness` (`[fuzzy] queries cannot be executed ...`) and the 4.3
   `hybrid` query, because of its `nested` sub-query (`[joining] queries
   cannot be executed ...`). `hybrid` itself runs; `nested` is rejected
   whatever it wraps. One rejected clause fails the whole 4.2 client query.
   `wildcard` and `script` are rejected too, so the setting was in force.
   The `MODEL` lookup and a document saved through the ingest pipeline work.
2. **Options:** drop the setting, or keep it and replace both clauses. The
   fuzzy clause has a partial replacement (a trigram match finds
   "neviswelth" but not "Jhon"). The nested clause has none that runs on the
   current documents index: a `neural` query on the nested field without
   `nested` returns nothing, with the setting on or off. Keeping the setting
   means redesigning how documents store their vectors (2.2, 2.5, 4.3).

| Shape | Design | Baseline (`true`) | Setting `false` |
|---|---|---|---|
| S1 `exact_email`: `term` on `email` | 4.2 | John only | John only |
| S2 `token`: `multi_match` | 4.2 | John only | John only |
| S3a `fuzzy`: `multi_match` + `fuzziness`, "neviswelth" | 4.2 | John only | rejected: `[fuzzy]` |
| S3b `fuzzy`, "Jhon" | 4.2 | John only | rejected: `[fuzzy]` |
| S4 `infix`: `match` on `email.trigram` | 4.2 | John only | John only |
| S5 `hybrid` with nested `neural` | 4.3 | the bill only | rejected: `[joining]` |
| S6 full client query (S1–S4 in one `bool`) | 4.2 | John only, via `fuzzy` | rejected: `[fuzzy]` |
| L1 `wildcard` | 4.1 | John only | rejected: `[wildcard]` |
| L2 `script` | 4.1 | John only | rejected: `[script]` |
| `MODEL` lookup (ML Commons search) | 0016 | runs | runs |
| Upload through the ingest pipeline | 2.4 | runs | runs: 1 chunk, 384 values |

**Verdict:** the setting blocks two query types the design depends on:
typo tolerance (4.2) and chunk-level semantic search (4.3).
**Recommendation: drop the setting** (section 2).

Commands run in WSL Ubuntu, against the dev stack (`nevis`), from the
scratch directory that holds the request bodies and filters
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s13`).
Every script starts with:

```bash
set -o pipefail
cd /mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s13
OS=http://127.0.0.1:9200
run() { printf '$ %s\n' "$1"; eval "$1"; printf '\n(exit %s)\n\n' "$?"; }
```

and every block below is a script's output, pasted as it is. Each `_search`
goes through `hits.py`, which prints a rejected query as `ERROR <status>
<root causes>` and exits 0. Every body file and both filters are under
"Bodies and filters".

## 1. Which shapes run

### Baseline: set-up and every shape with the setting at its default

The ingest pipeline was rejected as written in 0012's notes: their
"Definitions that worked" showed (since corrected) the `script` processor as `'\\n\\n'` (JSON),
which Painless reads as `'\n\n'`, an invalid escape in a single-quoted
string. What 0012 really applied was `'\n\n'` in JSON, a real newline
character inside the Painless string. The documents were then rejected
because the pipeline didn't exist. The client side and the client shapes
were not affected.

```
$ MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 models.py); echo $MODEL
s1MdTKIBsNrceW0Dntz3

(exit 0)

$ sed "s/<MODEL>/$MODEL/" ingest.json > ingest.run.json && sed "s/<MODEL>/$MODEL/" search.json > search.run.json && grep -c "$MODEL" ingest.run.json search.run.json
ingest.run.json:1
search.run.json:1

(exit 0)

$ curl -s -XPUT $OS/_ingest/pipeline/spike-documents-ingest -H "Content-Type: application/json" -d @ingest.run.json
{"error":{"root_cause":[{"type":"script_exception","reason":"compile error","processor_type":"script","script_stack":["... ing_source = ctx.title + '\\n\\n' + ctx.content","                             ^---- HERE"],"script":"ctx.embedding_source = ctx.title + '\\n\\n' + ctx.content","lang":"painless","position":{"offset":35,"start":10,"end":55}}],"type":"script_exception","reason":"compile error","processor_type":"script","script_stack":["... ing_source = ctx.title + '\\n\\n' + ctx.content","                             ^---- HERE"],"script":"ctx.embedding_source = ctx.title + '\\n\\n' + ctx.content","lang":"painless","position":{"offset":35,"start":10,"end":55},"caused_by":{"type":"illegal_argument_exception","reason":"unexpected character ['\\n]. The only valid escape sequences in strings starting with ['] are [\\\\] and [\\'].","caused_by":{"type":"lexer_no_viable_alt_exception","reason":null}}},"status":400}
(exit 0)

$ curl -s -XPUT $OS/_search/pipeline/spike-documents-hybrid -H "Content-Type: application/json" -d @search.run.json
{"acknowledged":true}
(exit 0)

$ curl -s -XPUT $OS/spike-documents -H "Content-Type: application/json" -d @index.json
{"acknowledged":true,"shards_acknowledged":true,"index":"spike-documents"}
(exit 0)

$ curl -s -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000001?refresh=wait_for" -H "Content-Type: application/json" -d @doc-1.json
{"error":{"root_cause":[{"type":"illegal_argument_exception","reason":"pipeline with id [spike-documents-ingest] does not exist"}],"type":"illegal_argument_exception","reason":"pipeline with id [spike-documents-ingest] does not exist"},"status":400}
(exit 0)

$ curl -s -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000002?refresh=wait_for" -H "Content-Type: application/json" -d @doc-2.json
{"error":{"root_cause":[{"type":"illegal_argument_exception","reason":"pipeline with id [spike-documents-ingest] does not exist"}],"type":"illegal_argument_exception","reason":"pipeline with id [spike-documents-ingest] does not exist"},"status":400}
(exit 0)

$ curl -s -XPUT $OS/spike-clients -H "Content-Type: application/json" -d @spike-clients.json
{"acknowledged":true,"shards_acknowledged":true,"index":"spike-clients"}
(exit 0)

$ curl -s -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000101?refresh=wait_for" -H "Content-Type: application/json" -d @client-1.json
{"_index":"spike-clients","_id":"00000000-0000-4000-8000-000000000101","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":0,"_primary_term":1}
(exit 0)

$ curl -s -XPUT "$OS/spike-clients/_create/00000000-0000-4000-8000-000000000102?refresh=wait_for" -H "Content-Type: application/json" -d @client-2.json
{"_index":"spike-clients","_id":"00000000-0000-4000-8000-000000000102","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":1,"_primary_term":1}
(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s1.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 1.0 | exact_email

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @c1.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s2.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 0.33007008 | token

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s3a.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 0.29706308 | fuzzy

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s3b.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 0.24755257 | fuzzy

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @c3a.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @c3b.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s4.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 1.3253291 | infix

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @c4.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @s5.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @c5.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s6.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 0.29706308 | fuzzy

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @l1.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 1.0 | 

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @l2.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 0.0 | 

(exit 0)

```

The smallest change: the JSON escape fixed to `'\n\n'` (as 0012 applied
it), the pipeline put again, then the two documents, which the index
already names. The read-back shows the title and content joined by two
newlines. S5 and C5 were then run again; the other rows above don't use the
documents.

```
$ MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 models.py); echo $MODEL
s1MdTKIBsNrceW0Dntz3

(exit 0)

$ python3 -c "import pathlib; p = pathlib.Path(\"ingest.json\"); p.write_text(p.read_text().replace(2 * chr(92) + \"n\", chr(92) + \"n\"))" && grep script ingest.json
  "description": "documents-ingest v1",
    {"script": {"source": "ctx.embedding_source = ctx.title + '\n\n' + ctx.content"}},

(exit 0)

$ sed "s/<MODEL>/$MODEL/" ingest.json > ingest.run.json && grep -c "$MODEL" ingest.run.json
1

(exit 0)

$ curl -s -XPUT $OS/_ingest/pipeline/spike-documents-ingest -H "Content-Type: application/json" -d @ingest.run.json
{"acknowledged":true}
(exit 0)

$ curl -s -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000001?refresh=wait_for" -H "Content-Type: application/json" -d @doc-1.json
{"_index":"spike-documents","_id":"00000000-0000-4000-8000-000000000001","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":0,"_primary_term":1}
(exit 0)

$ curl -s -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000002?refresh=wait_for" -H "Content-Type: application/json" -d @doc-2.json
{"_index":"spike-documents","_id":"00000000-0000-4000-8000-000000000002","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":1,"_primary_term":1}
(exit 0)

$ curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000001 | python3 -c "import json,sys; s=json.load(sys.stdin)[\"_source\"]; print(\"chunks\", len(s[\"embedding_chunks\"]), \"vectors\", len(s[\"embedding_chunks_vector\"]), \"lengths\", [len(v[\"knn\"]) for v in s[\"embedding_chunks_vector\"]], \"embedding_source\", \"embedding_source\" in s, \"starts\", repr(s[\"embedding_chunks\"][0][:40]))"
chunks 1 vectors 1 lengths [384] embedding_source False starts 'Electricity bill, March 2026\n\nNorthgrid '

(exit 0)

$ curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000002 | python3 -c "import json,sys; s=json.load(sys.stdin)[\"_source\"]; print(\"chunks\", len(s[\"embedding_chunks\"]), \"vectors\", len(s[\"embedding_chunks_vector\"]), \"lengths\", [len(v[\"knn\"]) for v in s[\"embedding_chunks_vector\"]], \"embedding_source\", \"embedding_source\" in s, \"starts\", repr(s[\"embedding_chunks\"][0][:40]))"
chunks 3 vectors 3 lengths [384, 384, 384] embedding_source False starts 'Garden maintenance notes\n\nTrim the beech'

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @s5.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 0.7 | 

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @c5.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

```

Every row matches the plan's "Baseline expected": each shape finds John Doe
(or the bill), and each control (C1, C3a, C3b, C4, C5) finds nothing, so a
hit can only come from the shape under test. S6 finds John only through
`fuzzy`.

### With the setting `false`

```
$ curl -s -XPUT $OS/_cluster/settings -H "Content-Type: application/json" -d "{\"persistent\": {\"search.allow_expensive_queries\": false}}"
{"acknowledged":true,"persistent":{"search":{"allow_expensive_queries":"false"}},"transient":{}}
(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false","search.allow_expensive_queries":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s1.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 1.0 | exact_email

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s2.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 0.33007008 | token

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s3a.json | python3 hits.py
ERROR 400 [{"type": "exception", "reason": "[fuzzy] queries cannot be executed when 'search.allow_expensive_queries' is set to false."}]

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s3b.json | python3 hits.py
ERROR 400 [{"type": "exception", "reason": "[fuzzy] queries cannot be executed when 'search.allow_expensive_queries' is set to false."}]

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s4.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 1.3253291 | infix

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @s5.json | python3 hits.py
ERROR 400 [{"type": "exception", "reason": "[joining] queries cannot be executed when 'search.allow_expensive_queries' is set to false."}]

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s6.json | python3 hits.py
ERROR 400 [{"type": "exception", "reason": "[fuzzy] queries cannot be executed when 'search.allow_expensive_queries' is set to false."}]

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @l1.json | python3 hits.py
ERROR 400 [{"type": "exception", "reason": "[wildcard] queries cannot be executed when 'search.allow_expensive_queries' is set to false."}]

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @l2.json | python3 hits.py
ERROR 400 [{"type": "exception", "reason": "[script] queries cannot be executed when 'search.allow_expensive_queries' is set to false."}]

(exit 0)

$ MODEL=$(curl -s -XPOST $OS/_plugins/_ml/models/_search -H "Content-Type: application/json" -d "{\"size\":100,\"query\":{\"bool\":{\"must_not\":{\"exists\":{\"field\":\"chunk_number\"}}}},\"_source\":[\"name\",\"model_state\"]}" | python3 models.py); echo $MODEL
s1MdTKIBsNrceW0Dntz3

(exit 0)

$ curl -s -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000003?refresh=wait_for" -H "Content-Type: application/json" -d @doc-3.json
{"_index":"spike-documents","_id":"00000000-0000-4000-8000-000000000003","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":2,"_primary_term":1}
(exit 0)

$ curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000003 | python3 -c "import json,sys; s=json.load(sys.stdin)[\"_source\"]; print(\"chunks\", len(s[\"embedding_chunks\"]), \"vectors\", len(s[\"embedding_chunks_vector\"]), \"lengths\", [len(v[\"knn\"]) for v in s[\"embedding_chunks_vector\"]])"
chunks 1 vectors 1 lengths [384]

(exit 0)

```

L1 and L2 are rejected, so the setting is in force. S1, S2 and S4 return
exactly their baseline results. S3a, S3b and S6 fail on `[fuzzy]`, S5 on
`[joining]`, each with HTTP 400, so the API would get an error for every
client search and every document search, not fewer hits. The `MODEL`
lookup and the third document (saved through the ingest pipeline's
`script`, `text_chunking` and `text_embedding` processors) work.

## 2. Options

### Measurements, with the setting still `false`

What runs without the rejected clauses, and what could replace them. These
go beyond the plan where noted.

```
$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false","search.allow_expensive_queries":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @s6-without-fuzzy.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @ft-a.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000101 | john.doe@neviswealth.com | 1.9879936 | fuzzy_trigram

(exit 0)

$ curl -s -XPOST $OS/spike-clients/_search -H "Content-Type: application/json" -d @ft-b.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-nested-match-all.json | python3 hits.py
ERROR 400 [{"type": "exception", "reason": "[joining] queries cannot be executed when 'search.allow_expensive_queries' is set to false."}]

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-nested-neural.json | python3 hits.py
ERROR 400 [{"type": "exception", "reason": "[joining] queries cannot be executed when 'search.allow_expensive_queries' is set to false."}]

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-hybrid-lexical.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-hybrid-neural-direct.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-neural-direct-scores.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

```

- `s6-without-fuzzy.json` (plan): the rest of the client query runs, but
  returns nothing for "neviswelth": only `fuzzy` found it.
- `ft-a.json`, `ft-b.json` (plan): the trigram replacement finds
  "neviswelth" but not "Jhon" ("jhon" and "john" share no trigram, so no
  `minimum_should_match` can help).
- `h-nested-match-all.json`, `h-nested-neural.json` (beyond the plan):
  `nested` is rejected whatever it wraps, so the block is on `nested`, not
  on `neural`.
- `h-hybrid-lexical.json` (beyond the plan): `hybrid` with only the
  lexical sub-query runs, with no hits ("utility bill" has no lexical
  match). With a hit, one sub-query fails on the pipeline's weights; see
  below.
- `h-hybrid-neural-direct.json`, `h-neural-direct-scores.json` (beyond the
  plan): a `neural` query on `embedding_chunks_vector.knn` without
  `nested` runs but finds nothing.

A `hybrid` query with one sub-query fails on the search pipeline's two
weights (not on the setting), so `hybrid` itself was checked with two
non-nested sub-queries instead (beyond the plan):

```
$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false","search.allow_expensive_queries":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-hybrid-lexical-pos.json | python3 hits.py
ERROR 400 []

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-neural-direct-k.json | python3 hits.py
total 0 shards_failed 0

(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-neural-direct-k.json
{"took":28,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":0,"relation":"eq"},"max_score":null,"hits":[]}}
(exit 0)

```

```
$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-hybrid-lexical-pos.json
{"error":{"root_cause":[],"type":"search_phase_execution_exception","reason":"The phase has failed","phase":"query","grouped":true,"failed_shards":[],"caused_by":{"type":"illegal_argument_exception","reason":"number of weights [2] must match number of sub-queries [1] in hybrid query"}},"status":400}
(exit 0)

```

```
$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false","search.allow_expensive_queries":"false"},"transient":{}}
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H "Content-Type: application/json" -d @h-hybrid-two-lexical.json | python3 hits.py
total 1 shards_failed 0
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 1.0 | 

(exit 0)

```

`hybrid` runs with the setting off; a `neural` query on the nested field
without `nested`, even with `k: 10`, finds nothing at all.

The same three document queries with the setting restored, run between the
restore and the deletes (beyond the plan; the first lines of the After
script, recorded in full in the validation):

```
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
```

The nested query returns the bill with the Lucene score 0.7893356, as in
0012. Without `nested`, nothing comes back with the setting on either, so
querying the nested vectors directly is not a replacement in 3.10.1.

### The options

**A. Drop the setting.**

- Changes: 1.2 row 2 keeps only the ML Commons setting. 4.1's "Expensive
  query types" says the protection is by construction: the query builders
  only emit `term`, `match`, `multi_match`, `nested`, `neural` and
  `hybrid`, and their unit tests (7.1) check the clause types; the setting
  was dropped because it rejects `fuzziness` and `nested` (this note).
  Tickets 0016 (Summary, Context, third open question, the technical note)
  and 0021 (Summary) drop the setting.
- Costs: no cluster-level guard. The risk left is a future change that
  adds an expensive query type together with a test that allows it.
- Protects: the design as it stands: typo tolerance with the 4.2 and 7.3
  examples ("neviswelth", "Jhon"), and the chunk-level radial search
  that 0012 proved.

**B. Keep the setting and replace both clauses.**

- `fuzzy` → the trigram match with `minimum_should_match: 75%`
  (`ft-a.json`). Changes 4.2's `fuzzy` row and `fuzziness: AUTO` bullet and
  7.3's typo example. Loses transpositions and short-word typos: "Jhon"
  finds nothing.
- `nested` → no replacement on the current index. `nested` is rejected
  whatever it wraps, and the `neural` query without it finds nothing. The
  documents index would have to stop storing chunks as nested objects:
  either one vector per document (losing the chunking of 2.4/2.5 and the
  coverage of long documents) or one search document per chunk, collapsed
  by document ID (a new index design for 2.2, 2.5 and 4.3, and changes to
  0017, 0018 and 0021). Neither was measured.
- Costs: a redesign of document search and weaker typo tolerance, to keep
  a guard the query builders already provide.
- Protects: a cluster-level refusal of expensive query types, even if a
  future change adds one.

**Recommendation: A, drop the setting.** Two of the design's core features
need query types the setting rejects, and one of them has no replacement
short of a new documents index. The builders' clause types, unit-tested
(7.1), give the same protection for the queries this API sends; the setting
would only add a backstop against our own future code, at the cost of the
design's main features.

## Scratch client mapping that worked

`spike-clients.json`, accepted by 3.10.1 as written in the plan, for 0019:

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

## Bodies and filters

### Filters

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

### Documents side

`index.json`, `search.json`, `doc-1.json` and `doc-2.json` are exactly as
in `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
("Definitions that worked" and "The documents"). The `<MODEL>` placeholder
is replaced by `sed`, as recorded in section 1, into `ingest.run.json` and
`search.run.json`.

`ingest-as-in-0012-notes.json`, the pipeline as 0012's notes record it,
rejected:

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

`ingest.json`, the pipeline after the fix, accepted (the `script` line is
the only difference):

```json
{
  "description": "documents-ingest v1",
  "version": 1,
  "processors": [
    {"script": {"source": "ctx.embedding_source = ctx.title + '\n\n' + ctx.content"}},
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

`doc-3.json`:

```json
{"id": "00000000-0000-4000-8000-000000000003", "client_id": "11111111-1111-4111-8111-111111111111", "title": "Write check", "content": "Saved while search.allow_expensive_queries is false.", "summary": "A fixed summary sentence for the spike.", "created_at": "2026-12-06T00:00:00Z"}
```

### Clients


`client-1.json`:

```json
{"id": "00000000-0000-4000-8000-000000000101", "first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com"}
```

`client-2.json`:

```json
{"id": "00000000-0000-4000-8000-000000000102", "first_name": "Maria", "last_name": "Garcia", "email": "maria.garcia@harbourlane.co.uk"}
```

### Shapes, controls and checks

`s1.json`:

```json
{"query": {"term": {"email": {"value": "JOHN.DOE@NEVISWEALTH.COM", "_name": "exact_email"}}}}
```

`c1.json`:

```json
{"query": {"term": {"email": {"value": "doe@neviswealth.com", "_name": "exact_email"}}}}
```

`s2.json`:

```json
{"query": {"multi_match": {"query": "NevisWealth", "fields": ["email.parts", "full_name", "first_name", "last_name"], "operator": "and", "_name": "token"}}}
```

`s3a.json`:

```json
{"query": {"multi_match": {"query": "neviswelth", "fields": ["email.parts", "full_name"], "operator": "and", "fuzziness": "AUTO", "prefix_length": 1, "max_expansions": 10, "_name": "fuzzy"}}}
```

`s3b.json`:

```json
{"query": {"multi_match": {"query": "Jhon", "fields": ["email.parts", "full_name"], "operator": "and", "fuzziness": "AUTO", "prefix_length": 1, "max_expansions": 10, "_name": "fuzzy"}}}
```

`c3a.json`:

```json
{"query": {"multi_match": {"query": "neviswelth", "fields": ["email.parts", "full_name"], "operator": "and", "_name": "fuzzy"}}}
```

`c3b.json`:

```json
{"query": {"multi_match": {"query": "Jhon", "fields": ["email.parts", "full_name"], "operator": "and", "_name": "fuzzy"}}}
```

`s4.json`:

```json
{"query": {"match": {"email.trigram": {"query": "wealth", "operator": "and", "_name": "infix"}}}}
```

`c4.json`:

```json
{"query": {"multi_match": {"query": "wealth", "fields": ["email.parts", "full_name", "first_name", "last_name"], "operator": "and", "_name": "token"}}}
```

`s5.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "utility bill", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}, {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "utility bill", "min_score": 0.675}}}}}]}}}
```

`c5.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"multi_match": {"query": "utility bill", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}}
```

`s6.json`:

```json
{"query": {"bool": {"should": [{"term": {"email": {"value": "neviswelth", "_name": "exact_email"}}}, {"multi_match": {"query": "neviswelth", "fields": ["email.parts", "full_name", "first_name", "last_name"], "operator": "and", "_name": "token"}}, {"multi_match": {"query": "neviswelth", "fields": ["email.parts", "full_name"], "operator": "and", "fuzziness": "AUTO", "prefix_length": 1, "max_expansions": 10, "_name": "fuzzy"}}, {"match": {"email.trigram": {"query": "neviswelth", "operator": "and", "_name": "infix"}}}], "minimum_should_match": 1}}}
```

`l1.json`:

```json
{"query": {"wildcard": {"email": {"value": "*wealth*"}}}}
```

`l2.json`:

```json
{"query": {"bool": {"filter": {"script": {"script": {"source": "doc['email'].value.contains('wealth')"}}}}}}
```

### Alternatives

`s6-without-fuzzy.json`:

```json
{"query": {"bool": {"should": [{"term": {"email": {"value": "neviswelth", "_name": "exact_email"}}}, {"multi_match": {"query": "neviswelth", "fields": ["email.parts", "full_name", "first_name", "last_name"], "operator": "and", "_name": "token"}}, {"match": {"email.trigram": {"query": "neviswelth", "operator": "and", "_name": "infix"}}}], "minimum_should_match": 1}}}
```

`ft-a.json`:

```json
{"query": {"multi_match": {"query": "neviswelth", "fields": ["email.trigram", "full_name.trigram"], "minimum_should_match": "75%", "_name": "fuzzy_trigram"}}}
```

`ft-b.json`:

```json
{"query": {"multi_match": {"query": "Jhon", "fields": ["email.trigram", "full_name.trigram"], "minimum_should_match": "75%", "_name": "fuzzy_trigram"}}}
```

`h-nested-match-all.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"nested": {"path": "embedding_chunks_vector", "query": {"match_all": {}}}}}
```

`h-nested-neural.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "utility bill", "min_score": 0.675}}}}}}
```

`h-hybrid-lexical.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "utility bill", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}]}}}
```

`h-hybrid-neural-direct.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "utility bill", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}, {"neural": {"embedding_chunks_vector.knn": {"query_text": "utility bill", "min_score": 0.675}}}]}}}
```

`h-neural-direct-scores.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "size": 10, "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "utility bill", "min_score": 0.5}}}}
```

`h-hybrid-lexical-pos.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "electricity bill", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}]}}}
```

`h-neural-direct-k.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "size": 10, "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "utility bill", "k": 10}}}}
```

`h-hybrid-two-lexical.json`:

```json
{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "electricity bill", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}, {"match": {"content": "electricity"}}]}}}
```
