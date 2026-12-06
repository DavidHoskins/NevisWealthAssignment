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
  through the `documents` alias: a utility bill and one on an unrelated topic.
- If radial search worked (approach A): the 4.3 `hybrid` query with
  `min_score` at 0.35 cosine (0.675 Lucene) returns the utility bill for
  "address proof" and leaves the unrelated document out.
- If 0012 recorded fallback B: the test shows the neural-only query's raw
  similarities on the same side of the threshold instead.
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

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (4.3, 4.4, 7.3)
- Notes: 0012's notes
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`
- Parent: 0011
