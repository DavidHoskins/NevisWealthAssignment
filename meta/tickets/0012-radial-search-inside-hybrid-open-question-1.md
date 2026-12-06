---
ticket_id: 0012
title: "Radial Search Inside Hybrid (Open Question 1)"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: spike
status: done
priority: high
parent: "0011"
tags: [opensearch, search, spike]
---

# 0012: Radial Search Inside Hybrid (Open Question 1)

**Type**: Spike
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Answer open question 1 by hand, with curl against the dev stack. In
OpenSearch 3.10.1, does radial `min_score` work on the nested `lucene`
`knn_vector` inside a `hybrid` query, through a search pipeline like
`documents-hybrid`? If it doesn't, fallback B (4.4) is recorded before
anything is built on it.

## Context

Min-max normalisation always gives the best result 1.0, so an absolute check
is needed to keep irrelevant documents out (4.4). The design answers this
before any code depends on it. MiniLM `1.0.2` is already deployed in the dev
stack (0009).

## Requirements

Research questions:

1. Set up by hand, as in 2.2, 2.4 and 2.5: an ingest pipeline, a search
   pipeline and a documents index. Does a document saved there get chunks
   and 384-dim vectors?
2. Does the 4.3 `hybrid` query, with `min_score` on the nested `neural`
   sub-query, run through the index's default search pipeline?
3. Does "address proof" return a utility-bill document, while a document on
   an unrelated topic stays out (threshold 0.35 cosine, a Lucene score of
   0.675)?
4. What are the raw cosine similarities of those pairs (from a neural-only
   query)? They separate a Q1 failure from a threshold problem (Q2).

Time-box: half a day.

## Acceptance Criteria

- [x] Each question has a written answer, with the commands and outputs that
      prove it, under `meta/notes/`.
- [x] The notes hold the pipeline and mapping definitions that worked, for
      0017 and 0018 to reuse.
- [x] Open question 1 is marked resolved in the design. If radial search
      fails, 4.4 and ADR-0003 record the switch to fallback B.
- [x] What the spike created is deleted at the end; MiniLM stays deployed.

## Open Questions

- None beyond the research questions above.

## Dependencies

- Blocked by: 0001
- Blocks: 0013, 0017, 0018, 0022

## Assumptions

- The brief's example also gives an early signal on open question 2. Full
  calibration waits for the evaluation set.

## Technical Notes

- Use scratch names (`spike-documents-ingest`, `spike-documents-hybrid`,
  `spike-documents`). Resources left under the real names, without version
  tags, would later stop the startup check.
- The ML Commons setting from 0009 is already in place.

## Drafting Notes

- This is a spike, so it has no tests (CLAUDE.md rule 3 applies to code).
  0021 turns the finding into a lasting integration test (design 7.3).

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (2.2, 2.4, 2.5, 4.3, 4.4, open questions 1 and 2)
- Notes: `meta/notes/2026-12-06-0009-first-make-up-checks.md`
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`
- Parent: 0011
