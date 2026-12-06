---
ticket_id: 0019
title: "Client Mapping and Analyzers"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0011"
tags: [bootstrap, opensearch, mappings, analyzers]
---

# 0019: Client Mapping and Analyzers

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the `clients-v1` mapping with the custom analyzers from 2.1, created by
the index step from 0018, and check each analyzer with `_analyze`.

## Context

"NevisWealth" must match `john.doe@neviswealth.com`. The `standard` tokenizer
can't do that, so email needs its own analyzers (ADR-0003). Word beginnings,
3-character fragments and diacritic folding are set up in the mapping (2.1).

## Requirements

- Analyzers: `email_parts`, `email_prefix` (index only), `url_parts`,
  `name_text`, `name_prefix` (index only), `trigram`, as in 2.1. The
  index-only analyzers search with their plain counterparts.
- Fields as in 2.1:
  - `first_name` and `last_name`, with `.prefix`, both copied to `full_name`
  - `full_name` with `.prefix` and `.trigram`
  - `email` as a `keyword` with a lowercase normaliser, plus `.parts`,
    `.prefix` and `.trigram`
  - `description` with the `english` analyzer
  - `social_links` with `url_parts` (indexed, not searched)
- Tests are written first.

## Acceptance Criteria

- [ ] `_analyze` gives the 2.1 examples (integration):
  - `email_parts` on `john.doe@neviswealth.com` → `john`, `doe`,
    `neviswealth`, `com`
  - `email_prefix` output includes `nevisw`
  - `url_parts` on `linkedin.com/in/johndoe` → `linkedin`, `com`, `in`,
    `johndoe`
  - `name_text` on `José` → `jose`; `name_prefix` → `jo`, `jos`, `jose`
  - `trigram` on `neviswealth` → `nev` … `lth`
- [ ] Given an empty cluster, `clients-v1` and the `clients` alias are
      created; a second run leaves them untouched (integration).
- [ ] A saved client matches "John Doe" on `full_name`, and a `term` on
      `email` in upper case (integration).

## Open Questions

- None.

## Dependencies

- Blocked by: 0013, 0018
- Blocks: client search (a later step)

## Assumptions

- None.

## Technical Notes

- 0013's scratch client mapping is a starting point for the email and trigram
  fields.
- If 0013 led to replacing the fuzzy clause, nothing changes here: fuzziness
  is set at query time, not in the mapping.
- The client query (4.2: clauses, boosts, fuzziness) is a later step. Tests
  here use plain queries only, to show the mapping works.

## Drafting Notes

- None.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (2.0, 2.1, 3.1)
- Notes: 0013's notes
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0007-opensearch-single-store.md`
- Parent: 0011
