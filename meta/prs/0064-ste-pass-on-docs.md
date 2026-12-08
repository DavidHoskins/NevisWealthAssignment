---
date: "2026-12-08T23:59:00+00:00"
type: pr
ticket: "0064"
branch: ticket/0064-ste-pass-on-docs
base: 74581e5
---

# 0064: STE Pass and Open Review Comments on `docs/`

## Summary

The five `docs/` files (`operations.md`, `configuration.md`,
`evaluation.md`, `examples.md`, `development.md`) are now in ASD-STE100
Simplified Technical English and use the epic's terms. The open review
comments on them are fixed, and their links point to the new lane A and
0062 targets. Every lane B contract anchor is kept. `make eval` now
writes to a folder that git ignores, so a default run no longer
overwrites the recorded runs.

## Changes

- **STE rewrite of the five files.** Long sentences are split or made
  into lists, contractions are removed, passive voice is made active
  where the actor is known, and the terms follow epic 0060. The
  validation record has a fact map per paragraph: no fact was removed.
  This affects only readers. Headings with contract anchors are the
  same, so links from other documents still work.
- **Health (`docs/operations.md`).** The stored model record reads
  `DEPLOYED` for about 8 s at the start of a redeploy. `/health` and
  `make up` wait for the live state. A restart of OpenSearch alone gives
  `503` for about 40 s. The sources are 0059 validation 1.3 and 4.2. The
  `make up` row now says what "healthy" means.
- **Links.** The uses-line link goes to `api.md#documents`, and the
  `.env` paragraph links to `../QUICKSTART.md`. `examples.md` links to
  `api.md#search` and `trade-offs-and-next-steps.md#known-limitations`.
  `api.md` and `QUICKSTART.md` come from lane A (0061, 0063). Until
  those are merged, the link check lists the links as `pending`.
- **Evaluation.** A "Recorded runs" table says what `meta/evaluation/0047`
  and `0050` hold, and gives the command for the runs behind the 0.56
  threshold: `make eval-report EVAL_RESULTS=meta/evaluation/0050`.
- **`make eval` default (`Makefile`, `.gitignore`).** `EVAL_RESULTS`
  defaults to `meta/evaluation/local`, which git ignores. `make
  eval-report` stops with a message when that folder has no
  `*/run.json`. Before this change, it printed the old 0047 runs. The
  help text gives the default. No other target changes.
- **Examples.** The uses-line rule is stated as seen in the recorded runs,
  not as a general rule.
- **Development.** The agent workflow paragraph now matches the
  orchestrate skill (lean mode, lanes, unattended run).
- **Trade-offs (`docs/trade-offs-and-next-steps.md`).** "five larger
  models" is now four larger models and the MiniLM baseline (0062
  review). At close, the "A restart of OpenSearch alone" limitation was
  made to agree with `operations.md`. The `503` window is about 40 s in
  all, and the model load is about 17 s of it. The old text gave 15 to
  20 s for the whole window (0059 validation 4.2).
- **Epic 0060 (at close).** The open question about the `make eval`
  default and the "no `Makefile` change" assumption now record that the
  user approved the fix and that 0064 made it.

## Tests and validation

Documentation and configuration, so it is checked by commands. The
record is `meta/validations/2026-12-08-0064-ste-pass-on-docs.md`.

- `ste_check.py` on the five files and the trade-offs file: 0 blocking
  findings (exit 0). Each listed finding that stays has a reason in the
  record. At close, the re-run gave the same findings after the
  trade-offs edit. The one new passive sentence was made active.
- `link_check.py --pending=…`: 77 links, 0 broken, 5 pending for the
  lane A contract (exit 0), before and after the close edits.
- `make -n eval` writes under `meta/evaluation/local`.
  `make eval-report` with no runs prints the message and exits 2.
  `make eval-report EVAL_RESULTS=meta/evaluation/0050` prints the tables
  for the three runs (exit 0). `git check-ignore` matches the folder.
- `make check`: exit 0, 1276 passed, 100% coverage. It ran in build and
  again at close.

## Review

One round (lean mode), with three lenses: correctness, documentation and
code quality. The review is
`meta/reviews/prs/0064-ste-pass-on-docs-review-1.md`. The verdict is
COMMENT, with no critical or major findings, so nothing was fixed. These
comments stay:

- Minor: "does not touch the stack" in `docs/evaluation.md:18` and
  `docs/operations.md:26` comes after text about `nevis-eval` or
  `nevis-test`. The reader can take it to mean that stack. 0066 can name
  the stack from `make up`.
- Minor: Health ties the search failures to the 8 s window. They last
  until the redeploy ends.
- Minor: `docs/development.md` omits "or that a ticket reserves for the
  user" from the third approval point. The old text had the same gap.
- Minor: the design doc (line 1567) and the system explainer (lines
  1385-1389) still give the old `EVAL_RESULTS` default. The explainer
  also warns that a default run overwrites the 0047 runs. Proposed fix:
  0065 for the explainer, 0066 for the design doc.
- Minor: the lane A links are `pending` until 0061 and 0063 are merged.
- Minor: the fact map does not note that "dev stack" became "stack".
- Minor: the guard message hard-codes `meta/evaluation/0050` and goes to
  stdout.
- Suggestions: "On other computers" in `configuration.md:192`, some
  awkward STE wordings, and the `*/run.json` rule in two places
  (`Makefile` and `report.py`). The plan put the empty-folder check in
  the `Makefile` on purpose.

## Commits on the branch

- `b25f008` STE pass on docs/ and a safe make eval default folder (ticket
  0064)
- To come: the review, the close edits and this document.
