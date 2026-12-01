---
ticket_id: 0003
title: "Python Project Definition"
date: "2026-12-01T17:19:41+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0001"
tags: [scaffolding, python, tooling]
---

# 0003: Python Project Definition

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Create `pyproject.toml` and `uv.lock` with Python pinned to 3.12, the runtime
and dev dependencies at the researched versions, and the configuration for
ruff, mypy, pytest and coverage.

## Context

Python is held at 3.12 because opensearch-py only declares and tests up to
3.12 (6.3). Builds must be reproducible, so dependencies are locked with uv
(8.1).

## Requirements

- `requires-python = ">=3.12,<3.13"`.
- Runtime dependencies: `fastapi`, `uvicorn[standard]`, `pydantic`,
  `pydantic-settings`, `email-validator`, `opensearch-py[async]`, `httpx`,
  `python-json-logger`.
- Dev dependencies (a uv dependency group): `pytest`, `pytest-asyncio`,
  `pytest-cov`, `respx`, `ruff`, `mypy`.
- Versions are the ones in the table in section 6.3 of the design, or the
  latest that still resolve on 3.12.
- ruff: lint and format settings; the target version comes from
  `requires-python`.
- mypy: `strict = true`; the Python version is the environment's 3.12.
- pytest: test paths, `asyncio_mode`, markers for `unit`, `component`,
  `integration`, `evaluation`.
- coverage: source `app`, `fail_under = 90` for unit + component runs.
- `uv.lock` is generated **inside a container** (`python:3.12-slim` with uv),
  never on the host.

## Acceptance Criteria

- [ ] `uv lock --check` passes in a container.
- [ ] `uv sync` in `python:3.12-slim` installs every dependency from wheels.
- [ ] The resolved Python version is 3.12.x.
- [ ] ruff and mypy both read their settings from `pyproject.toml`.

## Open Questions

- None.

## Dependencies

- Blocked by: 0002
- Blocks: 0004

## Assumptions

- The versions checked on 2026-12-01 still resolve together.

## Technical Notes

- Until the Dockerfile (0004) and the `tools` service (0006) exist, the lock is
  created with a one-off `docker run` of `python:3.12-slim` with uv. 0006 then
  adds a `make lock` target or equivalent.

## Drafting Notes

- The 90% coverage minimum is configured here but only enforced once `make
  check` exists (0006).

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.3, 6.4, 8.1)
- Decision: `meta/decisions/ADR-0001-python-fastapi-stack.md`
- Parent: 0001
