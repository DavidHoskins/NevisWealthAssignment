---
ticket_id: 0013
title: "Expensive Queries Setting (Open Question 3)"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: spike
status: draft
priority: high
parent: "0011"
tags: [opensearch, search, security, spike]
---

# 0013: Expensive Queries Setting (Open Question 3)

**Type**: Spike
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Answer open question 3 by hand, with curl against the dev stack. Does
`search.allow_expensive_queries: false` block any query type the design
uses: nested, neural, `hybrid`, or `multi_match` with `fuzziness`?

## Context

The startup check is meant to set this to `false`, as protection against
expensive query types on user input (4.1). In Elasticsearch the setting also
blocks fuzzy queries, and the client query uses `fuzziness: AUTO` (4.2), so
fuzzy queries are covered too.

## Requirements

Research questions, with the setting `false`:

1. Which of the query shapes from 4.2 and 4.3 run, and which are rejected?
   - `term` on a lowercase-normalised `keyword`
   - `multi_match`, with and without `fuzziness`
   - `match` on a trigram subfield
   - `hybrid` with a nested `neural` sub-query (on 0012's setup)
2. If a shape the design uses is rejected, what are the options?

Time-box: half a day.

## Acceptance Criteria

- [ ] Each question has a written answer, with the commands and outputs that
      prove it, under `meta/notes/`.
- [ ] Open question 3 is marked resolved in the design, and the ⚠️ note in
      4.1 is replaced by the answer.
- [ ] Design 1.2, row 2 is final: "(subject to open question 3)" is removed,
      or, if the user drops the setting, so is the setting, and 4.1 says why.
- [ ] If a query type the design uses is blocked, the user chooses between
      dropping the setting and replacing the clause, and 4.1 or 4.2 records
      the choice.
- [ ] The setting is put back as it was, and what the spike created is
      deleted.

## Open Questions

- None beyond the research questions above.

## Dependencies

- Blocked by: 0012
- Blocks: 0014, 0016, 0019

## Assumptions

- 0012's scratch documents setup can be reused before it's deleted, or
  recreated from its notes.

## Technical Notes

- The setting is cluster-wide: restore it at the end.
- A minimal scratch client index (`spike-clients`) needs only the fields the
  shapes use: `email` with `.parts` and `.trigram`, and `full_name`.

## Drafting Notes

- This is a spike, so it has no tests. Its outcome is applied in 0016 and
  covered there by tests.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 4.1, 4.2, 4.3, open question 3)
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`
- Parent: 0011
