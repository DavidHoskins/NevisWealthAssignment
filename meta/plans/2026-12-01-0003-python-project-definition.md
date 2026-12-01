---
date: "2026-12-01T19:00:00+00:00"
type: plan
skill: create-plan
ticket: "0003"
status: complete
---

# 0003: Python Project Definition Implementation Plan

## Overview

Add `pyproject.toml` and `uv.lock` for a virtual uv project on Python 3.12.
The file holds the runtime and dev dependencies at the researched versions
and the ruff, mypy, pytest and coverage settings. The lock is generated in a
one-off `python:3.12-slim` container. The work is verified by commands,
recorded in
`meta/validations/2026-12-01-0003-python-project-definition.md`.

## Current State Analysis

- No `pyproject.toml`, `uv.lock` or Python code exists.
- `.gitignore` and `.dockerignore` already cover `.venv/`, the tool caches
  and the coverage files (0002).
- No `Dockerfile` (0004) or `Makefile` (0006) exists yet, so the container
  is started with a one-off `docker run`.
- Docker runs in WSL Ubuntu only.

## Desired End State

- `pyproject.toml` and `uv.lock` exist at the repo root, LF, tracked.
- In `python:3.12-slim`:
  - `uv lock --check` passes
  - `uv sync --frozen --no-build` installs everything from wheels
  - the environment's Python is 3.12.x
- ruff, mypy, pytest and coverage each show they read their settings from
  `pyproject.toml`.
- `uv.lock` is owned by the WSL user, not root, and no `.venv/` is created in
  the repo.

### Key Discoveries:

- Every version in design 6.3 is still the latest on PyPI (checked in a
  container on 2026-12-01). Not in the table: `pytest-cov` 7.1.0, `uv`
  0.13.10.
- `python:3.12-slim` is Python 3.12.16 on Debian trixie.
- ruff uses the `pyproject.toml` in the working directory for files outside
  the project, and `--show-settings` prints `Settings path`. With no config
  it reports line length 88 and no target version.
- `mypy --strict` rejects `def f(x): return x` with `no-untyped-def`. Plain
  `mypy` accepts it. A probe file in the container's `/tmp` shows whether
  `strict` came from the config without writing to the repo.
- Ticket 0006 was updated on this branch: `check` uses `--cov` with
  `fail_under` from `pyproject.toml`, `typecheck` is plain `mypy`, and
  `lock` keeps this plan's container settings.

## What We're NOT Doing

- No `Dockerfile`, `Makefile`, `docker-compose.yml` or `make lock` (0004,
  0006).
- No `app/` or `tests/` code (0005). mypy's `files` and pytest's
  `testpaths` name folders that don't exist yet.
- No build system: the project is virtual (`package = false`).
- No changes to the design document. Design 7 says `--cov-fail-under=90`,
  which gives the same result as `fail_under` in config.
- No Python install on the host. `git` is the only host tool used.

## Implementation Approach

CLAUDE.md rule 3 for configuration: the agent runs every check before the
change and records it failing, then after the change and records it passing.
All commands are run from WSL Ubuntu, from
`/mnt/f/Nevis - Backend Home Assignment`.

Every container command uses this wrapper (written here as `uvc`; the
validation file records the full command):

```bash
docker run --rm -u "$(id -u):$(id -g)" \
  -e HOME=/tmp -e PATH=/tmp/.local/bin:/usr/local/bin:/usr/bin:/bin \
  -e UV_PYTHON_DOWNLOADS=never \
  -e UV_PROJECT_ENVIRONMENT=/tmp/venv \
  -v "$PWD":/src -w /src python:3.12-slim \
  sh -c 'pip install --quiet --user uv==0.13.10 && <commands>'
```

- `-u` makes files the container writes owned by the WSL user.
- `UV_PYTHON_DOWNLOADS=never` makes uv use the image's 3.12 rather than
  download another Python.
- `UV_PROJECT_ENVIRONMENT=/tmp/venv` keeps the virtualenv out of the repo.
- The probe file is created inside the container:
  `printf 'def f(x):\n    return x\n' > /tmp/probe.py`.
- The image digest used is recorded in the validation file.

## Phase 1: Red Checks (agent runs before any change)

### Commands

```bash
uvc 'uv lock --check'
uvc 'uv sync --frozen --no-build'
uvc 'uv run python --version'
uvc 'printf ... > /tmp/probe.py && uvx ruff@0.17.6 check --show-settings /tmp/probe.py \
  | grep -E "^Settings path|^linter.unresolved_target_version|^linter.line_length"'
uvc 'printf ... > /tmp/probe.py && uvx mypy==2.4.1 /tmp/probe.py'
```

### Success Criteria:

#### Automated Verification (results recorded):

- [x] The three `uv` commands fail because there is no `pyproject.toml`.
      Found: `uv lock --check` and `uv sync` fail; `uv run python --version`
      passes, because outside a project uv runs the image's Python.
- [x] ruff shows no `Settings path`, target version `none`, line length 88.
- [x] mypy reports no errors on the probe file (strict not applied).

---

## Phase 2: `pyproject.toml`

### Changes Required:

**File**: `pyproject.toml` (new)

