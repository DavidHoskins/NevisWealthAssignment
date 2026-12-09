---
date: "2026-12-08"
type: plan
ticket: "0067"
status: complete
---

# 0067: Final Documentation Polish (lean plan)

Text edits from the 0066 review, then the standard checks. Documents only;
configuration-style work, checked by commands (CLAUDE.md rule 3).

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Hit rates | Read each source for "address proof" and the bill: 0045 probe, 0047, 0050 notes; 0057 and 0066 validations | Each figure quoted with its source line in the validation record |
| 2. Edits | Ticket items 1-9 | `git diff` |
| 3. Checks | `ste_check.py` and `link_check.py` on `README.md`, `QUICKSTART.md`, `docs/*.md`; `wc -l`; grep for "CJK", "first 8 s", "150-word"; `make check` | Output and exit codes in `meta/validations/2026-12-08-0067-final-doc-polish.md` |

## Not done

- No code change, no stack, no simplify.
- No brief example as the README's full example (skipped by the user).
- The design and the trade-offs document keep "CJK" where it describes the
  character cap; only the token definitions change.
