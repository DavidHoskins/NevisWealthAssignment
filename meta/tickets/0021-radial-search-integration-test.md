---
ticket_id: 0021
title: "Radial Search Integration Test"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0011"
tags: [opensearch, search, testing]
---

# 0021: Radial Search Integration Test

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Turn 0012's finding into an integration test that stays in the suite (7.3).
It runs on the real resources, created by the startup check, with the
expensive-queries setting as 0016 applies it.

## Context

0012 answered open question 1 by hand. The design keeps that check as an
integration test, so a later OpenSearch upgrade or a mapping or pipeline
change can't break it silently (7.3).

## Requirements

- The test runs the startup check on `nevis-test`, then saves two documents
  through the `documents` alias: an electricity bill and one on an unrelated
  topic (garden notes), as in 0012's notes.
- The query text shares no lexical match with the bill, so only the neural
  sub-query can return it: "utility bill" ("utility" isn't in the bill, so
  `minimum_should_match: "2<75%"` fails). The test confirms this first: the
  `multi_match` sub-query alone returns no documents.
- The 4.3 `hybrid` query for "utility bill", with `min_score` at 0.35 cosine
  (0.675 Lucene), returns the bill and leaves the unrelated document out
  (0012, neural-only: cosine 0.579, Lucene 0.7893, for the bill; cosine
  0.0072 for the garden notes).
- With `min_score` above the bill's score (e.g. Lucene 0.80), the same query
  returns no documents, so the threshold is applied and not ignored.
- The brief's "address proof" example isn't tested here: it belongs to 0022.
- Written to fail first, by running before the resources it needs exist.

## Acceptance Criteria

- [ ] The test passes in `make test-integration`.
- [ ] It fails if the threshold is set far above or below the similarities in
      0012's notes.
- [ ] Design 7.3 names this test.

## Open Questions

- None.

## Dependencies

- Blocked by: 0016, 0018
- Blocks: document search (a later step)

## Assumptions

- None.

## Technical Notes

- The query dict is built in the test; the query builder (4.3) is a later
  step and can reuse it.
- With 0016's setting applied, this test also guards open question 3 for
  document queries.

## Drafting Notes

- A separate ticket, not part of 0018, so the index ticket stays about the
  index step (recommended to the user).
- Amended after 0012 (decided with the user): the test checks the radial
  mechanism with pairs well clear of the threshold and with no lexical match,
  so it doesn't test the brief's example, which 0022 covers. The numbers are
  MiniLM's at 0.35; if 0022 changes the model or the threshold, the pair and
  the control are re-checked against it.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (4.3, 4.4, 7.3)
- Notes: 0012's notes
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`
- Related: 0022
- Parent: 0011
