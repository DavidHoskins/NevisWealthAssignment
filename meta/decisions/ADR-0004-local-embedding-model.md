---
adr_id: ADR-0004
date: "2026-12-01T12:18:10+00:00"
author: DavidHoskins
status: accepted
tags: [search, embeddings, ml, opensearch]
---

# ADR-0004: Local Embedding Model Hosted in OpenSearch ML Commons

**Date**: 2026-12-01
**Status**: Accepted
**Author**: DavidHoskins

## Context

Document search needs text embeddings (ADR-0003), stored in OpenSearch
(ADR-0007). Reviewers must be able to run the project with `docker-compose`
alone. Depending on a paid API key makes that harder and sends client
documents, which are financial and personal data, to a third party.

OpenSearch can host sentence-transformer models itself (ML Commons) and
create embeddings in two places:

- **When documents are saved:** an ingest pipeline with the
  `text_chunking` and `text_embedding` processors
- **When searching:** the `neural` query turns the query text into an
  embedding

The alternative is to compute embeddings in the API process.

Small models such as `all-MiniLM-L6-v2` only read the first ~256 tokens of a
text, so long documents must be split into chunks or their later content is
ignored.

## Decision Drivers

- Runs offline with no API keys; data stays in the deployment
- Good enough to connect "address proof" with "utility bill" (0012 and 0022: MiniLM doesn't, and neither did the two other pretrained models tried; open question 2)
- **Use the search engine for its intended purpose** (ADR-0007)
- Small API image and a simple codebase

## Considered Options

1. **OpenSearch ML Commons hosting a pretrained sentence-transformer**, with ingest-pipeline chunking and embedding, and `neural` queries
2. **The API process computes embeddings (sentence-transformers / PyTorch)** and sends vectors to OpenSearch; searches use a plain `knn` query
3. **Hosted embedding API (OpenAI, Voyage, Cohere)** — best quality, but needs a key and sends data to a third party
4. **Ollama-served embeddings** — shares a runtime with summaries (ADR-0006), but couples search to that service being up

## Decision

We will use option 1: a small pretrained sentence-transformer from
OpenSearch's pretrained model list (starting with
`huggingface/sentence-transformers/all-MiniLM-L6-v2`, 384-dim), registered and
deployed in ML Commons.

- **When documents are saved:** the `documents` index's default ingest
  pipeline runs `text_chunking` (fixed token length with overlap) on the
  title and content, then `text_embedding` into a nested
  `embedding_chunks_vector` `knn_vector` field (HNSW, cosine similarity).
  The API just saves the plain document.
- **When searching:** a nested `neural` query referencing the same
  `model_id`, inside the hybrid query from ADR-0003.
- **Bootstrap:** at API startup, a check-then-initialise step looks at each
  required resource and creates only what's missing. Anything that already
  exists is used as-is, not republished. The steps:
  1. ML Commons cluster settings (for a single node:
     `plugins.ml_commons.only_run_on_ml_node=false`)
  2. register and deploy the model, polling until the asynchronous tasks
     finish
  3. the ingest pipeline, search pipeline and index mappings

  Existing resources in an unexpected state (version mismatch, model failed
  to deploy) stop startup (ADR-0008). In production these resources may be
  set up in advance, in which case the check simply passes. Details are in
  section 1 of the architecture design.
- **Model choice is checked** with a small evaluation set: the brief's
  example plus a few similar financial-document query/document pairs.
  MiniLM misses the brief's example, and so did the two other pretrained
  models tried in 0022 (`multi-qa-MiniLM-L6-cos-v1`, `all-mpnet-base-v2`),
  so MiniLM stays (open question 2).

## Consequences

### Positive

- The API image needs no PyTorch: smaller and faster to build
- Chunking, embedding and vector search all happen in the engine
- The same model is guaranteed for saving and searching (pipeline and query both reference one `model_id`)

### Negative

- More moving parts at startup: model registration and deployment are asynchronous ML Commons tasks, and the startup check must poll until they finish
- On first start, OpenSearch downloads the model; inference adds memory and CPU load to the single node
- Less control than in-process code (for example over chunking); errors surface through the ingest pipeline
- Lower quality than large hosted models; some synonym pairs may be missed

### Neutral

- Fallback: if ML Commons turns out to be too fragile in docker-compose, option 2 keeps the same index shape (nested `knn_vector`) and only changes where vectors are computed
- The vector dimension is fixed in the index mapping; changing models means reindexing

### Later changes

- 2026-12-08: MiniLM stays, with document-side expansion (0045). At upload
  the summary model (ADR-0006) also writes a short "uses" line (what the
  document can serve as); the ingest pipeline (version 2) embeds it as one
  more chunk, switchable with `DOCUMENT_USES_EXPANSION`. The embedding side
  works: when the bill's line names "proof of address", "address proof"
  reaches it (cosine 0.61, was 0.093) and "NevisWealth" still finds no
  documents. But `qwen2.5:1.5b` names that use for the bill only about 4
  times in 10, so the brief's example is still not met reliably. A
  stronger embedding model (for example bge or e5 through Ollama as a
  remote model) and a calibrated threshold are future work
  (`meta/notes/2026-12-08-0045-uses-expansion-probe.md`).
- 2026-12-08: amended by ADR-0010 (0046). The embedding model is now
  selectable with `EMBEDDING_MODEL`: `minilm` (this decision, still the
  default) or `bge-m3`, served by Ollama and called by OpenSearch through an
  ML Commons remote model. That is option 4, which this ADR rejected for
  coupling search to Ollama; ADR-0010 accepts that coupling, only when
  `bge-m3` is chosen.
- 2026-12-08: ADR-0010 withdrawn (0047). The evaluation on 25 documents
  and 22 queries found bge-m3 worse than MiniLM on every measure, so its
  code and `EMBEDDING_MODEL` were removed and MiniLM is again the only
  model, as this decision says. `SEARCH_DOCUMENT_MIN_SIMILARITY` went from
  0.35 to 0.45, with the uses line on
  (`meta/notes/2026-12-08-0047-evaluation.md`).
- 2026-12-08: each phrase of the uses line is embedded as its own chunk
  (0050), and `SEARCH_DOCUMENT_MIN_SIMILARITY` went from 0.45 to 0.56
  (`meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md`).

## References

- `meta/decisions/ADR-0003-hybrid-search-strategy.md` — Uses the embeddings
- `meta/decisions/ADR-0007-opensearch-single-store.md` — Index and cluster
- `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md` — Related local-model decision
