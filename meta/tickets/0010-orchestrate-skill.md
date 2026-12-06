---
ticket_id: 0010
title: "Orchestrate Skill"
date: "2026-12-06T16:00:00+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: ""
tags: [tooling, workflow, skills]
---

# 0010: Orchestrate Skill

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add a project skill, `/orchestrate`, that runs the ticket workflow through
subagents: tickets, plan, implement, simplify, review, fix loop, PR
walkthrough, merge. The main session only starts agents, relays their
questions and results, and stops at the user's gates.

## Context

The workflow used for tickets 0002–0009 has worked well, and the user wants
to be more hands-off. The accelerator skills it uses (`create-plan`,
`implement-plan`, `review-pr`) have `disable-model-invocation: true`, so an
agent cannot call them through the Skill tool; agents read their `SKILL.md`
and follow it. The repo has no git remote, so `review-pr`'s `gh pr` steps
cannot run.

## Requirements

1. **Tickets:** one build step at a time, as an epic with child tickets
   linked to the ADRs they carry out (like step 0). Before each new step,
   check what earlier work changed.
2. **Plan:** one ticket at a time, following `create-plan`, on
   `ticket/<number>-<slug>` from `master`. The user signs off the plan, and
   it is committed on its own.
3. **Implement:** following `implement-plan`, test-first: failing tests are
   written and run through `make` before production code.
4. **Simplify:** a fresh agent runs `/simplify`.
5. **Review:** following `review-pr`'s lens process on
   `git diff master...HEAD`, written to `meta/reviews/prs/`.
6. **Fix loop:** implement, simplify, review, at most 3 rounds, until no
   `critical` or `major` findings remain. The user sees each round's findings
   before fixes. Still blocked after 3 rounds: stop and ask the user.
7. **PR walkthrough:** `meta/prs/<number>-<slug>.md` with what changed, why,
   and its effect on the project, gone through with the user until they
   confirm they understand it.
8. **Merge:** after the user's OK, merge into `master` and delete the branch.

User gates: ticket list, plan sign-off, every commit (files and message),
each review round's findings, the PR walkthrough, the merge.

## Acceptance Criteria

- [ ] `.claude/skills/orchestrate/SKILL.md` exists and `/orchestrate` is
      listed as a skill.
- [ ] CLAUDE.md rules 2 and 3 describe how they apply under `/orchestrate`.
- [ ] The README mentions `/orchestrate`.
- [ ] A dry run of stage 1 for step 1 produces a ticket list (not committed).
- [ ] Commands and outputs are recorded in `meta/validations/`.

## Open Questions

- None.

## Dependencies

- Blocked by: none
- Blocks: step 1 onwards, if run through `/orchestrate`

## Assumptions

- The accelerator plugin stays at 1.18.0, at
  `~/.claude/plugins/cache/atomic-innovation/accelerator/1.18.0`.

## Technical Notes

- Agents cannot talk to the user. They return questions to the orchestrator,
  which asks the user and continues the same agent with `SendMessage`.

## Drafting Notes

- Not code, so rule 3 is met by command checks (CLAUDE.md).

## References

- Skills: accelerator `planning/create-plan`, `planning/implement-plan`,
  `github/review-pr`, `review/output-formats/pr-review-output-format`
- Project rules: `CLAUDE.md`
