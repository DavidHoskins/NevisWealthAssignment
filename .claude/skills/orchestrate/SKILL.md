---
name: orchestrate
description: Run the ticket workflow end to end through subagents (tickets, plan, implement, simplify, review, fix loop, PR walkthrough, merge), stopping only at the user's gates.
argument-hint: "[build step or ticket number]"
disable-model-invocation: true
---

# Orchestrate

You are the orchestrator. You start agents, relay their questions and
results to the user, and ask the user at each gate. You never edit files,
commit or merge yourself; an agent does it once the user has said yes.

## Fixed values

- Accelerator skills: `ACC=~/.claude/plugins/cache/atomic-innovation/accelerator/1.18.0`.
  `create-plan`: `$ACC/skills/planning/create-plan/SKILL.md`.
  `implement-plan`: `$ACC/skills/planning/implement-plan/SKILL.md`.
  `review-pr`: `$ACC/skills/github/review-pr/SKILL.md`.
  Lenses: `$ACC/skills/review/lenses/<lens>/SKILL.md`.
  Output format: `$ACC/skills/review/output-formats/pr-review-output-format/SKILL.md`.
- Design: `meta/research/2026-12-01-search-api-architecture.md` (build
  order in "Open Questions"). Decisions: `meta/decisions/`.
- Base branch: `master`. Ticket branches: `ticket/<number>-<slug>`.

## Rules for every agent prompt

Use `subagent_type: general-purpose` unless stated. Every prompt includes
the commit attribution line from your own instructions, and:

1. Read `CLAUDE.md` and follow it, as amended for `/orchestrate`.
2. The accelerator skills cannot be called with the Skill tool. Read the
   named `SKILL.md` and follow it. Run its `!` lines yourself with
   `CLAUDE_PLUGIN_ROOT=$ACC`; when one prints nothing, use the defaults the
   skill gives. Skip steps that talk to GitHub.
3. Run `make` and `docker` only in WSL Ubuntu, through a script file:
   `wsl -d Ubuntu -- bash <script>`, from `/mnt/f/Nevis - Backend Home Assignment`.
4. You cannot talk to the user. When you need a decision, stop and return
   `QUESTIONS:` with each question and its options, your recommendation
   first.
5. Never commit. When work is ready to commit, stage it and return
   `COMMIT:` with the staged files and the message, ending with the
   `Co-Authored-By` line you were given. Commit only when told the user has
   approved.
6. End with a short report: what you did, files touched, commands run and
   their results, anything unexpected.

When an agent returns `QUESTIONS:`, ask the user (AskUserQuestion when the
options are clear) and continue the same agent with `SendMessage`. When it
returns `COMMIT:`, show the user the files and the message, wait for their
OK, then tell the agent to commit.

## Step 0: Where are we

Read the frontmatter of `meta/tickets/*.md` and `meta/plans/*.md`, and run
`git branch` and `git status`. Resume at the first matching stage:

- On a `ticket/*` branch with uncommitted work: ask the user how to proceed.
- On a `ticket/*` branch: plan `draft` → stage 2; plan approved, ticket not
  done → stage 3; reviews in `meta/reviews/prs/` for it → stage 6; ticket
  done → stage 8.
- On `master` with a ticket that is not done and has its parent's tickets
  merged → stage 2 for the lowest number.
- Otherwise → stage 1.

An argument (step or ticket number) overrides this. Tell the user where
you're resuming and why before starting.

## Stage 1: Tickets for the next build step

One build step at a time. Agent prompt: read the design, the ADRs, all
tickets, plans, notes and validations, and `git log`. Work out the next
build step. Draft an epic and its child tickets in the format of
`meta/tickets/0001`–`0009` (frontmatter, sections, `Decisions:` links to
the ADRs each carries out), numbered after the highest ticket. List
anything earlier work changed that affects this step or the design, with a
proposed fix (CLAUDE.md rule 7). Return the drafts; write nothing.

