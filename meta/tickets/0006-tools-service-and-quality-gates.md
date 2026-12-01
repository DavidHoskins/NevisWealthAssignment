---
ticket_id: 0006
title: "Tools Service and Quality-Gate Make Targets"
date: "2026-12-01T17:19:41+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0001"
tags: [scaffolding, docker, makefile, testing]
---

# 0006: Tools Service and Quality-Gate Make Targets

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the `tools` compose service and the `Makefile` targets for building,
linting, formatting, type checking and running the unit and component tests,
so every developer task runs in a container through `make`.

## Context

The `Makefile` is the only entry point for developer tasks, and it targets
Linux (WSL Ubuntu) (6.6). `make check` is the fast gate before committing:
lint, type check, unit and component tests, with a 90% coverage minimum (7).

## Requirements

- `docker-compose.yml` with a `tools` service: the `dev` image target, the
  repo bind-mounted, run with `docker compose run --rm tools …`.
- `Makefile` targets:
  - `build`: build the `dev` and `runtime` images
  - `shell`: a shell in the `tools` container
  - `lint`: `ruff check` and `ruff format --check`
  - `format`: `ruff format`
  - `typecheck`: `mypy` (`strict = true` is set in `pyproject.toml` by 0003)
  - `test-unit`, `test-component`
  - `check`: lint + typecheck + unit + component with `--cov`; the 90%
    minimum is `fail_under` in `pyproject.toml` (0003), not a command-line
    flag
  - `lock`: regenerate `uv.lock` in the container
  - `help` (default): lists the targets
- ruff is limited to code: `extend-exclude = ["*.md"]` under `[tool.ruff]`
  in `pyproject.toml`, so `make format` never rewrites Markdown.
- Every target fails with a non-zero exit code when its check fails.
- The README gets a "Developer workflow" section listing these targets.

## Acceptance Criteria

- [ ] `make build` and `make check` succeed on a clean clone in WSL Ubuntu.
- [ ] Given a deliberate lint error, `make lint` and `make check` fail.
- [ ] Given badly formatted Python, `make lint` and `make check` fail.
- [ ] Given a deliberate type error, `make typecheck` and `make check` fail.
- [ ] Given coverage below 90%, `make check` fails.
- [ ] `make test-unit` and `make test-component` run only their own suite.
- [ ] Given a badly formatted ` ```python ` block in a Markdown file, `make
      format` leaves it unchanged, and ruff checks only `.py` files.

## Open Questions

- None.

## Dependencies

- Blocked by: 0005
- Blocks: 0007

## Assumptions

- `make` is invoked from WSL Ubuntu
  (`wsl -d Ubuntu -- make …` from Windows).

## Technical Notes

- The `tools` container runs as root; on `/mnt/f` and Docker Desktop file
  ownership is mapped to the host user. Dropped `--user` as not a big issue
  (decided during implementation).
- Performance on `/mnt/f` bind mounts is slower; accepted in the design
  (6.6).
- `lock` replaces 0003's one-off `docker run`, which runs as the WSL user
  with `UV_PYTHON_DOWNLOADS=never` (so uv uses the image's 3.12) and
  `UV_PROJECT_ENVIRONMENT` outside the repo. Keep both settings.
- The `dev` image (0004) sets both, with the virtualenv in `/opt/venv`,
  owned by root and on `PATH`. Run the tools directly (`pytest`, `ruff`,
  `mypy`); `uv run` would try to sync `/opt/venv` as the WSL user and fail.
- ruff 0.17 formats ` ```python ` blocks inside `.md` files by default
  (found in 0005: `ruff format --check` covered 39 files, 11 `.py` and 28
  `.md`, while `ruff check` covered only the `.py` files). Without the
  exclude, `make format` would rewrite Python snippets in `CLAUDE.md` and
  `meta/`, including the validation records and the verbatim "original"
  snippets kept in plans for auditing. Blocks that aren't valid Python are
  skipped. `extend-exclude` keeps ruff's default excludes. This is a config
  change with no code to test, so it's verified by commands before and
  after (CLAUDE.md rule 3), for example `ruff format --check` file counts.
- `test-unit` and `test-component` select with `-m unit` and `-m component`.
  `tests/conftest.py` (0005) marks every test with its first folder under
  `tests/`, and `--strict-markers` stops the run (exit 3) for a test outside
  a registered suite folder.

## Drafting Notes

- `lock` and `help` weren't in the design's target table; they were added to
  it (6.6) when this ticket was planned.
- `lint` also runs `ruff format --check`, so `make check` catches unformatted
  code; agreed when this ticket was planned.
- The file-ownership criterion (container files owned by the WSL user, not
  root) was dropped during implementation, with `--user`. On a native Linux
  filesystem the container leaves root-owned caches; judged not a big issue.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.6, 7)
- Parent: 0001
