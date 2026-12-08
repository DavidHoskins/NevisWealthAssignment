---
date: "2026-12-08"
type: plan
ticket: "0055"
status: complete
---

# 0055: Correct the Document-Search Explanation (lean plan)

Rewrite four passages so they match `app/search/queries.py:64-95`. No code
changes; the evidence is checked by commands.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Evidence (before) | In WSL: `grep -n` the claims in README, design and note; `grep -ci utility` on each bill's title and content in `data/evaluation/documents.json` and the smoke texts; quote `queries.py:72-76` and `:83-87`, `documents.v2.json` (`english`) and `documents-hybrid.v1.json` (0.3 / 0.7); cite the radial test's keyword check (`test_radial_search.py:94`) and the 0.58 / 0.477 cosines (0050 validation and note) | Command outputs in the PR doc |
| 2. Docs | **README Search** (`:397-404`), replacing the document sentence: "Documents are found by keywords or by meaning, and a document found either way is returned. Keywords: the title or the content holds the query's words: all of them for a query of one or two words, three quarters (rounded down) of a longer one, in the same field. Meaning: one of its chunks (its content in pieces, plus one per phrase of its uses line) reaches a cosine similarity of `SEARCH_DOCUMENT_MIN_SIMILARITY` (0.56) with `q`; the threshold applies only here. The two scores are normalised and combined, 0.3 keywords and 0.7 meaning." The 0.56 sentence stays until 0056. **README "utility bill" note** (`:469-470`): "Mary matches on her description's words. The bill matches by meaning: it never says "utility", so the keywords don't match, but its content chunk scores 0.58." **README Known limitations** (`:678-681`): "The cost: "utility bill" no longer finds the gas bill. It doesn't say "utility", so the keywords miss it, and its best chunk scores 0.477." **Note** (`:113-117`): the same correction, with "(corrected 2026-12-08: keyword matches are returned at any threshold; the gas bill has no keyword match)". **Design 4.4** (`:922-924`): "(0.477; it has no "utility", so no keyword match either)" | Phase 1's greps again (after): old phrases gone; `make check` |

## Not done

- No other README change, and no ticket-number removal (0056).
- Design 4.3 already describes the two sub-queries correctly; untouched.

## Decisions

- The note is corrected in place with a dated marker, keeping the
  decision record honest.
- "Three quarters, rounded down" follows OpenSearch's `minimum_should_match`
  percentage rule; stopwords (`english` analyser) don't count as words,
  which needs no mention for the README's examples.