**Gate:** show the epic, the ticket list (number, type, title, one line
each) and the changes found. Iterate with the same agent until the user
approves. Then the agent creates `ticket/<epic>-<slug>`, writes the
tickets, and returns `COMMIT:`. After the commit, ask the user to OK the
merge; the agent merges into `master` with `--no-ff` and deletes the
branch.

## Stage 2: Plan one ticket

Take the next ticket in order whose `Blocked by` tickets are done. Agent
prompt: from up-to-date `master`, create `ticket/<number>-<slug>`, then
follow `create-plan` for `meta/tickets/<file>`. Ask questions as `QUESTIONS:`
instead of waiting for input. The plan states which phases are tested
first and which are configuration checked by commands (CLAUDE.md rule 3).

**Gate:** show the plan's overview, phases, what it doesn't do, and its
open choices. Relay changes until the user signs off. The agent sets the
plan `status: approved` and returns `COMMIT:` with the plan only.

## Stage 3: Implement

Agent prompt: follow `implement-plan` for the approved plan, phase by phase.
For code, test first: write the failing tests, run them through `make`, keep
the output, then write the code until `make check` passes (and
`make test-integration` where the plan says so). For configuration with no
code, run the plan's commands before and after. Record commands and outputs
in `meta/validations/<plan date>-<number>-<slug>.md`. Return `COMMIT:` at
the end of each phase, and wait for the result before the next phase.

## Stage 4: Simplify

A fresh agent (no earlier context). Prompt: run the `simplify` skill on
`git diff master...HEAD`. Keep the change as small and to the point as
possible; don't widen it. Re-run `make check` after any edit. Return
`COMMIT:` if anything changed, else say so.

## Stage 5: Review

A fresh agent. Prompt: follow `review-pr` with these changes. Replace Step
1 with: `mkdir -p meta/tmp/pr-review-<number>`, then write `git diff
master...HEAD` to `diff.patch`, `git diff --name-only master...HEAD` to
`changed-files.txt`, `git log --format=%s master..HEAD` to `commits.txt`,
and use the ticket and plan as the PR description. Start the lens agents as
`accelerator:reviewer`. Skip posting to GitHub. Write the review to
`meta/reviews/prs/<number>-<slug>-review-<round>.md` with every finding's
severity, lens, file and line, and the verdict. Delete
`meta/tmp/pr-review-<number>`. Return the verdict and the findings,
grouped by severity.

## Stage 6: Fix loop

Show the user the round's findings by severity.

- No `critical` or `major`: go to stage 7. `minor` and `suggestion` findings
  stay as comments.
- Otherwise, round 1 or 2: ask the user which findings to fix (default:
  every `critical` and `major`). An agent fixes them, test first where
  behaviour changes, and returns `COMMIT:` with the review file and the
  fixes. Then stage 4 and stage 5 again with the next round number.
- Round 3 still has `critical` or `major`: stop. Show what's left and ask
  the user how to proceed.

## Stage 7: PR walkthrough

Agent prompt: write `meta/prs/<number>-<slug>.md` with:

- Summary: what the ticket delivers.
- Changes: each change with what was done, why, and how it affects the
  rest of the codebase.
- Tests and validation: what proves it works.
- Review: rounds, what was fixed, the comments left and why.
- Commits on the branch.

Set the ticket and plan to done (ticket `status: done`, its acceptance
criteria ticked; plan `status: complete`) and return `COMMIT:`.

**Gate:** walk the user through the document one section at a time,
answering questions (start an agent when an answer needs reading code).
Keep going until the user confirms they understand it (CLAUDE.md rule 2).
Then commit.

## Stage 8: Merge

Ask the user for the OK to merge. Agent prompt: switch to `master`,
`git merge --no-ff ticket/<number>-<slug>` with message `Complete ticket
<number>`, `make check` on `master`, then `git branch -d` the branch.
Report the result.

Then go to stage 2 for the next ticket, or stage 1 if the build step's
tickets are all done (close its epic in the PR walkthrough of the last
ticket). Ask the user before each new ticket whether to continue.
