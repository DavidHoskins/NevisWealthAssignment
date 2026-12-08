---
date: "2026-12-08"
type: plan
ticket: "0065"
status: approved
---

# 0065: System Explainer Up to Date After 0052-0059 (lean plan)

Fix the stale sections, then check every code reference. Documentation
only, checked by commands. No stack.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Baseline | `git diff --stat 63a7846..master -- app tests Makefile docker-compose*.yml`; the stale-text grep; a reference script (`refs.sh`: each `` `path:a-b` `` → file exists, `b` ≤ line count) | Output in the validation record |
| 2. Facts | Read the changed code: `embedding_model.py` (the wait), `health.py`, `opensearch.py` (`live_model_state`), `docker-compose.yml` (`start_period`, no Ollama port), `Makefile` (`seed`) | Notes with line numbers in the validation record |
| 3. Edit | Sections 1.3, 1.4, 3.5, 8.2, 10.1, 10.2, 12 and the front matter; added from the 0064 review and the build brief: 2.7, 5.5, 6.5, 7.3, 7.4, 8.4, 10.3; references in the moved files updated | Read-through |
| 4. Checks | Stale-text grep; `refs.sh` (0 out of range); `ste_check.py` with the changed sections listed; `make check` | Output in the validation record |

## Not done

- No rewrite of unchanged sections; their long sentences stay.
- No design or ADR change.

## Decisions

- Section 12 keeps its ten items as history, each with "Fixed in" and the
  ticket, because the explainer is an internal record; this is the one
  place where ticket numbers stay.
- References in files that did not change since `63a7846` are checked for
  range only, not reread.
- Scope addition (0064 review): the 7.3 caution about `make eval`
  overwriting the 0047 runs is no longer true; 7.3, 7.4 and 10.1 follow
  the new `EVAL_RESULTS` default and the `make eval-report` stop.
- The stale-text grep also runs over the file with its lines joined,
  because a phrase such as "40 minutes" can wrap over two lines.
- The validation record is
  `meta/validations/2026-12-08-0065-system-explainer-up-to-date.md`.