```toml
[project]
name = "nevis-search-api"
version = "0.1.0"
requires-python = ">=3.12,<3.13"
dependencies = [
    "fastapi~=0.165.0",
    "uvicorn[standard]~=0.55.0",
    "pydantic~=2.14.4",
    "pydantic-settings~=2.16.3",
    "email-validator~=2.4.0",
    "opensearch-py[async]~=3.2.0",
    "httpx~=0.29.0",
    "python-json-logger~=4.2.0",
]

[dependency-groups]
dev = [
    "pytest~=9.2.0",
    "pytest-asyncio~=1.5.0",
    "pytest-cov~=7.1.0",
    "respx~=0.23.1",
    "ruff~=0.17.6",
    "mypy~=2.4.1",
]

[tool.uv]
package = false

[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "W", "F", "I", "B", "UP", "SIM", "C4", "RUF", "ASYNC", "PT", "S"]

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101"]

[tool.ruff.format]
line-ending = "lf"

[tool.mypy]
strict = true
files = ["app", "tests"]
plugins = ["pydantic.mypy"]

[tool.pydantic-mypy]
init_forbid_extra = true
init_typed = true
warn_required_dynamic_aliases = true

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
addopts = ["--strict-markers", "--strict-config", "-ra"]
xfail_strict = true
filterwarnings = ["error"]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
markers = [
    "unit: single functions or classes, no I/O",
    "component: whole app in-process over ASGITransport, fakes injected",
    "integration: real stack (OpenSearch, Ollama)",
    "evaluation: search quality on the labelled dataset",
]

[tool.coverage.run]
source = ["app"]
branch = true

[tool.coverage.report]
fail_under = 90
show_missing = true
skip_covered = true
```

Notes:

- `~=X.Y.Z` allows patch releases only (`>=X.Y.Z,<X.(Y+1)`). Agreed with the
  user; the lock pins the exact versions.
- `package = false`: uv installs the dependencies only. `app` is imported
  from the working directory (`pythonpath = ["."]` for pytest; uvicorn runs
  from the app directory in 0004).
- No `target-version`, `python_version` or `known-first-party`: ruff takes
  the target from `requires-python`, mypy uses the environment's 3.12, and
  ruff finds `app/` at the root as first-party. A Python bump changes only
  `requires-python` and the base image (removed in the Phase 4 simplify
  pass).
- `pydantic.mypy` lets mypy check Pydantic model constructors under strict.
- `filterwarnings = ["error"]` makes deprecations fail tests (ADR-0008,
  design 6.3).
- Branch coverage is on, so the 90% minimum counts both sides of each branch.

### Success Criteria:

#### Manual Verification:

- [x] User reviews `pyproject.toml` before the lock is generated.

---

## Phase 3: Generate `uv.lock` and Green Checks

### Changes Required:

```bash
uvc 'uv lock'
```

Produces `uv.lock` at the repo root. Ticket 0004's Dockerfile installs from
it with `--frozen`.

### Success Criteria:

#### Automated Verification (results recorded):

- [x] `uvc 'uv lock --check'` exits 0.
- [x] `uvc 'uv sync --frozen --no-build'` exits 0 (no source builds) and
      installs all 14 direct dependencies.
- [x] `uvc 'uv sync --frozen --no-build && uv run python --version'` prints
      `Python 3.12.x`.
- [x] `uvc 'uv sync --frozen --no-build && uv run ruff check --show-settings /tmp/probe.py | grep ...'`
      shows `Settings path: "/src/pyproject.toml"`, target version 3.12, line
      length 100.
- [x] `uvc 'uv sync --frozen --no-build && uv run mypy --cache-dir /tmp/mypy_cache /tmp/probe.py'`
      fails with `no-untyped-def` (strict read from config) and loads the
      pydantic plugin without error. `--cache-dir` keeps `.mypy_cache/` out of
      the repo.
- [x] `uvc 'uv sync --frozen --no-build && uv run pytest --markers .'` lists
      the four markers and gives no config error under `--strict-config`.
      The `.` skips `testpaths`: until 0005 creates `tests/`, a bare `pytest`
      fails because `filterwarnings = ["error"]` turns the empty-testpaths
      warning into an error.
- [x] `uvc 'uv sync --frozen --no-build && uv run coverage debug config'`
      shows `branch: True`, `fail_under: 90.0`, `source: ['app']`.
- [x] `ls -ln uv.lock` shows the WSL user's UID; `ls -d .venv` fails. On
      `/mnt/f` (drvfs) every file shows UID 1000, so the UID check is weak
      there; `-u` on `docker run` is what prevents root-owned files.
- [x] `git ls-files --eol pyproject.toml uv.lock` (after `git add`) shows
      `i/lf w/lf`.

---

## Phase 4: Wrap-up (CLAUDE.md rules 2 and 4)

- After each phase, explain what changed, why, and how it affects later
  tickets, and wait for the user to confirm.
- A fresh agent runs the `simplify` skill on `pyproject.toml`, keeping the
  change minimal.
- If `pyproject.toml` changes, regenerate the lock and re-run every Phase 3
  check.
- The agent commits after the user's OK.

## Testing Strategy

Commands, not unit tests: there's no code. Phase 1 is the red run and Phase 3
the green run. Each command and its output goes in the validation file.

## Migration Notes

- Reverting: delete `pyproject.toml` and `uv.lock`.
- Upgrading a dependency beyond a patch release: edit its `~=` in
  `pyproject.toml`, then `uv lock` (later `make lock`).

## References

- Ticket: `meta/tickets/0003-python-project-definition.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (6.3, 6.4, 7,
  8.1)
- Decision: `meta/decisions/ADR-0001-python-fastapi-stack.md`
- Previous: `meta/plans/2026-12-01-0002-repo-hygiene-and-line-endings.md`
- Next: `meta/tickets/0004-dockerfile-dev-and-runtime-targets.md`,
  `meta/tickets/0006-tools-service-and-quality-gates.md` (updated here)
