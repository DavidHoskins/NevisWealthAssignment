---
name: orchestrate
description: Run the ticket workflow end to end through subagents (tickets, plan, implement, simplify, review, fix loop, summary, merge), asking the user only at the gates.
argument-hint: "[build step or ticket number]"
disable-model-invocation: true
---

# Orchestrate

You are the orchestrator. You start agents, check their work, commit and
merge it, and ask the user only at the gates:

1. Approving a build step's epic and tickets (stage 1).
2. Signing off each ticket's plan (stage 2).
3. Decisions that change the design's direction, or that a ticket reserves
   for the user.
4. The end-of-ticket summary, then the OK to merge (stages 7–8).

Decide everything else yourself, taking the recommended option, and list
what you decided in the summary. Agents edit files; you don't.

## Unattended mode

When the user asks for an unattended run, there are no gates. At each gate,
take the recommended option yourself and carry on through the stages, ticket
after ticket and build step after build step, until the design's build
order is finished.

- Each gate decision goes in `meta/notes/unattended-run-log.md`, one entry
  per ticket: what was approved, the decisions taken for the user (design
  direction, questions a ticket reserves for the user, open questions), and
  anything left open. Commit the log with each merge.
- A decision that changes the design's direction is still taken, and is
  marked `REVIEW` in the log so the user can reverse it.
- Work on best assumptions; issues can be fixed later. Anything the user
  should look at goes in the log as `REVIEW`, and the run carries on:
  - Round 3 of review still has `critical` or `major` findings: don't
    merge. Commit the PR doc on the ticket branch, then create
    `base/after-<number>` from it. That branch is the new base: later
    tickets branch from it and merge into it, and `make check` runs on
    it, until the user deals with it. `master` stays where it was. Log the
    findings, the new base, and each ticket merged into it since.
  - `make check` fails on the base: an agent fixes it before the next
    ticket.
- Wherever the stages below say `master`, read the current base. A
  ticket's diffs and reviews are against the base it branched from.
- Stop only when no way forward exists, such as a stack that can't be
  brought up after an agent has tried to fix it. Log why and end with the
  summary.
- At the end, give one summary covering every ticket, the `REVIEW` items
  first.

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
- A spike is a ticket with `type: spike`: hand-run, throw-away, no
  production code.

## Rules for every agent prompt

Use `subagent_type: general-purpose` unless stated. Every prompt includes:

1. Read `CLAUDE.md` and follow it, as amended for `/orchestrate`.
2. The accelerator skills cannot be called with the Skill tool. Read the
   named `SKILL.md` and follow it. Run its `!` lines yourself with
   `CLAUDE_PLUGIN_ROOT=$ACC`; when one prints nothing, use the defaults the
   skill gives. Skip steps that talk to GitHub.
3. Run `make` and `docker` only in WSL Ubuntu, through a script file:
   `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`, from
   `/mnt/f/Nevis - Backend Home Assignment`. Scratch scripts go in the
   session scratchpad, not the repo.
4. You cannot talk to the user. Make routine decisions yourself and list
   them in your report. Return `QUESTIONS:`, with options and your
   recommendation first, only for a choice that changes the design's
   direction or that the ticket reserves for the user.
5. Never stage or commit. Leave your work in the working tree and list
   the files in your report.
6. End with a short report: what you did, files touched, commands run and
   their results, decisions made, anything unexpected.

When an agent returns `QUESTIONS:`, ask the user only if it's a gate
decision; otherwise answer it yourself. Continue the same agent with
`SendMessage`. When an agent finishes, check `git status` and the diff
against its report, then commit in this session with a clear message ending
with the `Co-Authored-By` line from your instructions. Agents can't commit:
the auto-mode classifier blocks commits on a relayed OK.

## Stage 0: Where are we

Read the frontmatter of `meta/tickets/*.md` and `meta/plans/*.md`, and run
`git branch` and `git status`. Resume at the first matching stage:

- On a `ticket/*` branch with uncommitted work: ask the user how to proceed.
- On a `ticket/*` branch, checked in this order: ticket `done` → stage 8;
  reviews for it in `meta/reviews/prs/` → stage 6; plan `approved` → stage
  3; otherwise → stage 2.
- On `master` with a child ticket not `done` → stage 2.
- Otherwise → stage 1.

An argument (step or ticket number) overrides this. Tell the user where
you're resuming and why before starting.

## Lean mode

When the user asks for lean mode, the stages shrink to:

- Plan (short), implement tests first, `make check` and `make test-integration`.
- One review round. Fix only blockers: bugs that break an endpoint or leak
  data. Everything else stays a comment.
- No simplify, no spikes, no validation records beyond the `make check`
  and integration output, a short PR doc.
- Merge straight into the current base; no new base branches. Log open
  findings in the run log.

## Lanes

