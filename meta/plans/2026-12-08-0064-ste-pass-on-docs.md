---
date: "2026-12-08"
type: plan
ticket: "0064"
status: complete
---

# 0064: STE Pass and Open Review Comments on `docs/` (lean plan)

One file at a time: baseline, rewrite, fact map, check. Documentation
only, checked by commands. No stack.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Baseline | `wc -l`; `ste_check.py` on the five files (counts per rule); headings and anchors list | Output in the validation record |
| 2. Rewrite | In this order: `operations.md`, `configuration.md`, `evaluation.md`, `examples.md`, `development.md`. Long sentences split; contractions out; passive to active where the actor is known; terms per the epic; the review comments fixed | Read-through per file |
| 3. Fact map | Per file: each paragraph's facts before and after; removed facts with the reason | Map in the validation record |
| 4. Sources | Each fixed comment with its source: 0059 validation 1.3, 4.2 for Health; `Makefile:9-10` and `meta/evaluation/` listing for Evaluation; the skill for Development | Table in the validation record |
| 5. Checks | `ste_check.py`; `link_check.py --pending=… docs/*.md`; anchors list unchanged for the contract; terms grep; `make check` | Output in the validation record |
| 6. `make eval` default (added in build) | `EVAL_RESULTS` defaults to `meta/evaluation/local`, ignored by git; `make eval-report` stops with a message when that folder has no runs; `docs/evaluation.md` names `meta/evaluation/0050` and the command to report on it. Configuration, so no tests | Before and after: `make -n eval`, `make -n eval-report`; after: `make eval-report`, `make eval-report EVAL_RESULTS=meta/evaluation/0050`, `git check-ignore`. Output in the validation record |
| 7. Trade-offs fix (added in build) | "five larger models" becomes four larger models and the MiniLM baseline, from the 0045 probe note | STE and link check on the file |

## Not done

- No change to `docs/api.md`, the README or `QUICKSTART.md`. The one
  change to `docs/trade-offs-and-next-steps.md` is phase 7.
- No change to `scripts/evaluation/report.py`: the empty-folder message
  is in the `Makefile` target.
- No new outputs in `docs/examples.md`: 0066 recaptures.

## Decisions

- Tables stay tables; their cells are checked for terms, not length.
- The redaction rules in `configuration.md` stay as precise lists, since
  they are a specification; only their sentences are shortened.
- `operations.md` keeps its step numbers 1-7 for the startup check, since
  the explainer and the design use them.
- The validation record is
  `meta/validations/2026-12-08-0064-ste-pass-on-docs.md`.
