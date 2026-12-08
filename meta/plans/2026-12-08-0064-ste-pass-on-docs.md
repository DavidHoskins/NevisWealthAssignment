---
date: "2026-12-08"
type: plan
ticket: "0064"
status: approved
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

## Not done

- No change to `docs/api.md`, `docs/trade-offs-and-next-steps.md`, the
  README or `QUICKSTART.md`.
- No `Makefile` change (the `EVAL_RESULTS` default is the user's call).
- No new outputs in `docs/examples.md`: 0066 recaptures.

## Decisions

- Tables stay tables; their cells are checked for terms, not length.
- The redaction rules in `configuration.md` stay as precise lists, since
  they are a specification; only their sentences are shortened.
- `operations.md` keeps its step numbers 1-7 for the startup check, since
  the explainer and the design use them.
- The validation record is
  `meta/validations/2026-12-08-0064-ste-pass-on-docs.md`.
