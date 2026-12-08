# Development

## Project rules

[`CLAUDE.md`](../CLAUDE.md) gives the rules for every change:

- no code comments;
- tests first;
- everything runs in Docker through the `Makefile`;
- one branch for each ticket;
- the documentation stays correct.

The design is in
[the architecture design](../meta/research/2026-12-01-search-api-architecture.md).
The decisions are in [`meta/decisions/`](../meta/decisions/).

## Agent workflow

Claude Code builds the tickets. In a Claude Code session, `/orchestrate`
runs the next ticket from start to end through agents. The skill is in
[`.claude/skills/orchestrate/SKILL.md`](../.claude/skills/orchestrate/SKILL.md).
Its stages are:

1. Tickets for the next build step.
2. A plan for one ticket.
3. Implementation, with the tests first.
4. Simplify.
5. Review, and fixes for up to three rounds.
6. A summary, then the merge.

Spikes skip the simplify, review and fix stages. The skill stops for
approval only at four points: the tickets of a build step, each plan,
decisions that change the design, and the merge.

The skill also has these options:

- **Lean mode:** a short plan, one review round that fixes only blockers,
  and no simplify.
- **Lanes:** up to two tickets at the same time, each in its own git
  worktree. Steps that use a Docker stack take turns.
- **Unattended mode:** no stops for approval. The skill takes the
  recommended option, and writes each decision in
  `meta/notes/unattended-run-log.md`.

The outputs go under `meta/`: tickets, plans, validation records, reviews
and PR documents.

## Dependency upgrades

The API disables the resend of a request by aiohttp after a lost
connection. It does this through the private
`ClientSession._retry_connection`. A test fails if an upgrade undoes this.
