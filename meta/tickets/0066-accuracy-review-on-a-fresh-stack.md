---
ticket_id: 0066
title: "Accuracy Review on a Fresh Stack"
date: "2026-12-08T23:59:00+00:00"
author: DavidHoskins
type: task
status: todo
priority: high
parent: "0060"
tags: [documentation, review, validation, ste]
---

# 0066: Accuracy Review on a Fresh Stack

**Type**: Task
**Status**: Todo
**Priority**: High
**Author**: DavidHoskins

## Summary

Verify every factual claim in the documents that 0061-0065 changed, against
the code, the `Makefile`, the compose files, `data/`, `scripts/` and the
recorded validations. Run every command in `QUICKSTART.md`, `README.md`,
`docs/api.md` and `docs/examples.md` on a fresh stack. Recapture the
outputs that changed. Fix what is wrong.

## Context

0061-0065 write and rewrite about 1,000 lines of documentation without the
stack, from recorded outputs. The user asked for "a review on this to
confirm everything is accurate to the best of our ability". The last full
run of the examples was 0057's, before 0059 changed the restart
behaviour.

## Requirements

- **Claim inventory.** A script lists, per document (`README.md`,
  `QUICKSTART.md`, `docs/*.md`, the explainer's changed sections): every
  number with a unit or a default, every environment variable, every
  `make` target, every path, every endpoint and status code, every quoted
  log line. Each one gets a source and a result: `ok`, `fixed`, or
  `unverifiable` with a reason.
- **Mechanical checks:**
  - each environment variable and default against `app/config.py` and
    `.env.example`;
  - each `make` target against the `Makefile` (`.PHONY`, `help`);
  - each path exists;
  - each log message string is in `app/` (grep);
  - each figure from an evaluation against its note;
  - the link check over `README.md`, `QUICKSTART.md` and `docs/*.md`,
    with no `pending` list: 0 broken.
- **Fresh stack (user gate: `make clean` deletes the dev stack's data).**
  In one WSL script, with timings:
  - `make clean`, `make up` (time to return), `make seed`;
  - every command in `QUICKSTART.md` as written, in order, including the
    create-and-upload step and the key command;
  - every request in `README.md`, `docs/api.md` and `docs/examples.md`,
    with status codes;
  - `/docs` and `/openapi.json` answer `200`; the `Authorize` scheme is
    `X-API-Key`;
  - the restart: `make down`, `make up`, then `/health` and one search
    (both `200` once `make up` returns);
  - the path without make, as written (`.env` set aside, then restored,
    as in 0057);
  - `make check` and `make test-integration`;
  - `make -n eval` and `make -n eval-report` (the commands only).
- **Recapture.** Each response that differs from the documents (apart
  from IDs and times) is pasted as returned, IDs shortened as now. The
  notes under each example search are checked against the new responses;
  "address proof" states what this run gave.
- **Fixes.** Every wrong claim fixed in the document that holds it. A
  clear factual error found in the design or an ADR on the way is fixed
  and listed (CLAUDE.md rule 7 under `/orchestrate`). Anything else is
  listed for the user.
- **Final STE and terms check** on all documents in scope.

## Acceptance Criteria

- [ ] The claim table covers each document in scope; no claim is left
      without a result.
- [ ] Every command in `QUICKSTART.md`, `README.md`, `docs/api.md` and
      `docs/examples.md` was run on the fresh stack; command, output and
      `(exit N)` are in the validation record.
- [ ] Every shown output matches the recorded run (IDs and times aside).
- [ ] The link check: 0 broken. The STE check: no blocking finding
      outside the listed exceptions. `wc -l` limits hold.
- [ ] `make check` and `make test-integration` pass.
- [ ] The dev stack is left running and seeded, as the user had it.

## Open Questions

- None for the plan. **User gate at run time:** `make clean` on the dev
  stack; the orchestrator asks before that step.

## Dependencies

- Blocked by: 0061, 0062, 0063, 0064, 0065
- Blocks: none

## Drafting Notes

- Runs on its own after both lanes merge; it may touch any document in
  the epic.
- The design and the ADRs get facts checked only where a user-facing
  document cites them, plus a grep of their key figures (threshold,
  timeouts, `start_period`, line counts) against the code. They are not
  rewritten (epic 0060, STE scope).
- "address proof" varies by upload: the run is not repeated until the
  bill appears; the documents say what this run gave.

## References

- Epic 0060: checks, terms, STE rules
- `meta/validations/2026-12-08-0057-quick-start-to-a-first-search.md`
  (the method for the recapture and the path without make)
- `meta/validations/2026-12-08-0059-health-uses-live-model-state.md`
  (restart timeline)
- `app/config.py`, `.env.example`, `Makefile`, `docker-compose*.yml`,
  `data/seed.json`, `scripts/seed.py`
