---
ticket_id: 0001
title: "Step 0: Project Scaffolding"
date: "2026-12-01T17:19:41+00:00"
author: DavidHoskins
type: epic
status: draft
priority: high
parent: ""
tags: [scaffolding, docker, tooling]
---

# 0001: Step 0: Project Scaffolding

**Type**: Epic
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Set up the repository so that all later feature work has a working base. The
images build, the lint, type-check and test gates run in Docker through the
`Makefile`, the full stack starts, and an integration test harness exists. No
feature code is written in this step.

## Context

The architecture design and ADRs are agreed. Every later ticket depends on
the tooling, containers and test layout described in sections 6 and 7 of the
design. CLAUDE.md requires that everything runs in Docker through the
`Makefile` on Linux (WSL Ubuntu), and that development is test-driven.

## Requirements

- Line endings and ignore rules are in place before any code is added.
- The Python project is defined and locked at the researched versions.
- The images build (`dev` and `runtime` targets).
- The app skeleton and the test suite layout exist.
- The quality gates run through `make`, inside containers.
- The full stack (OpenSearch, Ollama, API) starts with `make up`.
- Integration tests run against a separate compose project.
- The first-start open questions (4 and 6) are answered.

## Acceptance Criteria

- [ ] Tickets 0002–0009 are done.
- [ ] On a fresh clone in WSL Ubuntu, `make build`, `make check`, `make up` and
      `make test-integration` all succeed.
- [ ] Nothing is installed or run on the host except `make` and `docker`.
- [ ] The README explains how to run each of these targets.

## Open Questions

- None.

## Dependencies

- Blocked by: none
- Blocks: all feature work (step 1 onwards)

## Assumptions

- Docker 28.3, Compose v2.38 and GNU make are available in WSL Ubuntu
  (checked on 2026-12-01).

## Technical Notes

Child tickets, in order:

| # | Type | Title |
|---|---|---|
| 0002 | task | Repo hygiene and line endings |
| 0003 | task | Python project definition |
| 0004 | task | Dockerfile with dev and runtime targets |
| 0005 | task | App skeleton and test layout |
| 0006 | task | Tools service and quality-gate Make targets |
| 0007 | task | Full stack in docker-compose |
| 0008 | task | Integration test harness |
| 0009 | spike | First `make up` checks |

## Drafting Notes

- **Out of scope:**
  - Feature work: settings and config validation (6.7), logging and
    redaction (6.5), problem+json errors (5.4), API keys (8.4), the bootstrap
    check (1.2) and `/health` (5.1).
  - Deployment: `make certs`, `make deploy-env`, `make test-deploy-smoke`,
    `docker-compose.deploy.yml`.
  - `make test-eval`, `make seed` and the synthetic dataset.
- Open question 1 (radial `min_score` inside `hybrid`) needs the model and
  pipelines, so it's the first ticket of step 1, not part of this epic.
- The README is extended in each ticket rather than given its own ticket.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md`
- Decisions: `meta/decisions/ADR-0001` to `ADR-0009`
- Related: 0002, 0003, 0004, 0005, 0006, 0007, 0008, 0009
