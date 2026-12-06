---
date: "2026-12-06"
type: validation
ticket: "0012"
plan: meta/plans/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md
---

# 0012: Radial Search Inside Hybrid — Validation

The dev stack (`nevis`) before and after the spike. Commands run in WSL
Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`.
`OS=http://127.0.0.1:9200`; `MODEL` is the `DEPLOYED` MiniLM model, looked up
by name. A pipeline lookup that finds nothing returns `{}`.

## Before

```
$ echo $MODEL
s1MdTKIBsNrceW0Dntz3

$ curl -s $OS | python3 -c '<print version.number>'
3.10.1
(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s $OS/_plugins/_ml/models/$MODEL | python3 -c '<print name, model_state, embedding_dimension>'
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

The spike's resources deleted, the index first, as it names both pipelines.
The state matches Before.

```
$ curl -s -XDELETE $OS/spike-documents
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_search/pipeline/spike-documents-hybrid
{"acknowledged":true}
(exit 0)

$ curl -s -XDELETE $OS/_ingest/pipeline/spike-documents-ingest
{"acknowledged":true}
(exit 0)

$ echo $MODEL
s1MdTKIBsNrceW0Dntz3

$ curl -s $OS | python3 -c '<print version.number>'
3.10.1
(exit 0)

$ curl -s "$OS/_cluster/settings?flat_settings=true"
{"persistent":{"plugins.ml_commons.only_run_on_ml_node":"false"},"transient":{}}
(exit 0)

$ curl -s $OS/_plugins/_ml/models/$MODEL | python3 -c '<print name, model_state, embedding_dimension>'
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
