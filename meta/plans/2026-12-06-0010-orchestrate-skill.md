---
date: "2026-12-06T16:00:00+00:00"
type: plan
ticket: "0010"
status: complete
---

# 0010: Orchestrate Skill Implementation Plan

## Overview

Add `/orchestrate`, a project skill that runs the ticket workflow through
subagents and stops only at the user's gates. Update CLAUDE.md rules 2 and 3
for it, and mention it in the README.

## Current State Analysis

- No project skills: `.claude/` has only `settings.local.json`.
- Accelerator 1.18.0 skills live under
  `~/.claude/plugins/cache/atomic-innovation/accelerator/1.18.0/skills/`.
  `create-plan`, `implement-plan` and `review-pr` all have
  `disable-model-invocation: true`. Their `!` lines run
  `${CLAUDE_PLUGIN_ROOT}/scripts/config-*.sh` to read config and paths.
- `review-pr` gets the diff through `gh pr …`. The repo has no remote.
- `review-pr` findings use `critical`, `major`, `minor`, `suggestion`, and a
  verdict of `APPROVE`, `REQUEST_CHANGES` or `COMMENT`.
- Directories in use: `meta/tickets`, `meta/plans`, `meta/validations`,
  `meta/notes`, `meta/reviews/prs`, `meta/prs` (empty), `meta/tmp`.
- Docker is only in WSL Ubuntu: `wsl -d Ubuntu -- bash <script>`.

## Desired End State

- `.claude/skills/orchestrate/SKILL.md`, user-invoked only
  (`disable-model-invocation: true`), argument: an optional build step or
  ticket number.
- CLAUDE.md rules 2 and 3 say how they apply under `/orchestrate`.
- README has a short "Agent workflow" section.

## What We're NOT Doing

- No copies or forks of the accelerator skills; agents read them in place.
- No GitHub remote or `gh` use.
- No hooks or settings changes.
- No state file: the orchestrator works out where it is from ticket
  `status`, plan `status`, branches and `meta/reviews/prs/`.

## Phase 1: The Skill

`.claude/skills/orchestrate/SKILL.md`, sections:

1. **Role.** The main session only starts agents (`general-purpose`), relays
   their questions and results, and asks the user at gates. It does no file
   edits itself. Every agent prompt includes: read CLAUDE.md; no code
   comments; run `make` targets in WSL Ubuntu through a script file;
   return questions instead of guessing; never commit without the
   orchestrator passing on the user's OK.
2. **Where are we.** Read ticket and plan frontmatter, `git branch`, and the
   current branch to pick the stage to resume from.
3. **Stage 1, tickets.** An agent reads the design build order, ADRs, done
   tickets and recent notes, then drafts the next step's epic and child
   tickets (format of `0001`–`0009`, ADR links), flagging anything earlier
   work changed. Gate: user approves the list. Committed on
   `ticket/<epic>-<slug>`, merged into `master` after the user's OK.
4. **Stage 2, plan.** For the next ticket in order: branch from `master`;
   an agent follows `create-plan`'s `SKILL.md`. Its questions go to the user
   and come back through `SendMessage`. Gate: plan sign-off, then the plan
   commit.
5. **Stage 3, implement.** An agent follows `implement-plan`'s `SKILL.md`
   phase by phase. TDD: failing tests first, run through `make` and their
   output kept for the validation file, then the code until `make check`
   passes. Configuration without code is checked by commands, before and
   after, in `meta/validations/`. Gate: each commit.
6. **Stage 4, simplify.** A fresh agent runs the `simplify` skill on
   `git diff master...HEAD`, keeping the change small. Gate: commit.
7. **Stage 5, review.** A fresh agent follows `review-pr`'s `SKILL.md`, with
   its Step 1 replaced by `git diff master...HEAD`, `--name-only`,
   `git log master..HEAD` and the ticket and plan as the description. No
   GitHub posting. Output: `meta/reviews/prs/<ticket>-<slug>-review-<n>.md`.
8. **Stage 6, fix loop.** Show the user the findings. No `critical` or
   `major`: go on. Otherwise an agent fixes them (tests first where
   behaviour changes), then stages 4–5 again. At most 3 reviews; after the
   third, stop and ask the user.
9. **Stage 7, PR walkthrough.** An agent writes
   `meta/prs/<ticket>-<slug>.md`: summary, each change with why and effect,
   commits, validation, review rounds and remaining comments. The
   orchestrator walks the user through it and answers questions (by agent
   where it needs reading) until the user confirms. Ticket and plan marked
   done. Gate: commit.
10. **Stage 8, merge.** After the user's OK: `git merge --no-ff` into
    `master`, delete the branch, then go to the next ticket, or stage 1 when
    the step is done.

Placeholder resolution for agents: `${CLAUDE_PLUGIN_ROOT}` is the
accelerator 1.18.0 path above; agents run the `!` config scripts by hand
and use the defaults when they print nothing.

## Phase 2: CLAUDE.md and README

Rule 2, appended: "Under `/orchestrate`, the explaining happens in the PR
walkthrough at the end of each ticket, until the user confirms they
understand it."

Rule 3, appended: "Under `/orchestrate`, the agent writes the failing tests
and runs them through `make` itself before production code; the user sees
them in the PR walkthrough."

README, new section "Agent workflow": one paragraph saying `/orchestrate`
runs tickets end to end with Claude Code and where its outputs go.

## Phase 3: Validation

Recorded in `meta/validations/2026-12-06-0010-orchestrate-skill.md`:

- Before: `ls .claude` (no `skills`).
- After: `ls .claude/skills/orchestrate`, the skill's frontmatter, and
  `/orchestrate` appearing in the session's skill list.
- Each accelerator path the skill names exists (`ls`).
- Dry run of stage 1 for step 1: the ticket agent's proposed list, with no
  files written (`git status` before and after).

Then a fresh agent runs `simplify` on the branch.

## Commits

1. This plan and ticket 0010.
2. Phase 1 and 2.
3. Validation and simplify changes, ticket and plan marked done.
