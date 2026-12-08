---
ticket_id: 0046
title: "bge-m3 Embedding Model through Ollama"
date: "2026-12-08T21:00:00+00:00"
author: DavidHoskins
type: task
status: done
priority: medium
parent: "0048"
tags: [ollama, opensearch, ml-commons, embeddings, bootstrap, docker]
---

# 0046: bge-m3 Embedding Model through Ollama

**Type**: Task
**Status**: Done
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Make the embedding model selectable: `EMBEDDING_MODEL=minilm` (default,
today's pretrained MiniLM in ML Commons) or `EMBEDDING_MODEL=bge-m3`
(bge-m3 served by Ollama, called from OpenSearch through an ML Commons
remote connector). Each model gets its own `documents` index and pipelines,
so switching is a restart, not a reindex. The default stays `minilm` until
0047's evaluation; the user decides the final default.

## Context

0022 and the 0045 embedding probe showed that MiniLM can't link "address
proof" to a utility bill. Of the five Ollama models probed, only bge-m3 has
a threshold that separates the brief's pairs (0.3638 < T ≤ 0.3863, margin
0.011), at about +2.3 GiB in the ollama container and 1024 dimensions. The
probe's "Adoption effort" section lists the work: OpenSearch and Ollama are
on separate networks, `trusted_connector_endpoints_regex` holds only cloud
https endpoints, `connector.private_ip_enabled` is `false`, Ollama's
`/api/embed` answers `embeddings` so the connector needs a post-process
function, and `embedding_model.py` registers a pretrained `TORCH_SCRIPT`
model only.

The user decided to build this and 0045's uses line in tandem, merge both,
then compare the four combinations (0047). This ticket is lane B; 0045 is
lane A and merges first.

## Requirements

- **Setting.** `EMBEDDING_MODEL`: `minilm` | `bge-m3`, default `minilm`.
  With `minilm`, startup and behaviour are exactly as before: same model,
  pipeline names, index name and threshold.
- **Networks.** OpenSearch can reach Ollama on a new compose network
  `embed` (members `opensearch` and `ollama` only); `search` and `llm` are
  unchanged.
- **Cluster settings (bge-m3 only)**, read first, as 1.2 row 2:
  - `plugins.ml_commons.trusted_connector_endpoints_regex`: the current
    list (its defaults when unset) plus a pattern for `OLLAMA_URL`'s
    `/api/embed`; a list that already holds it is left alone;
  - `plugins.ml_commons.connector.private_ip_enabled`: `true`;
  - any other value set by someone else stops startup, giving the value to
    set.
- **Ollama model.** With `bge-m3`, startup pulls `EMBEDDING_OLLAMA_MODEL`
  (default `bge-m3`) if it's missing, as 1.2 row 7 does for the summary
  model, bounded by `EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS` (900).
- **Connector and remote model.** A connector (http POST to
  `OLLAMA_URL/api/embed`, `{"model": ..., "input": ...}`, a pre-process
  that passes the text array and a post-process that maps `embeddings`)
  and a remote model (`function_name: remote`) registered and deployed,
  looked up by exact name with the same rules as today's model (one model,
  settling states waited on, unexpected states fail with the removal
  steps). A found connector whose URL, model or body differs stops startup
  with the steps to remove it.
- **End-to-end check.** After deploy, one `_predict` call embeds a fixed
  text and confirms the vector has the model's dimension. It proves the
  network, the settings, the post-process and the dimension at startup,
  not at the first upload (ADR-0008).
- **Index and pipelines per model.** The model sets the `documents` index
  name, the vector dimension and the pipeline names:

  | Model | Index | Dimension | Ingest pipeline | Search pipeline |
  |---|---|---|---|---|
  | `minilm` | `documents-v<N>` (unchanged) | 384 | `documents-ingest` | `documents-hybrid` |
  | `bge-m3` | `documents-bge-m3-v<N>` | 1024 | `documents-ingest-bge-m3` | `documents-hybrid-bge-m3` |

  Both come from the one mapping file and the two pipeline files; the
  model's values are applied in code. The alias stays `documents`. When it
  points at the other model's index of the same schema version, startup
  moves it in one `_aliases` request and logs both names; any other alias
  state still fails as today. Documents uploaded under one model stay in
  its index and come back when switched back; they aren't searched by the
  other model.
