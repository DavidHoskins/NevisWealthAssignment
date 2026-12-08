---
date: "2026-12-08"
type: pr
ticket: "0062"
branch: ticket/0062-trade-offs-and-next-steps
---

# 0062: Trade-offs and Next Steps Document

## Summary

A new document, `docs/trade-offs-and-next-steps.md`, in STE, gives a Nevis
reviewer the reasoning in one place: twelve trade-offs (Decision, Why,
Cost, Evidence), one table of evaluation results with caveats, all known
limitations, and 25 next steps in priority order with "Why not now". It
holds the content of the README's Trade-offs, Known limitations and Future
work sections, which 0063 removes from the README. Documentation only.

## Changes

- **`docs/trade-offs-and-next-steps.md` (new, 380 lines).**
  - What: sections Purpose, Trade-offs (`#trade-offs`), Evaluation
    evidence (`#evaluation-evidence`), Known limitations
    (`#known-limitations`), Next steps (`#next-steps`, with
    `#deployment`). Each trade-off links to its ADR or note.
  - Why: the brief tests decision-making trade-offs; the reasoning was in
    the README, the 2,200-line design, the ADRs and the notes.
  - Effect: lane B's link contract anchors exist for lane A. Links to
    `QUICKSTART.md` and `docs/api.md` are pending until 0061 and 0063 merge.
    No code, design or ADR change.
- **`meta/validations/2026-12-08-0062-trade-offs-and-next-steps.md` (new).**
  - What: the source map (each README, design 8.7, Future Work, build
    order and review item to its target), a fact table for every figure,
    the check output and the STE exceptions.
  - Why: CLAUDE.md rule 3 for documentation with no code; the ticket asks
    for both maps.
  - Effect: 0066 can re-check each figure against its source.

## Tests and validation

Recorded in the validation record: STE check 0 blocking findings (one
`ING` exception, a quoted query); link check 57 links, 0 broken, 2
pending; no ticket numbers or `meta/(tickets|plans|validations)` paths in
the prose; no "Do not use" terms; `make check` passed. The review's
correctness lens re-checked 40 fact-table rows against their source lines
and found all correct. `make check` passed again at close.

## Review

One round (lean mode), verdict COMMENT:
`meta/reviews/prs/0062-trade-offs-and-next-steps-review-1.md`. No
`critical` or `major` findings, so nothing was fixed.

Comments left (7 minor, 10 suggestions), because lean mode fixes only
blockers and none of them misleads a reviewer:

- "Five larger models" includes the MiniLM baseline; four were larger
  (line 84).
- Evaluation table: ranges, "10th" and "margin" not explained; "uses line
  on" row is the whole-line pipeline.
- The per-phrase cost leaves out that the whole line had slightly fewer
  errors at its best threshold.
- Next steps 4 (synonym list) and 12 (idempotency key) and the deployment
  cut have thin reasons.
- STE slips the checker does not catch (phrasal verbs, some passive),
  vague words in the last table, and about 25-35 lines of repeated
  figures. The length (380 against 350) is accepted: no padding, every
  fact sourced.

0066 can take any of these in its accuracy pass.

## Commits on the branch

- `ac0870d` Add trade-offs and next steps document (ticket 0062)
- Close commit (this PR doc, the review, ticket and plan status), by the
  orchestrator.
