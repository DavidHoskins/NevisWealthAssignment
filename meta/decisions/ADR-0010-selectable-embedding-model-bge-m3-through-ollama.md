---
adr_id: ADR-0010
date: "2026-12-08T21:00:00+00:00"
author: DavidHoskins
status: withdrawn
tags: [search, embeddings, ml, opensearch, ollama]
---

# ADR-0010: Selectable Embedding Model; bge-m3 through Ollama as an ML Commons Remote Model

**Date**: 2026-12-08
**Status**: Withdrawn (0047): bge-m3 lost the evaluation and its code was removed
**Author**: DavidHoskins

## Withdrawn

0047's evaluation compared MiniLM and bge-m3, with and without the uses
line, on a held-out set of 25 documents and 22 queries. bge-m3 was worse
on every measure: more errors at its own threshold (250–407 at 0.375,
against MiniLM's 35–63 at 0.35) and at its best tuned threshold (38–46
against 28–35), fewer relevant top hits, and twice the search latency. The
user kept MiniLM as the only model, and 0047 removed the bge-m3 code: the
`EMBEDDING_MODEL`, `EMBEDDING_OLLAMA_MODEL`,
`EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS` and
`SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3` settings, the remote model, the
per-model index and pipelines, the two cluster settings and the `embed`
network. ADR-0004 stands as it was before this ADR. The text below is the
decision as 0046 made it. Notes in `meta/notes/2026-12-08-0047-evaluation.md`.

## Context

MiniLM (ADR-0004) can't link "address proof" to a utility bill (0012,
0022). The 0045 embedding probe tried five models served by Ollama. Only
bge-m3 has a threshold that separates the brief's pairs (0.3638 < T ≤
0.3863), with a margin of 0.011, at about +2.3 GiB of memory and 1024
dimensions (`meta/notes/2026-12-08-0045-embedding-model-probe.md`). That
margin is too small to replace MiniLM on its own evidence, so the user chose
to build it behind a setting, next to the uses line (0045), and compare
both on a held-out set (0047).

## Decision Drivers

- The brief's example: a model whose embeddings come closer to it
- Data stays in the deployment, no API keys (as ADR-0004)
- Switching back must be a restart, not a migration, until 0047 picks the default
- Fail fast at startup when the model can't be reached (ADR-0008)

## Considered Options

1. **Keep MiniLM only**: no new moving parts, but the example stays unmet by the embeddings
2. **bge-m3 through Ollama, called by OpenSearch as an ML Commons remote model**: the ingest pipeline and `neural` query stay as they are; OpenSearch must reach Ollama
3. **bge-m3 as an ONNX model inside OpenSearch**: not in the pretrained list; a 2.27 GB external-data file the loader may not accept, pooling unconfigurable (probe: high effort, real risk)
4. **Embeddings computed in the API**: needs PyTorch in the image and a plain `knn` query (ADR-0004 option 2)

## Decision

Option 2, selectable: `EMBEDDING_MODEL=minilm` (default until 0047) or
`bge-m3`.

- **Connector.** The model is registered with `function_name: remote` and
  an inline connector: `POST` to `OLLAMA_URL/v1/embeddings`, Ollama's
  OpenAI-compatible endpoint, with ML Commons' built-in OpenAI
  pre- and post-process functions. Phase 1 of 0046 tried `/api/embed` with
  a custom Painless post-process and with `response_filter`; all three gave
  the same vectors (cosine for the brief's pair 0.3863, as the probe), and
  this one has no custom code.
- **Startup** (1.2): the two ML Commons cluster settings
  (`trusted_connector_endpoints_regex` gains a pattern for that one URL;
  `connector.private_ip_enabled=true`), the Ollama model pulled if missing,
  the remote model registered and deployed under the same rules as MiniLM
  (a found model whose connector differs stops startup with removal
  steps), then one `_predict` that must return one 1024-dimension vector.
- **An index and pipelines per model**: `documents-bge-m3-v<N>`,
  `documents-ingest-bge-m3`, `documents-hybrid-bge-m3`, made from the same
  files with the dimension and names set in code. The `documents` alias
  moves between the two models' indices of the same version on restart, so
  the repositories don't change and each model keeps its own documents.
- **Threshold per model**: `SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3`
  (0.375, the probe's midpoint, uncalibrated).
- A new compose network `embed` holds only `opensearch` and `ollama`.

## Consequences

### Positive

- A stronger model can be tried with one setting and a restart, and
  switched back without losing documents
- Chunking, embedding and search stay in the engine, as ADR-0004
- The startup `_predict` proves the network, the settings, the connector
  and the dimension before the first upload

### Negative

- With bge-m3, every save and every search depends on Ollama: when it's
  down, they fail with `503` (ADR-0008), and summaries and embeddings share
  one Ollama
- OpenSearch can reach Ollama (new network, private-IP calls allowed, one
  trusted http endpoint): a looser split than `search`/`llm`
- About +2.3 GiB in the ollama container while bge-m3 is loaded; 1024
  dimensions (2.7× MiniLM's vectors)
- Documents saved under one model aren't searched by the other; there's no
  automatic reindex

### Neutral

- MiniLM, if an earlier start deployed it, stays registered and deployed
  in ML Commons when bge-m3 is on
- The default model is 0047's decision

## References

- `meta/decisions/ADR-0004-local-embedding-model.md`: amended by this ADR
- `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`: the Ollama it shares
- `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`: startup and request failures
- `meta/notes/2026-12-08-0045-embedding-model-probe.md`: the probe
- `meta/validations/2026-12-08-0046-bge-m3-embedding-model.md`: phase 1 and the test runs
