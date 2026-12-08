# Development

## Project rules

The rules every change follows are in [`CLAUDE.md`](../CLAUDE.md): no code
comments, tests written first, everything run in Docker through the
`Makefile`, one branch per ticket, and documentation kept correct. The
design is in
[the architecture design](../meta/research/2026-12-01-search-api-architecture.md)
and the decisions in [`meta/decisions/`](../meta/decisions/).

## Agent workflow

Tickets are built with Claude Code. In a Claude Code session, `/orchestrate`
runs the next ticket end to end through agents: ticket drafting, plan,
test-first implementation, simplify, review (both skipped for spikes), a
summary and merge, stopping for approval only at a step's tickets, each
plan, design-changing decisions and the merge. Its outputs (tickets, plans,
validation records, reviews and PR documents) go under `meta/`. The skill
is in [`.claude/skills/orchestrate/SKILL.md`](../.claude/skills/orchestrate/SKILL.md).

## Dependency upgrades

aiohttp's resending on a dropped connection is turned off through the
private `ClientSession._retry_connection`; a test fails if an upgrade
undoes it.
