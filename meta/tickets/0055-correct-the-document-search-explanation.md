---
ticket_id: 0055
title: "Correct the Document-Search Explanation"
date: "2026-12-08T23:30:00+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0051"
tags: [readme, documentation, search]
---

# 0055: Correct the Document-Search Explanation

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Make the README, the design and the 0050 note describe the document query
as `app/search/queries.py` builds it: a `hybrid` query that returns every
document matched by either sub-query, with the similarity threshold on the
meaning sub-query only.

## Context

Checked against the code (`app/search/queries.py:64-95`,
`documents.v2.json`, `documents-hybrid.v1.json`):

- `hybrid` has two sub-queries, and a document matched by either is
  returned. The search pipeline normalises each sub-query's scores
  (min-max) and combines them 0.3 keyword / 0.7 meaning.
- Keyword sub-query: `multi_match` over `title^2` and `content` (`english`
  analyser), default type `best_fields`, `minimum_should_match: "2<75%"`.
  After analysis, a query of one or two words needs all of them, and a
  longer one 75% (rounded down); with `best_fields` they must be in the
  same field.
- Meaning sub-query: nested `neural` with `min_score` = `(1 + 0.56) / 2`,
  so only chunks at cosine 0.56 or more count; a document's best chunk
  is its score.

What the docs say instead:

- `README.md:469-470`: the electricity bill matched "utility bill" on
  "bill" in its title. It can't: the title is "Electricity bill, March
  2026", neither title nor content says "utility", and a two-word query
  needs both words in one field. It matched by meaning (its content chunk
  scores 0.58). `tests/integration/test_radial_search.py:94` already shows
  the keyword sub-query alone returns nothing for it.
- `README.md:678-681`, `meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md:113-117`
  and design 4.4 (`:923-924`): keywords "don't bring back" the gas bill
  because "a document is returned only when a chunk reaches the
  threshold". Keyword hits are always returned; the gas bill is missed
  because it doesn't say "utility" and its best chunk is 0.477.
- `README.md:397-404`: "a document counts only if one of its chunks
  reaches…" reads as if it applied to keyword matches too.

## Requirements

- README Search: two ways to match, both returned; the keyword rule (all
  words of a one- or two-word query in one field, 75% of a longer one);
  the threshold on the meaning side only; the 0.3 / 0.7 combination.
- README Example queries: the "utility bill" note credits Mary's
  description by keywords and the bill by meaning (0.58).
- README Known limitations, the 0050 note's Decision section and design
  4.4: the gas bill is missed because it has no "utility" and its best
  chunk scores 0.477; keyword matches are always returned.
- Nothing else in those sections changes (0056 rewrites them later).

## Acceptance Criteria

- [ ] Each corrected claim names its evidence in the PR doc: the
      `queries.py` lines, the data text, and the radial test's keyword
      check.
- [ ] `grep` finds no "Keywords don't", "keywords alone don't", "returned
      only when" or "counts only if" in the README, the design or the
      note (command, before and after).
- [ ] `make check` passes (no code change).

## Open Questions

- None.

## Dependencies

- Blocked by: none
- Blocks: 0056

## Drafting Notes

- Lane B. Lean `/orchestrate` mode.
- The 0050 note is a record of a decision. The fix corrects its reasoning
  in place with a dated line, rather than rewriting history.

## References

- Review: major finding 1, top-5 fix 1
- Code: `app/search/queries.py`, `app/bootstrap/resources/`
- Design: 4.3, 4.4
