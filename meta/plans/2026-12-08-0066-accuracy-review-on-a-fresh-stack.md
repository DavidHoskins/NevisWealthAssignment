---
date: "2026-12-08"
type: plan
ticket: "0066"
status: complete
---

# 0066: Accuracy Review on a Fresh Stack (lean plan)

Check the claims by script first, then run every command on a fresh
stack, then fix and recheck. Documentation and live commands; no code.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Claim inventory | `claims.sh`: grep numbers with units, `[A-Z_]{4,}` variables, `make [a-z-]+`, paths, endpoints, status codes, quoted log lines from the documents in scope; one row each | Table in the validation record |
| 2. Mechanical checks | Variables and defaults against `app/config.py` and `.env.example`; targets against the `Makefile`; paths exist; log strings in `app/`; evaluation figures against the notes; link check with no `pending` | Output in the validation record |
| 3. Fresh stack (stack turn, **user gate**: `make clean`) | WSL script: `make clean`, `make up` (timed), `make seed`; `QUICKSTART.md` commands in order; every request in `README.md`, `docs/api.md`, `docs/examples.md`; `/docs`, `/openapi.json`; restart (`make down`, `make up`, `/health`, one search) | Every command, output and exit code in the validation record |
| 4. Without make | `make down`; `.env` set aside; the documented commands; `/health`; one search with the placeholder key; `docker compose down`; `.env` restored; `make up`; `make seed` | Output in the validation record |
| 5. Tests | `make check`; `make test-integration`; `make -n eval`, `make -n eval-report` | Output in the validation record |
| 6. Fix and recapture | Wrong claims fixed; changed outputs pasted; notes under the examples rechecked; design or ADR factual errors fixed and listed | Diff and a "fixed" column in the claim table |
| 6a. Review items | The eight items from the epic's reviews (ticket, "Items from the epic's reviews"): README brief examples, chunk unit, "the dev stack", the redeploy window, the restart figures, design 6.1 and 6.6, explainer 1.4, 3.5, 8.2 and 12, `QUICKSTART.md` step 6 hints | Each item in the "fixed" list of the validation record; the chunk unit checked live with the ingest pipeline's `_simulate` |
| 7. Final checks | `ste_check.py` and the terms grep on all documents in scope; `link_check.py` (no `pending`); `wc -l` limits; `make check` | Output in the validation record |

## Not done

- No code change. A code bug found here is reported, with a proposed
  ticket.
- No full `make eval` run (a long run on its own stack, and it overwrites
  recorded results by default); the commands are checked with `make -n`.
- No STE rewrite of the design or the ADRs.

## Decisions

- Phase 3 runs before the fixes, so the record shows the documents as
  merged; phase 7 reruns only the checks that a fix touched, plus the
  final checks.
- The dev stack ends seeded with `data/seed.json` only: extra records from
  the documented create and upload steps are deleted (by ID, as 0057
  did), or the stack is reset and reseeded at the end.
- The validation record is
  `meta/validations/2026-12-08-0066-accuracy-review-on-a-fresh-stack.md`.
