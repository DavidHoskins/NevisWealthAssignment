---
date: "2026-12-08"
type: plan
ticket: "0046"
status: approved
---

# 0046: bge-m3 Embedding Model through Ollama (lean plan)

`EMBEDDING_MODEL=minilm` (default, unchanged) or `bge-m3` (Ollama, called
from OpenSearch through an ML Commons remote model). Each model has its own
`documents` index and pipelines; the `documents` alias moves between them
on restart. Branch `ticket/0046-bge-m3-embedding-model` from `9143232`
(0045's implementation), worktree `F:/Nevis-lanes/lane-b`. The user
approved the outline this plan follows.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Network and connector probe | Add the `embed` network (opensearch, ollama). On the dev stack, by hand: the two cluster settings, a connector to `/api/embed` with a custom post-process and one to `/v1/embeddings` with the built-in OpenAI functions, register, deploy, `_predict`, one ingest and one `neural` search on a scratch index. Keep the simpler working connector; remove the scratch resources | Commands before and after (`curl http://ollama:11434/api/version` from the opensearch container; settings; `_predict` dimension), in the validation file. `STACK:` turn first |
| 2. Settings and model profiles | `EMBEDDING_MODEL`, `EMBEDDING_OLLAMA_MODEL`, `EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS`, `SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3`; a profile per model (index suffix, dimension, pipeline names); `IndexMapping` and `Pipeline` give the profile's index, definition and names; the search service takes the active model's threshold | Test first (unit), `make check` red then green |
| 3. Cluster settings | The trusted-endpoint list (defaults read with `include_defaults`, our pattern added, every entry kept) and `private_ip_enabled` (missing → set, `false` set by someone else → fail), only with bge-m3 | Test first (unit) |
| 4. Ollama pull | The summary model's pull made generic (model, timeout, setting name); a step that pulls the embedding model with bge-m3 and does nothing with minilm; step order | Test first (unit, `test_order.py`) |
| 5. Remote model and `_predict` | `ensure_embedding_model` dispatches on the profile: MiniLM as today; bge-m3 registers the remote model with the connector from phase 1 (compared on a found one; a difference fails with removal steps), deploys it with today's state rules, then `_predict` checks the dimension | Test first (unit, new `tests/unit/steps/test_remote_embedding_model.py`) |
| 6. Per-model index and pipelines, alias move | Pipelines and the `documents` index under the profile's names; the alias moved in one `_aliases` request from the other model's index of the same version, logged; other states still fail | Test first (unit), then integration |
| 7. Integration | New `tests/integration/test_bge_m3.py`: clean start with bge-m3, second start reuses everything, a saved document has 1024-dimension vectors and is found, minilm → bge-m3 → minilm switch | `make test-integration` (`STACK:` turn) |
| 8. Docs | ADR-0010, ADR-0004 "Later changes" line, design 1.1, 1.2, 1.5, 2.2, 4.4, 6.7, 8.2 and Future Work; README Configuration, Running the stack, Startup check, Known limitations, Future work; `.env.example` | Read-through |

0045 is already in the base, so there is no rebase phase. If 0045's review
changes anything, the orchestrator merges it in and `make check` and
`make test-integration` run again.

Every command, its output and `(exit N)` go in
`meta/validations/2026-12-08-0046-bge-m3-embedding-model.md`.

## Not done

Automatic reindex between the models' indices, ONNX bge-m3 inside
OpenSearch, query prefixes, chunking changes, choosing the default (0047).

## ADR-0010 outline

"Selectable embedding model; bge-m3 through Ollama as an ML Commons remote
model". Context: MiniLM's limit (0022, 0045 probes). Options: keep MiniLM
only; bge-m3 through Ollama (remote connector); bge-m3 as ONNX in
OpenSearch; embeddings in the API. Decision: selectable, MiniLM default
until 0047. Consequences: OpenSearch can reach Ollama (new network,
private-IP and trusted-endpoint settings); search and ingest depend on
Ollama when bge-m3 is on (`503` when it's down, ADR-0008); +2.3 GiB; 1024
dimensions; an index per model. It amends ADR-0004, which rejected
Ollama-served embeddings (option 4) for that coupling; ADR-0004 stays
accepted for MiniLM and gets a "Later changes" line pointing here.
