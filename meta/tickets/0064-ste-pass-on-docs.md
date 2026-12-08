---
ticket_id: 0064
title: "STE Pass and Open Review Comments on docs/"
date: "2026-12-08T23:59:00+00:00"
author: DavidHoskins
type: task
status: todo
priority: medium
parent: "0060"
tags: [documentation, ste, operations, configuration, evaluation]
---

# 0064: STE Pass and Open Review Comments on `docs/`

**Type**: Task
**Status**: Todo
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Rewrite `docs/configuration.md`, `docs/operations.md`,
`docs/evaluation.md`, `docs/development.md` and `docs/examples.md` in
STE. Fix the open documentation comments on them. Move their README links
to the new targets. Keep every fact and every contract anchor.

## Context

A rough baseline count finds, in these five files, about 32 sentences over
25 words and about 30 lines with contractions. Open comments:

- `docs/operations.md` Health overstates how long the stored model record
  reads `DEPLOYED` (about 8 s at the start of the redeploy, 0059
  validation 1.3), and "they work" is ambiguous (0059 review).
- `docs/operations.md` does not say what happens when OpenSearch restarts
  under a running API: searches, uploads and `/health` answer `503` until
  the redeploy ends, about 40 s in the 0059 run (0059 suggestion).
- `docs/operations.md`: the `make up` row (0057 review).
- `docs/configuration.md` links the uses line to `../README.md#documents`;
  the explanation is elsewhere (0056 review). Its `.env.example` paragraph
  refers to "the README's Quick start".
- `docs/evaluation.md`: the default `EVAL_RESULTS` is
  `meta/evaluation/0047`, which holds the runs before one chunk per uses
  phrase, and the bge-m3 runs. The runs behind the 0.56 threshold are in
  `meta/evaluation/0050`. A default `make eval-report` shows the old runs,
  and a default `make eval` overwrites them with runs of the current code.
- `docs/examples.md`: a rule about the uses line is generalised from two
  runs (0057 review). Its links go to README sections that 0063 removes.
- `docs/development.md`: the agent workflow paragraph does not match
  `.claude/skills/orchestrate/SKILL.md` (lean mode, lanes).

## Requirements

- STE and the epic's terms list in all five files.
- Every fact kept, or listed as removed with a reason.
- The contract anchors in epic 0060 stay as they are.
- The comments above fixed:
  - Health: the stored record reads `DEPLOYED` for the first seconds of
    the redeploy; `/health` and `make up` wait for the live state; a
    restart of OpenSearch under a running API gives `503` until the
    redeploy ends.
  - The uses-line link goes to `api.md#documents`; "the README's Quick
    start" becomes a link to `../QUICKSTART.md`.
  - Evaluation: state which folder holds which runs, and give the command
    for the current runs (`make eval-report
    EVAL_RESULTS=meta/evaluation/0050`) and a safe folder for new runs.
  - Examples: links to `api.md#search` and
    `trade-offs-and-next-steps.md#known-limitations`; the uses-line rule
    stated as observed in the recorded runs, not as a general rule.
  - Development: the workflow paragraph matches the skill.
- Added in build (user and orchestrator decision): the `make eval`
  default. `EVAL_RESULTS` defaults to `meta/evaluation/local`, a folder
  that git ignores and that holds no recorded runs. `make eval-report`
  with no runs there says so and stops. `docs/evaluation.md` says that
  the runs behind 0.56 are in `meta/evaluation/0050`, with the command to
  report on them. Checked by commands before and after.
- Added in build (0062 review): `docs/trade-offs-and-next-steps.md` says
  "five larger models", but one of the five was the MiniLM baseline. It
  becomes four larger models and the baseline.

## Acceptance Criteria

- [ ] The STE check on the five files has no blocking finding; the
      listed findings were read, and each kept one has a reason.
- [ ] A fact map: each paragraph's facts before → after (validation
      record), with the removed ones and why.
- [ ] Each fixed comment has a source line (validation record or code).
- [ ] The link check has 0 broken links (lane A's contract `pending`).
- [ ] `make check` passes.
- [ ] `make -n eval` writes under `meta/evaluation/local`; `make
      eval-report` with no runs there prints a clear message;
      `make eval-report EVAL_RESULTS=meta/evaluation/0050` prints the
      tables (validation record).

## Open Questions

- None. The `Makefile` default for `EVAL_RESULTS`, out of scope in epic
  0060, was added to this ticket in build by the user and the
  orchestrator.

## Dependencies

- Blocked by: none
- Blocks: 0066

## Drafting Notes

- Lane B. Lean `/orchestrate` mode.
- The two links into lane A (`api.md`) and into 0062's document are part
  of the link contract, so this ticket does not wait for them.
- Headings stay the same where an anchor is in the contract; other
  headings can change.

## References

- `docs/*.md` (the five files)
- `meta/prs/0056-*`, `0057-*`, `0059-*` (Review)
- `meta/validations/2026-12-08-0059-health-uses-live-model-state.md`
  (1.3, 4.1, 4.2)
- `Makefile:9-10`, `111-112`; `meta/evaluation/0047/`, `0050/`
- `.claude/skills/orchestrate/SKILL.md`
- Epic 0060: terms, STE rules, checks, link contract