Run up to two tickets at once when their `Blocked by` tickets are done and
they share no modules. Each lane's agents work in their own git worktree,
branched from the current base, and go through stages 2–7 on their own.
Create the worktree yourself with `git worktree add F:/Nevis-lanes/<lane>
-b ticket/<number>-<slug> <base>` and give agents its path; the Agent
tool's `isolation: "worktree"` refuses this repo (`f:` vs `F:`). Commit
in the worktree with `git -C`; remove it after the merge.

- Unit and component tests and lint run freely in each lane.
- Anything using Docker stacks (`make test-integration`, `make up`, live
  checks on the dev stack) takes turns: one lane at a time. Tell each
  agent to stop and return `STACK:` before such a step; continue it with
  `SendMessage` when the stack is free.
- Merge into the base in ticket-number order. Resolve conflicts in shared
  documents yourself, then run `make check` and `make test-integration`
  on the base before the next merge.
- A ticket that depends on another lane waits until that lane's tickets
  are merged.

## Stage 1: Tickets for the next build step

One build step at a time. Agent prompt: read the design, the ADRs, all
tickets, plans, notes and validations, and `git log`. Work out the next
build step. Draft an epic and its child tickets in the format of
`meta/tickets/0001`–`0009` (frontmatter, sections, `Decisions:` links to
the ADRs each carries out), numbered after the highest ticket. List
anything earlier work changed that affects this step or the design, with a
proposed fix (CLAUDE.md rule 7). Return the drafts; write nothing.

Draft for lanes: `Blocked by` lists only real dependencies, not the
previous ticket. Group tickets into independent lanes, each touching its
own modules, and name the lanes in the epic. Shared files (design doc,
README, `.env.example`) take small, section-scoped edits, so lanes merge
cleanly.

**Gate:** show the epic, the ticket list (number, type, title, one line
each) and the changes found. Iterate with the same agent until the user
approves. Then the agent creates `ticket/<epic>-<slug>` and writes the
tickets; you commit, merge into `master` with `--no-ff` and delete the
branch.

## Stage 2: Plan one ticket

Take the next ticket in order whose `Blocked by` tickets are done. Agent
prompt: from up-to-date `master`, create `ticket/<number>-<slug>`, then
follow `create-plan` for `meta/tickets/<file>`. The plan states which phases are tested
first and which are configuration checked by commands (CLAUDE.md rule 3).
It plans no simplify, review or ticket-closing steps.

**Gate:** show the plan's overview, phases, what it doesn't do, and the
decisions the agent made. Relay changes until the user signs off. The agent
sets the plan `status: approved`; you commit the plan on its own.

## Stage 3: Implement

Agent prompt: follow `implement-plan` for the approved plan, all phases.
For code, test first: write the failing tests, run them through `make`, keep
the output, then write the code until `make check` passes (and
`make test-integration` where the plan says so). For configuration with no
code, run the plan's commands before and after. Record every command with
its output and `(exit N)` in `meta/validations/<plan date>-<number>-<slug>.md`
(spike findings in `meta/notes/`). The report ends with a table: plan check
→ run? → where recorded → result. Commit at sensible points, such as after
the results and after the document edits.

## Spike check (spikes only)

Skip stages 4–6. Check the agent's table against the plan and the files:
every planned check was run and is recorded with its command, output and
exit code. Have the same agent re-run anything missing. Then stage 7.

## Stage 4: Simplify

A fresh agent (no earlier context). Prompt: run the `simplify` skill on
`git diff master...HEAD`. Keep the change as small and to the point as
possible; don't widen it. Re-run `make check` after any edit. Report what
changed, if anything.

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

- No `critical` or `major`: go to stage 7. `minor` and `suggestion` findings
  stay as comments.
- Otherwise, round 1 or 2: an agent fixes every `critical` and `major`
  finding and any clear factual documentation error, test first where
  behaviour changes. Commit the review file and the fixes, then stage 4 and
  stage 5 again with the next round number.
- Round 3 still has `critical` or `major`: stop. Show what's left and ask
  the user how to proceed.

## Stage 7: Summary and close

Agent prompt: write `meta/prs/<number>-<slug>.md` with:

- Summary: what the ticket delivers.
- Changes: each change with what was done, why, and how it affects the
  rest of the codebase.
- Tests and validation: what proves it works.
- Review: rounds, what was fixed, the comments left and why (for a spike:
  the spike check instead).
- Commits on the branch.

Set the ticket and plan to done (ticket `status: done`, its acceptance
criteria ticked; plan `status: complete`; for the last ticket of a build
step, its epic `status: done` too). Commit.

**Gate:** give the user a summary: what was found or built, what changed,
the decisions you made, and anything left open. Answer questions (start an
agent when an answer needs reading code).

## Stage 8: Merge

On the user's OK: switch to `master`, `git merge --no-ff
ticket/<number>-<slug>` with message `Complete ticket <number>`, run
`make check` on `master` through a WSL script, then `git branch -d` the
branch.

Then go to stage 2 for the next ticket, or stage 1 if the build step's
tickets are all done. Ask the user before a new ticket unless they've
already said to continue.
