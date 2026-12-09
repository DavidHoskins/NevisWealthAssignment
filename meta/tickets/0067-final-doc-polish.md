---
ticket_id: 0067
title: "Final Documentation Polish"
date: "2026-12-08T23:59:00+00:00"
author: DavidHoskins
type: task
status: done
priority: medium
parent: "0060"
tags: [documentation, ste, review]
---

# 0067: Final Documentation Polish

**Type**: Task
**Status**: Done
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Fix the 8 minor findings and the cheap suggestions of the 0066 review
(`meta/reviews/prs/0066-accuracy-review-on-a-fresh-stack-review-1.md`).
Documents only.

## Context

0066 closed with verdict COMMENT: no critical or major finding, 8 minors
and 4 suggestions left as comments. The user approved one small ticket to
fix them before the assignment is sent.

## Requirements

1. Design overview (line 46): "150-word chunks" becomes 150-token chunks.
2. "The first 8 s" becomes "about the first 8 s" in `docs/operations.md`,
   explainer 3.5 and design 8.7.
3. The token definition in `docs/api.md`, `docs/operations.md` and
   explainer 5.6: about one English word; hyphens and slashes also split;
   one character in Chinese text (the only script `_simulate` checked).
   No unexplained "CJK".
4. `docs/api.md`: "It also makes" names the ingest pipeline; the paragraph
   is re-wrapped.
5. `docs/operations.md` 86-94: re-wrapped; "the model" becomes "the
   embedding model".
6. `docs/trade-offs-and-next-steps.md`: the ragged line breaks in the
   embedding model decision and in the uses line cost.
7. Explainer 6.8: "the LLM" and "the model" become "the summary model";
   "Example queries" names `docs/examples.md`.
8. `README.md` Key limitations: the measured hit rates of "address proof",
   each checked against its source.
9. Suggestions: Example queries in the README's top links; a clearer
   "Fix the cause" in `QUICKSTART.md` step 6; a "token" row in the epic's
   terms table.

Not done: a brief example as the README's full example (the user skipped
it).

## Acceptance Criteria

- [x] Items 1-9 done.
- [x] `wc -l`: `README.md` at most 150, `QUICKSTART.md` at most 100.
- [x] The STE check finds no blocking item in `README.md`,
      `QUICKSTART.md` and `docs/*.md`.
- [x] The link check finds 0 broken links.
- [x] `make check` passes.

## Dependencies

- Blocked by: 0066 (done)
- Blocks: sending the assignment

## Assumptions

- Lean mode. No code change, no stack.

## References

- Review: `meta/reviews/prs/0066-accuracy-review-on-a-fresh-stack-review-1.md`
- Hit rates: `meta/notes/2026-12-08-0045-uses-expansion-probe.md`,
  `meta/notes/2026-12-08-0047-evaluation.md`,
  `meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md`,
  `meta/validations/2026-12-08-0057-quick-start-to-a-first-search.md`,
  `meta/validations/2026-12-08-0066-accuracy-review-on-a-fresh-stack.md`
