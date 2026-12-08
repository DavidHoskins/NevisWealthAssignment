---
ticket_id: 0045
title: "Document Uses Expansion"
date: "2026-12-08T18:00:00+00:00"
author: DavidHoskins
type: task
status: done
priority: medium
parent: "0031"
tags: [ollama, search, embeddings, opensearch, ingest]
---

# 0045: Document Uses Expansion

**Type**: Task
**Status**: Done
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Make the brief's example work: "address proof" finds the utility bill,
while "NevisWealth" still finds no documents (brief 4.4). At upload, the
summary model also writes a short "uses" line: what the document can serve
as ("proof of payment, proof of address, billing information"). The line is
stored and embedded as one more chunk, so the k-NN side of the hybrid query
matches it. No LLM runs on the search path. The probe found the embedding
side works, but `qwen2.5:1.5b` names the bill's use only about 4 times in
10, so the example is met only some of the time; the feature is switchable
for the evaluation.

## Context

0022 showed that MiniLM scores the bill 0.093 for "address proof" and 0.226
for "NevisWealth"; summaries, other models and a cross-encoder all failed.
0023 (query-time expansion) was not chosen. The user chose document-side
expansion. A probe (Phase A, below) decides whether to build.

## Requirements

- Probe first, on scratch resources with 0022's five documents and queries:
  generate uses lines with `qwen2.5:1.5b`, index them as an extra chunk,
  measure cosines, judge at 0.35. Stop if it fails.
- The summariser returns a uses line for each upload; the reply is checked
  (`502` when unusable), as the summary is.
- The line is stored in `documents` (not returned by the API) and embedded
  with the content chunks; the search query is unchanged.
- The mapping and the ingest pipeline move to version 2; existing stacks
  need `make clean`.
- `DOCUMENT_USES_EXPANSION` (bool, default `true`) switches it, so the
  final evaluation can compare search with and without it. `false`: no
  uses call, no `uses` field, no uses chunk; everything else unchanged. In
  `.env.example` and the README configuration section.
- Tests first; `make check` and `make test-integration` pass.
- README "Known limitations" and "Future work", design 4.x/8.7 and
  ADR-0004's later changes describe the limit and the fix.

## Acceptance Criteria

- [x] The probe is recorded in `meta/notes/2026-12-08-0045-uses-expansion-probe.md`
      with the prompt, the generated lines, the cosines and the verdict.
- [x] The uses request: the same model and options, the document escaped as
      in 0041, its own prompt and token limit (unit).
- [x] An unusable uses reply is `DependencyFailed`; a cut reply keeps its
      complete phrases (unit).
- [x] Uploading saves the summary and the uses line; a uses failure saves
      nothing (unit).
- [x] The ingest pipeline appends `uses` to `embedding_chunks` when present
      (unit, integration).
- [ ] On `nevis-test`, seeded with a fixed uses line, "address proof"
      returns the bill and "NevisWealth" returns no documents; a real
      upload stores a uses line as its last chunk and is found through it
      (integration; the model's wording varies, so it isn't asserted).
      Not fully met: all of it passes, but the real upload's search for its
      first phrase may hit through BM25, so "through it" isn't proven.
- [x] With `DOCUMENT_USES_EXPANSION=false`, no uses call is made and no
      `uses` field or chunk is stored (unit, component, integration).
- [x] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0043, 0044
- Blocks: none

## Assumptions

- `SEARCH_DOCUMENT_MIN_SIMILARITY` stays 0.35, uncalibrated.
- Existing dev stacks are rebuilt with `make clean` (no migrations, 1.2).

## Drafting Notes

- Lean `/orchestrate` mode: no simplify, short records.
- The probe found the embedding side works but `qwen2.5:1.5b` names the
  bill's use only about 4 times in 10; built anyway, switchable, for the
  evaluation (orchestrator's decision).
- The switch was added at the user's request during the build.

## References

- Notes: `meta/notes/2026-12-06-0022-brief-address-proof-example.md`,
  `meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md`
- Tickets: 0022, 0023, 0041, 0043, 0044
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`
- Parent: 0031
