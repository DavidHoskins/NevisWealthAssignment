---
ticket_id: 0022
title: "Brief's Address Proof Example"
date: "2026-12-06T17:50:34+00:00"
author: DavidHoskins
type: spike
status: draft
priority: high
parent: "0011"
tags: [opensearch, search, embeddings, spike]
---

# 0022: Brief's Address Proof Example

**Type**: Spike
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Find a way for the brief's example to pass: "address proof" finds a utility
bill, while unrelated queries such as "NevisWealth" still return no
documents at the 0.35 cosine threshold (4.4).

## Context

0012 showed that radial search works (approach A), but MiniLM doesn't link
"address proof" to a bill that doesn't mention an address. The bill's cosine
was 0.093 for "address proof" and 0.226 for "NevisWealth", so on these pairs
no threshold lets the bill in for one and keeps it out for the other. This is
an early signal on open question 2.

## Requirements

Try each candidate by hand against the dev stack, with scratch resources as
in 0012, and measure the same pairs:

1. Embed the LLM `summary` together with the chunks (2.4), so that a summary
   which names the document's use (e.g. "can serve as proof of address")
   reaches the vector.
2. A different embedding model from OpenSearch's pretrained list (ADR-0004).
3. Option D: re-rank with a cross-encoder in the search pipeline (4.4).

Each candidate needs the user's agreement before any change to the design or
an ADR. Record which works, its cost (memory in the 6 GB budget, ingest time,
search delay) and a recommendation.

## Acceptance Criteria

- [ ] With the recommended candidate, the 4.3 query for "address proof"
      returns the utility-bill document at the 0.35 threshold.
- [ ] With the same set-up, "NevisWealth" and an unrelated document return
      no documents.
- [ ] The commands and outputs, with the raw similarities for each
      candidate, are under `meta/notes/`.
- [ ] The user has chosen a candidate, and the design (and ADRs, if
      affected) record it.
- [ ] What the spike created is deleted at the end; MiniLM stays deployed.

## Open Questions

- Whether the chosen fix lands in this step or with document search (a later
  step) depends on the candidate and is decided with the user.

## Dependencies

- Blocked by: 0012
- Blocks: document search (a later step); the brief's example in 7.3 and 7.4

## Assumptions

- 0.35 stays the threshold until the evaluation set exists (7.4); this
  ticket doesn't calibrate it.

## Technical Notes

- Use scratch names, as in 0012, so the real names stay free for the startup
  check.
- If 0017 or 0018 are already built, a change to the ingest pipeline, search
  pipeline or model means a new resource version (`v2`), not an edit in place.
- 0012's notes hold the documents and queries to reuse as the baseline.

## Drafting Notes

- Raised from 0012's finding (decided with the user). It doesn't block 0021,
  which tests the radial mechanism with pairs clear of the threshold.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (2.4, 4.3, 4.4, 7.3, 7.4, open question 2)
- Notes: `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`
- Parent: 0011
