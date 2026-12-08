---
date: "2026-12-08T23:59:00+00:00"
type: pr
ticket: "0066"
branch: ticket/0066-accuracy-review-on-a-fresh-stack
base: 7820e2b
---

# 0066: Accuracy Review on a Fresh Stack

## Summary

Every claim in the documents of epic 0060 was checked against the code and
the records, and every documented command was run on a fresh stack. The
outputs that changed are recaptured. Nine wrong claims and the eight
review items of the epic are fixed. No code changed. The dev stack ends up
and seeded with `data/seed.json` only.

## Changes

- **Recaptured outputs** (`README.md`, `QUICKSTART.md`, `docs/api.md`,
  `docs/examples.md`). The IDs, times and generated summaries of this run.
  `utility bill` now has a similarity of 0.655 (was 0.572). In this run,
  `address proof` returned Mary Smith only, with the uses line "Record of
  payment, billing information, utility usage" (0.285). The 0057 run, with
  the bill found (0.948), is now "an earlier run". Why: the documents must
  show what the API returns. Effect: the explainer's "weak point" (6.8)
  cites the same run.
- **The brief's examples in the README.** One line each for `NevisWealth`
  and `address proof`, with links to Example queries and Key limitations.
  149 lines.
- **The chunk unit.** "150 words" becomes "150 tokens" in the README,
  `docs/api.md`, `docs/operations.md`, the trade-offs document, design 2.4
  and explainer 5.6. Why: the ingest pipeline's `_simulate` showed 150
  analyser tokens per chunk (150 English words, or 150 CJK characters).
  The open item on the tokenizer leaves explainer 13.
- **The restart window** (`docs/operations.md`, trade-offs, explainer 3.5
  and 8.2, design 8.7). Each place says which part each figure is: about
  24 s until OpenSearch answered, then about 17 s for the model load,
  about 40 s of `503` in all; 8 s of a stale `DEPLOYED` record at the start
  of the load. Searches fail until the redeploy ends, not only for 8 s.
  The design's "15-20 s" is gone.
- **"Does not touch the stack"** becomes "does not change the stack from
  `make up` or its data" (`docs/evaluation.md`, `docs/operations.md`), to
  avoid confusion with the test and eval stacks.
- **`QUICKSTART.md` step 6.** The `detail` of the response gives the cause
  of a status other than `201`, with hints for `401` and `503`. An empty
  `CLIENT` gives `404` `Not Found` on the upload. 98 lines.
- **Design and explainer facts.** Design 6.6: the `EVAL_RESULTS` default
  is `meta/evaluation/local`. Design 6.1: the empty `tests/evaluation/`
  package. Explainer: section 12 is not the only place that names
  tickets; 1.4 uses "the live state" as 3.5 does; 8.2 has no phrasal verb.

## Tests and validation

Documentation and live commands, so checked by commands. The record is
`meta/validations/2026-12-08-0066-accuracy-review-on-a-fresh-stack.md`.

- Claim inventory: 888 claims in 10 documents; 0 wrong by the mechanical
  checks, 9 wrong by hand, all fixed.
- Fresh stack after `make clean` (user-approved): `make up` 192 s,
  `make seed` 3 clients and 4 documents. Every request in the four
  documents gave the documented status. `/docs` and `/openapi.json` `200`,
  header `X-API-Key`.
- Restart (`make down`, `make up`): 48 s; `/health` and the first search
  `200` at once.
- Without make, `.env` set aside and restored: `/health` `200`, searches
  `200`.
- `make check`: exit 0, 1276 passed, 100% coverage.
  `make test-integration`: exit 0, 82 passed.
- `make -n eval`, `make -n eval-report`: the documented commands.
- Final checks: STE 0 blocking, 128 links 0 broken with no pending list,
  98 and 149 lines, no banned term or ticket number.
- At close: `make check` again (see the review).

## Review

One round (lean mode), with three lenses: correctness, brief compliance
and documentation. The review is
`meta/reviews/prs/0066-accuracy-review-on-a-fresh-stack-review-1.md`. The
verdict is COMMENT. There are no critical or major findings, so nothing
was fixed. The correctness lens matched every recaptured output to the
record, field by field, and the restart figures to 0059. The brief lens
found every deliverable of the brief met. These comments stay:

- Minor: design line 46 still says "150-word chunks".
- Minor: "the first 8 s" is exact where 0059 measured about 8 s
  (`docs/operations.md`, explainer 3.5, design 8.7).
- Minor: "A token is one English word, or one CJK character" is too
  absolute (numbers and hyphens), and "CJK" is not explained.
- Minor: `docs/api.md` "It also makes" now follows "a token"; ragged wraps
  in `docs/api.md`, `docs/operations.md` and the trade-offs document.
- Minor: "the model" alone in `docs/operations.md` and explainer 6.8.
- Minor: the README shows the brief's `address proof` example only as a
  failure, without the hit rates.
- Suggestions: a brief example as the README's full example, a clearer
  "Fix the cause" in `QUICKSTART.md`, Example queries in the README's top
  links, and a "token" row in the terms table.

## Commits on the branch

- `4643a81` Accuracy review on a fresh stack: fixes and recaptured outputs
  (ticket 0066)
- To come: the review, the close edits and this document.
