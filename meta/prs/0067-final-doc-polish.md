---
date: "2026-12-08T23:59:00+00:00"
type: pr
ticket: "0067"
branch: ticket/0067-final-doc-polish
base: a2f3843
---

# 0067: Final Documentation Polish

## Summary

The minor findings and the cheap suggestions of the 0066 review are fixed.
Documents only; no code and no stack.

## Changes

- **Chunk unit in the design overview.** "150-word chunks" becomes
  "150-token chunks (about 150 English words)", as in design 2.4.
- **"About the first 8 s"** in `docs/operations.md`, explainer 3.5 and
  design 8.7. Why: 0059 polled every 2-3 s.
- **Token definition** (`docs/api.md`, `docs/operations.md`, explainer
  5.6, design 2.4): about one English word; hyphens and slashes also split
  words and numbers; one character in Chinese text. Why: the old "one
  English word, or one CJK character" was too absolute, and 0066's
  `_simulate` checked only English words and one Chinese character. "CJK"
  stays only where the documents describe the 20,000-character cap.
- **Wraps and references.** `docs/api.md` "The ingest pipeline also
  makes"; `docs/operations.md` 86-93 re-wrapped with "embedding model";
  the trade-offs document's embedding model decision and uses line cost
  re-wrapped; design overview re-wrapped.
- **Explainer 6.8.** "the LLM" and "the model" become "the summary model";
  "Example queries" becomes `docs/examples.md`; the seed-load results are
  named.
- **README hit rates** (Key limitations): "In a first probe, the summary
  model named it for the bill in 4 of 10 tries. It named it in 6 of 6 and
  2 of 3 uploads in two evaluations, and in 2 of 3 seed loads." Each figure
  is checked against its source in the validation record. The trade-offs
  document now says "tries", not "uploads", for the probe.
- **Suggestions.** Example queries in the README's top links;
  `QUICKSTART.md` step 6 now says to correct the cause that the create
  command shows in its `detail`; a "token" row in the epic's terms table.

Effect on the rest: none on code. `README.md` is at its 150-line limit.

## Tests and validation

`meta/validations/2026-12-08-0067-final-doc-polish.md`:

- STE: 0 blocking in `README.md`, `QUICKSTART.md`, `docs/*.md` and the
  changed explainer sections.
- Links: 129 checked, 0 broken.
- `wc -l`: `QUICKSTART.md` 98, `README.md` 150.
- `make check`: exit 0, 1276 passed, 100% coverage.

## Review

One round, correctness and documentation lenses:
`meta/reviews/prs/0067-final-doc-polish-review-1.md`. Verdict COMMENT, no
critical or major finding. All 8 findings were fixed: the seed-load count
(2 of 3, not 1 of 2), "tries" for the 0045 probe, the operations token
definition, design 2.4's token definition, two wraps, the terms row and the
validation record. Left: "the model" in explainer 3.5 (clear from
context), and the "CJK and emoji" character-cap claims (not changed by
this ticket).

## Commits on the branch

- To come: the orchestrator commits the plan and the work.
