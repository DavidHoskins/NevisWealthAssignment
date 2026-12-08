---
ticket_id: 0048
title: "Semantic Matching: Uses Line, bge-m3 and Their Evaluation"
date: "2026-12-08T21:00:00+00:00"
author: DavidHoskins
type: epic
status: done
priority: medium
parent: ""
tags: [search, embeddings, ollama, evaluation]
---

# 0048: Semantic Matching: Uses Line, bge-m3 and Their Evaluation

**Type**: Epic
**Status**: Done
**Priority**: Medium
**Author**: DavidHoskins

## Outcome

0045's uses line is kept. 0046's bge-m3 was built, then withdrawn after
0047's evaluation (ADR-0010). Defaults: MiniLM, `DOCUMENT_USES_EXPANSION`
on, `SEARCH_DOCUMENT_MIN_SIMILARITY=0.45` (notes in
`meta/notes/2026-12-08-0047-evaluation.md`).

## Summary

Two ways to make "address proof" find a utility bill, built side by side
and both kept behind settings, then measured together on a held-out set so
the defaults rest on evidence: the uses line (0045,
`DOCUMENT_USES_EXPANSION`) and bge-m3 through Ollama (0046,
`EMBEDDING_MODEL`).

## Context

MiniLM fails the brief's example (0012, 0022). The uses line works when
`qwen2.5:1.5b` names the use, which it did in 4 of 10 runs for the bill;
bge-m3 separates the brief's pairs by 0.011. The user chose to build both
and compare all four combinations.

## Requirements

- Both mechanisms merged, each selectable by a setting.
- The four combinations measured on one labelled set (0047).
- Defaults chosen by the user from 0047's report.

## Acceptance Criteria

- [x] Tickets 0045, 0046 and 0047 are done.
- [x] The defaults the user picked are set and documented.

## Open Questions

- None.

## Dependencies

- Blocked by: 0044
- Blocks: none

## Assumptions

- Lean `/orchestrate` mode.

## Technical Notes

| # | Type | Title | Lane |
|---|---|---|---|
| 0045 | task | Document uses expansion (parent 0031, in progress) | A |
| 0046 | task | bge-m3 embedding model through Ollama | B |
| 0047 | spike | Embedding model and uses line evaluation | after A and B |

Lanes A and B share `app/bootstrap/indices.py`, `pipelines.py`,
`app/config.py`, `.env.example`, README and the design doc. 0046 branches
from 0045's implementation commit, and its Technical Notes keep its edits
to separate hunks so any change from 0045's review merges into it
cleanly; 0045 merges first, 0046 second.

## Drafting Notes

- 0045 keeps parent 0031; this epic lists it for the lanes only.

## References

- Tickets: 0022, 0023, 0045, 0046, 0047
- Notes: `meta/notes/2026-12-08-0045-uses-expansion-probe.md`,
  `meta/notes/2026-12-08-0045-embedding-model-probe.md`
- Decisions: `meta/decisions/ADR-0004-local-embedding-model.md`, ADR-0010
  (from 0046)
