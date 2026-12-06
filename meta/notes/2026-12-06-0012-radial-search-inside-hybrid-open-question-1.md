---
date: "2026-12-06"
type: note
ticket: "0012"
plan: meta/plans/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md
---

# 0012: Radial Search Inside Hybrid (Open Question 1)

## Summary

1. **Setup:** the 2.2, 2.4 and 2.5 definitions apply unchanged in OpenSearch
   3.10.1. The bill gets 1 chunk and the garden notes 3, every vector has 384
   values, and `embedding_source` is removed.
2. **Pipeline:** the 4.3 `hybrid` query, with no `model_id` and no pipeline
   named, runs through the index's default search pipeline. With
   `?search_pipeline=_none` it fails: `model_id must be provided`.
3. **The brief's example:** no. At 0.35 cosine (Lucene 0.675) "address proof"
   returns nothing, because the bill's cosine is only 0.093. The threshold is
   applied: at Lucene 0.52 the bill comes back alone, at 0.547 (just above
   the bill's 0.5464) nothing does, and with `k: 10` both documents do.
4. **Raw cosines:** "address proof" gives 0.093 for the bill and −0.003 for
   the garden notes. "NevisWealth" gives 0.226 for the bill, higher than
   "address proof" does. "utility bill" gives 0.579 and "electricity bill"
   0.628.

**Verdict: approach A works.** Radial `min_score` on the nested `lucene`
`knn_vector` is applied inside `hybrid`, through the default search
pipeline. The brief's example fails on the threshold, not on radial search:
that's open question 2. MiniLM doesn't link "address proof" to a bill that
doesn't mention an address, and on these two pairs no threshold can let the
bill in for "address proof" while keeping it out for "NevisWealth".

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
against the dev stack (`nevis`). `OS=http://127.0.0.1:9200`;
`MODEL=s1MdTKIBsNrceW0Dntz3` (MiniLM `1.0.2`, looked up by name with the
command in the validation). Request bodies are either inline or files in the
session scratchpad, named in the commands; the files' content is under "The
documents", "Definitions that worked" and "Request bodies". Long outputs are
filtered; the filter is shown in the command.

## 1. Setup, chunks and vectors

Yes. All three definitions are accepted as written, and both documents are
chunked and embedded.

```
$ curl -s -XPUT $OS/_ingest/pipeline/spike-documents-ingest -H 'Content-Type: application/json' -d @ingest.json
{"acknowledged":true}
(exit 0)

$ curl -s -XPUT $OS/_search/pipeline/spike-documents-hybrid -H 'Content-Type: application/json' -d @search.json
{"acknowledged":true}
(exit 0)

$ curl -s -XPUT $OS/spike-documents -H 'Content-Type: application/json' -d @index.json
{"acknowledged":true,"shards_acknowledged":true,"index":"spike-documents"}
(exit 0)

$ curl -s "$OS/spike-documents/_settings?flat_settings=true" | python3 -c '<print the two pipeline settings>'
index.default_pipeline spike-documents-ingest
index.search.default_pipeline spike-documents-hybrid
(exit 0)

$ curl -s -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000001?refresh=wait_for" -H 'Content-Type: application/json' -d @doc-1.json
{"_index":"spike-documents","_id":"00000000-0000-4000-8000-000000000001","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":0,"_primary_term":1}
(exit 0)

$ curl -s -XPUT "$OS/spike-documents/_create/00000000-0000-4000-8000-000000000002?refresh=wait_for" -H 'Content-Type: application/json' -d @doc-2.json
{"_index":"spike-documents","_id":"00000000-0000-4000-8000-000000000002","_version":1,"result":"created","_shards":{"total":1,"successful":1,"failed":0},"_seq_no":1,"_primary_term":1}
(exit 0)

$ curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000001 | python3 -c '<print chunks, vectors, length of each vector, embedding_source present?>'
chunks 1 vectors 1 lengths [384] embedding_source False
(exit 0)

$ curl -s $OS/spike-documents/_doc/00000000-0000-4000-8000-000000000002 | python3 -c '<print chunks, vectors, length of each vector, embedding_source present?>'
chunks 3 vectors 3 lengths [384, 384, 384] embedding_source False
(exit 0)
```

The documents. Each body sets `id` to the same value as the `_create` path.

`doc-1.json`, "Electricity bill, March 2026" (44 words of content; neither
"address" nor "proof" appears):

```json
{"id": "00000000-0000-4000-8000-000000000001", "client_id": "11111111-1111-4111-8111-111111111111", "title": "Electricity bill, March 2026", "content": "Northgrid Energy. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026.", "summary": "A fixed summary sentence for the spike.", "created_at": "2026-12-06T00:00:00Z"}
```

`doc-2.json`, "Garden maintenance notes" (330 words of content), has the same
fields, with `id` `00000000-0000-4000-8000-000000000002` and a `content` of
this passage repeated 10 times, joined by a single space:

```
Trim the beech hedge back to shape in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out.
```

## 2. The 4.3 query through the default pipeline

Yes. The query names no pipeline and no `model_id`; it runs (with no hits,
see 3). Without the pipeline it fails, so the default pipeline is what
supplies the model ID. The hits in section 3 (`k: 10` and `min_score` 0.52)
come from queries that also name no pipeline and no `model_id`.

```
$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d @q-ap-0675.json | python3 -c '<print total, then id, title, score per hit>'
total 0
(exit 0)

$ curl -s -XPOST "$OS/spike-documents/_search?search_pipeline=_none" -H 'Content-Type: application/json' -d @q-ap-0675.json | python3 -c '<print the error>'
ERROR 400 [{"type": "illegal_argument_exception", "reason": "Invalid neural query: model_id must be provided."}]
(exit 0)
```

## 3. The brief's example, with controls

No, at the 0.35 threshold. The controls show radial search is applied and
the cut is exactly where the bill's measured score puts it. The 0.52
control isn't in the plan: it was added to show a positive result once the
0.675 query came back empty. With `k: 10` the garden notes come back with a
normalised score near 0, which is what 4.4 warns about.

```
$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "address proof", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}, {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "address proof", "min_score": 0.675}}}}}]}}}' | python3 -c '<print total, then id, title, score per hit>'
total 0
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "address proof", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}, {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "address proof", "k": 10}}}}}]}}}' | python3 -c '<print total, then id, title, score per hit>'
total 2
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 0.7
00000000-0000-4000-8000-000000000002 | Garden maintenance notes | 0.00070000003
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "address proof", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}, {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "address proof", "min_score": 0.52}}}}}]}}}' | python3 -c '<print total, then id, title, score per hit>'
total 1
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 0.7
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "address proof", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}, {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "address proof", "min_score": 0.547}}}}}]}}}' | python3 -c '<print total, then id, title, score per hit>'
total 0
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "query": {"hybrid": {"queries": [{"multi_match": {"query": "NevisWealth", "fields": ["title^2", "content"], "minimum_should_match": "2<75%"}}, {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "NevisWealth", "min_score": 0.675}}}}}]}}}' | python3 -c '<print total, then id, title, score per hit>'
total 0
(exit 0)
```

The bill's hybrid score is 0.7: the lexical sub-query finds nothing, so
only the neural side's weight (0.7 × 1.0) counts.

## 4. Raw cosine similarities

Neural-only query, through the same default pipeline. With a non-`hybrid`
query the normalisation processor does nothing, so the scores are raw Lucene
scores, `(1 + cos) / 2`. "proof of address", "utility bill" and "electricity
bill" go beyond the plan: they show the model links the bill to its topic,
but not to the use the brief has in mind.

```
$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "size": 10, "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "address proof", "k": 10}}}}}}' | python3 -c '<print id, title, Lucene score, cosine = 2 x score - 1>'
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 0.5463931 | cosine 0.0928
00000000-0000-4000-8000-000000000002 | Garden maintenance notes | 0.49859768 | cosine -0.0028
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "size": 10, "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "NevisWealth", "k": 10}}}}}}' | python3 -c '<print id, title, Lucene score, cosine = 2 x score - 1>'
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 0.6129534 | cosine 0.2259
00000000-0000-4000-8000-000000000002 | Garden maintenance notes | 0.48215193 | cosine -0.0357
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "size": 10, "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "proof of address", "k": 10}}}}}}' | python3 -c '<print id, title, Lucene score, cosine = 2 x score - 1>'
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 0.5605206 | cosine 0.121
00000000-0000-4000-8000-000000000002 | Garden maintenance notes | 0.504693 | cosine 0.0094
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "size": 10, "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "utility bill", "k": 10}}}}}}' | python3 -c '<print id, title, Lucene score, cosine = 2 x score - 1>'
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 0.7893356 | cosine 0.5787
00000000-0000-4000-8000-000000000002 | Garden maintenance notes | 0.5036023 | cosine 0.0072
(exit 0)

$ curl -s -XPOST $OS/spike-documents/_search -H 'Content-Type: application/json' -d '{"_source": {"excludes": ["embedding_chunks*"]}, "size": 10, "query": {"nested": {"path": "embedding_chunks_vector", "score_mode": "max", "query": {"neural": {"embedding_chunks_vector.knn": {"query_text": "electricity bill", "k": 10}}}}}}' | python3 -c '<print id, title, Lucene score, cosine = 2 x score - 1>'
00000000-0000-4000-8000-000000000001 | Electricity bill, March 2026 | 0.81387854 | cosine 0.6278
00000000-0000-4000-8000-000000000002 | Garden maintenance notes | 0.5019314 | cosine 0.0039
(exit 0)
```

## Definitions that worked

As applied, with `<MODEL>` in place of the model ID. They match 2.2, 2.4
and 2.5 with no changes. Both pipelines were accepted with a `version` field
(the PUTs in section 1); no GET read it back, so whether the search pipeline
keeps it wasn't checked.

`ingest.json`, ingest pipeline `spike-documents-ingest` (the `script` line
corrected in 0013: it was recorded as `'\\n\\n'`, which Painless rejects; see
`meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md`,
section 1):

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

`search.json`, search pipeline `spike-documents-hybrid`:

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

`index.json`, index `spike-documents`:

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

## Request bodies

`q-ap-0675.json`, the 4.3 query for "address proof" with `min_score` 0.675:

```json
{"_source": {"excludes": ["embedding_chunks*"]},
 "query": {"hybrid": {"queries": [
  {"multi_match": {"query": "address proof", "fields": ["title^2", "content"],
                   "minimum_should_match": "2<75%"}},
  {"nested": {"path": "embedding_chunks_vector", "score_mode": "max",
    "query": {"neural": {"embedding_chunks_vector.knn":
      {"query_text": "address proof", "min_score": 0.675}}}}}
]}}}
```