- **Threshold per model.** `SEARCH_DOCUMENT_MIN_SIMILARITY` stays MiniLM's
  (0.35). `SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3` (default 0.375, the
  probe's midpoint, uncalibrated) is used with `bge-m3`. The search service
  takes the active model's value.
- **Tests first** for everything with code; compose and cluster
  reachability checked by commands before and after, recorded in
  `meta/validations/`.
- **Docs:** README (Configuration, Running the stack, Startup check, Known
  limitations, Future work), design 1.1, 1.2, 1.5, 2.2, 4.4, 6.7, 8.2 and
  Future Work, a new ADR-0010, and one line in ADR-0004's "Later changes".

## Acceptance Criteria

- [ ] With `EMBEDDING_MODEL=minilm` (or unset), every existing unit,
      component and integration test passes unchanged, and `make up` on a
      stack made by master after 0045 starts without changes.
      Not met as written: the tests pass unchanged, but `make up` on the
      dev stack wasn't run. That stack predates 0045 and needs
      `make clean` first; unit tests show the default path is unchanged
      (`meta/prs/0046-bge-m3-embedding-model.md`).
- [x] Settings: `EMBEDDING_MODEL` accepts `minilm` and `bge-m3` only; the
      new settings validate as their kinds (unit).
- [x] The model profile gives the index name, dimension, pipeline names
      and threshold for each model; the `documents` definition carries the
      profile's dimension and default pipelines, the other mappings are
      untouched (unit).
- [x] The two cluster settings: set when missing, left alone when right,
      the regex list keeps every existing entry, a foreign value fails
      (unit); set on a clean test cluster (integration).
- [x] The connector and remote model: created on an empty cluster,
      reused on a second start with nothing registered again, a changed
      connector fails with removal steps (unit); created, deployed and
      reused on `nevis-test` (integration).
- [ ] `_predict` returns a 1024-dimension vector at startup; a wrong
      dimension or a failed call stops startup with a clear error (unit,
      integration).
      Partly met: the 1024-dimension check at startup is tested by unit
      and integration tests; the wrong-dimension and failed-call cases are
      tested by unit tests only.
- [x] With `bge-m3`, a saved document has 1024-dimension chunk vectors in
      `documents-bge-m3-v<N>`, and a `neural` search over it returns it
      (integration).
- [x] Switching `minilm` → `bge-m3` → `minilm` on one cluster moves the
      alias each time, creates nothing twice and keeps both indices'
      documents (integration).
- [x] The search service uses the active model's threshold (unit).
- [x] From the `opensearch` container, `http://ollama:11434/api/version`
      answers after the compose change and didn't before (validation).
- [x] `make check` and `make test-integration` pass on a branch that
      already holds 0045.
- [x] ADR-0010 and the docs listed above describe the switch, the network
      change and the costs.

## Open Questions

- None for the user. The final default model is 0047's question.

## Dependencies

- Blocked by: 0045 (0046 branches from 0045's commit `9143232`; if 0045's
  review changes anything, it is merged into 0046's branch)
- Blocks: 0047

## Assumptions

- Ollama 0.40.19's `/api/embed` gives the same vectors the probe measured
  (tag `bge-m3`, digest recorded in the validation).
- The OpenSearch 3.10.1 setting names in the probe note are current.
- Same chunking for both models (150 tokens, 20% overlap), so 0047
  compares models, not chunk sizes; bge-m3's 8192-token context is unused.
- No query prefix for bge-m3 (probe), so the `neural` query is unchanged.
- Docker in WSL has room for about 9 GiB with both Ollama models loaded
  (OpenSearch 3 GiB, qwen up to 3.5 GiB, bge-m3 about 2.3 GiB). There is
  no `.wslconfig`, so WSL uses its default share of the host's memory.

## Technical Notes

- **Parallel with 0045's review.** Branch from `9143232` (0045's
  implementation, with both probe notes), in its own worktree. Conflict
  rules, so changes from 0045's review merge cleanly:
  - don't create, rename or edit files in
    `app/bootstrap/resources/`; apply the dimension and pipeline names in
    code, and find files through `MAPPINGS`, `INGEST_PIPELINE` and
    `SEARCH_PIPELINE`, never by a version literal;
  - in `app/bootstrap/pipelines.py`, leave the `INGEST_PIPELINE` and
    `SEARCH_PIPELINE` blocks as they are; add a method or function beside
    them;
  - in `app/bootstrap/indices.py`, leave `find_mappings` alone;
  - in `app/config.py` and `.env.example`, add the new fields next to the
    `EMBEDDING_*` group and after `SEARCH_DOCUMENT_MIN_SIMILARITY`, not at
    the end and not by `DOCUMENT_*`;
  - new tests go in new files where possible
    (`tests/unit/test_embedding_profiles.py`,
    `tests/unit/steps/test_remote_embedding_model.py`,
    `tests/integration/test_bge_m3.py`); avoid `tests/fakes.py`;
  - don't touch `app/repositories/` or `app/services/documents.py` (the
    alias stays `documents`, so the repository needs no change).
- **Merge order:** 0045, then 0046. If 0045's review changes anything, it
  is merged into 0046's branch, then `make check` and
  `make test-integration` (one lane at a time on the stack) run again
  before review and merge.
- Integration tests with bge-m3 pull it into `nevis-test-ollama-models`
  once (1.16 GB).
- The connector's `client_config` read timeout is a constant above a cold
  model load (the probe saw 4.6–4.9 s for qwen); a search or a save is
  still bounded by `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`.
- Ollama's OpenAI-compatible `/v1/embeddings` would let the built-in
  OpenAI pre-/post-processing functions be used. Phase 1 tries it against
  `/api/embed` with a custom post-process and keeps the one that works
  with fewer custom parts.

## Drafting Notes

- **Out of scope:** an automatic `_reindex` between the models' indices
  (Future Work); ONNX bge-m3 inside OpenSearch (the probe rates it high
  effort, high risk); query prefixes; changing chunking; choosing the
  default (0047).
- **Decided while drafting:** a new `embed` network rather than putting
  OpenSearch on `llm`, so the existing networks keep their meaning; the
  alias moves between per-model indices rather than per-model aliases, so
  the repositories don't change; the cluster settings are written only
  with `bge-m3`; the existing threshold setting keeps its name for MiniLM.
- Lanes: 0045 and 0046 share modules (indices.py, pipelines.py, config.py,
  README, design), against the orchestrate skill's lane rule. The user
  chose to run them in tandem; the conflict rules above keep the overlap
  to small, separate hunks.
- Lean `/orchestrate` mode: no simplify, short records.

## References

- Notes: `meta/notes/2026-12-08-0045-embedding-model-probe.md` (Summary,
  "Adoption effort"), `meta/notes/2026-12-06-0022-brief-address-proof-example.md`,
  `meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md` (memory
  method)
- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2,
  1.5, 2.2, 4.4, 6.7, 8.2)
- Tickets: 0016, 0017, 0018, 0020, 0045, 0047
- Decisions: `meta/decisions/ADR-0004-local-embedding-model.md` (amended
  by the new ADR-0010), `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0048
