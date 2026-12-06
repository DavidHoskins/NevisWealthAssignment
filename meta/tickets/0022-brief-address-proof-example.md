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
documents (4.4).

## Context

0012 showed that radial search works (approach A), but MiniLM doesn't link
"address proof" to a bill that gives the supply address but never uses the
word "address". The bill's cosine
was 0.093 for "address proof" and 0.226 for "NevisWealth", so on these pairs
no threshold lets the bill in for one and keeps it out for the other. This is
an early signal on open question 2.

## Requirements

Try each candidate by hand against the dev stack, with scratch resources as
in 0012, and measure the same pairs:

1. Embed the LLM `summary` together with the chunks (2.4), so that a summary
   which names the document's use (e.g. "can serve as proof of address")
   reaches the vector. Measured at the 0.35 threshold.
2. A different embedding model from OpenSearch's pretrained list (ADR-0004).
   0.35 is MiniLM's threshold; the new model brings its own, set from its
   similarities on the same pairs.
3. Option D: re-rank with a cross-encoder in the search pipeline (4.4). The
   radial cut runs before the re-rank, so at 0.35 the bill (cosine 0.093) is
   dropped before it's re-ranked. D must replace or lower the radial cut and
   put the absolute check on the re-rank score.

Each candidate needs the user's agreement before any change to the design or
an ADR. Record which works, its cost (memory in the 6 GB budget, ingest time,
search delay) and a recommendation. Candidate 1 also makes search depend on
the LLM's output, conflicts with 2.2 (`summary` is not searched) and widens
the prompt-injection risk in 4.1, since a misleading or injected summary
would then affect the ranking, not just what's shown.

## Acceptance Criteria

- [ ] With the recommended candidate and its threshold, the 4.3 query for
      "address proof" returns the utility-bill document and not the garden
      notes.
- [ ] With the same set-up, the query "NevisWealth" returns no documents.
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
- Blocks: 0014, 0016, 0017, 0018; document search (a later step); the brief's
  example in 7.3 and 7.4

## Assumptions

- For candidate 1, 0.35 stays the threshold until the evaluation set exists
  (7.4); this ticket doesn't calibrate it. Candidates 2 and 3 set their own
  threshold, as in the requirements.

## Technical Notes

- Use scratch names, as in 0012, so the real names stay free for the startup
  check.
- During development everything stays at version 1: if the chosen
  candidate changes a pipeline, a mapping or the model, the files change and
  the local cluster is wiped, with no migrations (1.2).
- 0012's notes hold the documents and queries to reuse as the baseline.

## Drafting Notes

- Raised from 0012's finding (decided with the user). 0021 tests the radial
  mechanism with pairs clear of the threshold, not the brief's example.
- It comes before 0016, 0017 and 0018, because each candidate changes what
  they build: the ingest pipeline (1), the model and its dimension (2), or a
  second model and the search pipeline (3).

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (2.4, 4.3, 4.4, 7.3, 7.4, open question 2)
- Notes: `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`
- Parent: 0011
