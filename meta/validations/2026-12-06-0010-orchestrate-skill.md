---
date: "2026-12-06"
type: validation
ticket: "0010"
plan: meta/plans/2026-12-06-0010-orchestrate-skill.md
---

# 0010: Orchestrate Skill — Validation

Commands run in Git Bash from the repo root. The skill and the accelerator
scripts are Claude Code tooling, not project code, so they run on the host
as Claude Code runs them.

## Before

```
$ ls .claude
settings.local.json
```

## After

```
$ ls .claude/skills/orchestrate
SKILL.md

$ sed -n 1,6p .claude/skills/orchestrate/SKILL.md
---
name: orchestrate
description: Run the ticket workflow end to end through subagents (tickets, plan, implement, simplify, review, fix loop, PR walkthrough, merge), stopping only at the user's gates.
argument-hint: "[build step or ticket number]"
disable-model-invocation: true
---
```

Skill listing: the session's skill list is loaded at session start, so
the user checked a new Claude Code session: `/orchestrate` is listed.

## Accelerator paths the skill names

```
$ ACC=~/.claude/plugins/cache/atomic-innovation/accelerator/1.18.0
$ for p in <paths>; do ls "$ACC/$p" >/dev/null && echo "ok $p"; done
ok skills/planning/create-plan/SKILL.md
ok skills/planning/implement-plan/SKILL.md
ok skills/github/review-pr/SKILL.md
ok skills/review/output-formats/pr-review-output-format/SKILL.md
ok skills/review/lenses/correctness-lens/SKILL.md
ok scripts/config-read-path.sh
```

## Config scripts run by hand (agent rule 2)

```
$ export CLAUDE_PLUGIN_ROOT=$ACC
$ bash $CLAUDE_PLUGIN_ROOT/scripts/config-read-path.sh plans meta/plans
meta/plans
$ bash $CLAUDE_PLUGIN_ROOT/scripts/config-read-path.sh review_prs meta/reviews/prs
meta/reviews/prs
$ bash $CLAUDE_PLUGIN_ROOT/scripts/config-read-review.sh pr | head -8
## Review Configuration

- **max inline comments**: 10
- **dedup proximity**: 3
- **pr request changes severity**: critical
- **min lenses**: 4
- **max lenses**: 8
(exit 0)
```

## Dry run of stage 1 (step 1)

A `general-purpose` agent was given the stage 1 prompt with "write no
files". Result: epic 0011 "Step 1: Search Engine Foundations" with child
tickets 0012–0019, the full text of 0011 and 0012 in the ticket format, ADR
links per ticket, seven documentation issues (rule 7) and four questions
returned as `QUESTIONS:`. Nothing was written:

```
$ git status --short     # before
$ git status --short     # after
$ git branch --list
  master
* ticket/0010-orchestrate-skill
```
