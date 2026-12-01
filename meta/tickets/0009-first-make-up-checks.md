---
ticket_id: 0009
title: "First Make Up Checks"
date: "2026-12-01T17:19:41+00:00"
author: DavidHoskins
type: spike
status: draft
priority: high
parent: "0001"
tags: [scaffolding, opensearch, ollama, spike]
---

# 0009: First Make Up Checks

**Type**: Spike
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Answer open questions 4 and 6 from the design on the first `make up`: are the
embedding and summary models available under the names the design uses, and
does WSL2 need `vm.max_map_count` raised for OpenSearch?

## Context

The design names `huggingface/sentence-transformers/all-MiniLM-L6-v2` (ML
Commons pretrained list) and `qwen2.5:1.5b` (Ollama library) (8.1). OpenSearch
may refuse to start, or warn, if `vm.max_map_count` is below 262144. Changing
it is a host change, which must be raised with the user first (1.1).

## Requirements

Research questions:

1. Is `huggingface/sentence-transformers/all-MiniLM-L6-v2` in OpenSearch
   3.10.1's pretrained model list, and at which version?
2. Can `qwen2.5:1.5b` be pulled from the Ollama library with Ollama 0.40.19?
3. Does OpenSearch 3.10.1 start on WSL2 with the current `vm.max_map_count`?
   If not, what's the smallest change, and can it be avoided?

Time-box: half a day.

## Acceptance Criteria

- [ ] Each question has a written answer with the command and output that
      prove it, saved under `meta/notes/`.
- [ ] If a name differs, the design document is updated with the correct one.
- [ ] If a host change is needed, it's raised with the user and **not**
      applied without their approval; the README records the decision.
- [ ] Open questions 4 and 6 are marked resolved in the design document.

## Open Questions

- None beyond the research questions above.

## Dependencies

- Blocked by: 0007
- Blocks: the bootstrap ticket in step 1 (model registration and pull)

## Assumptions

- Both checks can be done by hand with `curl` against the running dev stack;
  no app code is needed.

## Technical Notes

- Model check: `POST /_plugins/_ml/models/_register` with the model name, then
  watch the task, or inspect the pretrained model list for 3.10.1.
- Ollama check: `docker compose exec ollama ollama pull qwen2.5:1.5b`.
- `cat /proc/sys/vm/max_map_count` in WSL shows the current value.

## Drafting Notes

- This is a spike, so it has no tests (CLAUDE.md rule 3 applies to code).

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.1, 8.1, open questions 4 and 6)
- Decisions: `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`
- Parent: 0001
