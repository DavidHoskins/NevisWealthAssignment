---
date: "2026-12-08"
type: pr
ticket: "0055"
branch: ticket/0055-correct-the-document-search-explanation
---

# 0055: Correct the Document-Search Explanation

## Summary

The README, design 4.4 and the 0050 note now describe the document query as
`app/search/queries.py` builds it. A `hybrid` query returns every document
matched by keywords or by meaning. The similarity threshold applies only to
the meaning side, and the two scores are combined 0.3 / 0.7. Docs only, no
code change.

## Changes

- **README Search** (`README.md:398-409`). What: the document sentence now
  says both ways match and both are returned. It gives the keyword rule (all
  words of a one- or two-word query, three quarters rounded down of a longer
  one, in one field) and says the threshold applies only to meaning. It also
  gives the 0.3 / 0.7 combination. Why: "a document counts only if one of
  its chunks reaches…" read as if keyword matches were filtered too.
  Evidence: `queries.py:72-76` (`multi_match`, `title^2` + `content`,
  `AT_LEAST_MOST_WORDS = "2<75%"` at `:4`), `queries.py:78-90` (nested
  `neural`, `min_score` from the threshold), `documents.v2.json:30,34`
  (`english`), `documents-hybrid.v1.json` (`min_max`, weights
  `[0.3, 0.7]`). Effect: the 0.56 provenance sentence stays as it was;
  0056 rewrites the section.
- **README "utility bill" example** (`README.md:474-476`). What: Mary
  matches on her description's words, and the bill matches by meaning
  (content chunk 0.58). Why: the old text said the bill matched on "bill" in
  its title. A two-word query needs both words in one field, and neither
  bill says "utility". Evidence: `data/evaluation/documents.json:12-13`
  (electricity bill) and `:124-125` (gas bill) give 0 for `grep -ci utility`.
  `tests/integration/test_radial_search.py:94` asserts that the keyword
  sub-query alone returns `[]` for "utility bill". The 0.58 is from the 0050
  validation `:2298`.
- **README Known limitations** (`README.md:684-686`), **0050 note**
  (`:113-117`, with a dated correction marker) and **design 4.4** (`:923`).
  What: the gas bill is missed because it has no "utility" (no keyword
  match) and its best chunk scores 0.477. Why: they said keywords don't
  bring it back "since a document is returned only when a chunk reaches the
  threshold", which is false: keyword matches are returned at any threshold.
  Evidence: the data text and the radial test above, and 0.4772 in the 0050
  note `:38` and validation `:1626`. Effect: none on code. The note keeps
  its decision and only its reasoning is corrected.

## Tests and validation

No code, so the checks are commands, recorded in
`meta/validations/2026-12-08-0055-correct-the-document-search-explanation.md`:

- Before: `grep` finds "counts only if", "Keywords don't", "returned only
  when" and "keywords alone don't" in the README (`:399`, `:679-680`), the
  design (`:923`) and the note (`:113-114`). After: none (`grep` exit 1),
  and the new wording is found.
- "utility" appears in neither bill's title or content.
- `queries.py`, the mapping and the pipeline are quoted. The radial test's
  keyword check and the cosines are cited.
- `make check` on the branch: 1249 passed, 100% coverage. It was re-run at
  close (see the report).

## Review

One round (lean mode), with two lenses: correctness and documentation.
Verdict COMMENT
(`meta/reviews/prs/0055-correct-the-document-search-explanation-review-1.md`).
There were no critical or major findings, so nothing was fixed. Left as
comments for 0056, which rewrites these sections:

- minor: in the note, the dated parenthetical sits between the claim and
  its evidence;
- suggestions: the "content chunk" also holds the title; the 0050 note's
  unchanged "a content match" (`:76-77`) could be read as a keyword match;
  the 0.56 provenance sentence is no longer next to the threshold; stopwords
  don't count toward the keyword rule.

## Commits on the branch

- `475a699` Correct the document-search explanation (ticket 0055)
- Uncommitted, for the orchestrator: the review, this PR doc, and the ticket
  and plan status changes.
