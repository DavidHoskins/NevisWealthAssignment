---
ticket_id: 0004
title: "Dockerfile with Dev and Runtime Targets"
date: "2026-12-01T17:19:41+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0001"
tags: [scaffolding, docker]
---

# 0004: Dockerfile with Dev and Runtime Targets

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Write a multi-stage `Dockerfile` with a `dev` target (all dependencies, used
for tests and tooling) and a slim, non-root `runtime` target (used by the
`api` service).

## Context

Everything runs in containers (6.6). The `tools` service uses the `dev`
image; the `api` service uses `runtime` (6.1).

## Requirements

- Base image `python:3.12-slim`, pinned by digest.
- uv installed from a pinned image or version; dependencies installed from
  `uv.lock` with `--locked`, so a stale lock fails the build.
- Layer order: dependencies first, then app code, so code changes don't
  reinstall dependencies.
- The virtualenv is outside the working directory (`/opt/venv`), so the
  `tools` bind mount (0006) doesn't hide it.
- `dev` target: runtime and dev dependencies, no app code (the repo is
  bind-mounted).
- `runtime` target: runtime dependencies and `app/` only, no uv, runs as a
  non-root user, starts `uvicorn app.main:app` on `0.0.0.0:8000`.
- An empty `app/__init__.py` is added, so `runtime` can copy `app/` before
  0005 fills it.
- No secrets or `.env` in any layer.

## Acceptance Criteria

- [ ] `docker build --target dev .` and `docker build --target runtime .`
      both succeed.
- [ ] `docker run --rm <runtime> id -u` prints a non-zero UID.
- [ ] The `runtime` image contains no dev dependencies (`pytest`, `ruff` and
      `mypy` are not importable or on `PATH`).
- [ ] Changing a file under `app/` and rebuilding reuses the cached dependency
      layer.
- [ ] A `uv.lock` that doesn't match `pyproject.toml` fails the build.
- [ ] The build context honours `.dockerignore` (0002):
      a throwaway `COPY . /ctx` build shows none of: `.git`, `.env`, `certs/`,
      `meta/`, `.claude/`, `CLAUDE.md`, assignment PDF or `.txt`.

## Open Questions

- None.

## Dependencies

- Blocked by: 0003
- Blocks: 0005

## Assumptions

- `app/main.py` doesn't exist yet (0005), so the `runtime` image is built and
  checked here but only started in 0007.

## Technical Notes

- Verification is by commands (see 0001).
- The design says the slim image has no curl; the `api` health check will use
  a small Python check when `/health` exists.

## Drafting Notes

- None.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.1, 6.6, 8.1, 8.3)
- Parent: 0001
