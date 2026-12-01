---
date: "2026-12-01T20:00:00+00:00"
type: plan
skill: create-plan
ticket: "0004"
status: complete
---

# 0004: Dockerfile with Dev and Runtime Targets Implementation Plan

## Overview

Add a multi-stage `Dockerfile` with a `dev` target (every dependency, no
code, used by the `tools` service in 0006) and a slim, non-root `runtime`
target (runtime dependencies and `app/` only, started by the `api` service
in 0007). Add an empty `app/__init__.py` so `runtime` has something to copy
before 0005. The work is verified by commands, recorded in
`meta/validations/2026-12-01-0004-dockerfile-dev-and-runtime-targets.md`.

## Current State Analysis

- `pyproject.toml` and `uv.lock` exist (0003): a virtual project
  (`package = false`), 62 locked packages, all installed from wheels.
- `.dockerignore` (0002) excludes `.git`, `.env`, `certs`, `meta`, `.claude`,
  `CLAUDE.md`, the assignment PDF and `.txt`, caches and `.venv`.
- No `Dockerfile`, `app/`, `Makefile` or `docker-compose.yml` exists.
- Docker runs in WSL Ubuntu only: Docker 28.3.2, buildx 0.25.0 (BuildKit is
  the default builder).

## Desired End State

- `Dockerfile` and `app/__init__.py` (empty) exist at the repo root, LF,
  tracked.
- `docker build --target dev .` and `docker build --target runtime .` both
  succeed.
- `dev`: Python 3.12.16, every locked package in `/opt/venv`, `pytest`,
  `ruff` and `mypy` on `PATH`, no app code in the image.
- `runtime`: runs as UID 10001, has no `uv`, `pytest`, `ruff` or `mypy`,
  imports the runtime dependencies, and its command is
  `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- A change under `app/` rebuilds only the `COPY app` layer.
- The build context shows none of the ignored paths.

### Key Discoveries:

- `python:3.12-slim` is still
  `sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`
  (the digest 0003 locked against): Debian trixie, Python 3.12.16, with
  `useradd`.
- uv 0.13.10 is still the latest. `ghcr.io/astral-sh/uv:0.13.10` is
  `sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f`;
  the binary is copied from that image, so nothing is pip-installed.
- 0006 bind-mounts the repo over the working directory, which would hide a
  `.venv` inside it. The virtualenv goes in `/opt/venv` instead (ticket 0004
  updated; 0006 notes that `uv run` must not be used against it as the WSL
  user).
- `COPY app ./app` fails when `app/` is missing, hence the empty
  `app/__init__.py` here (agreed with the user; ticket 0005 updated).

## What We're NOT Doing

- No `Makefile`, `docker-compose.yml` or `tools` service (0006, 0007).
- No `app/main.py` (0005). The `runtime` image is built and checked, but its
  server only starts in 0007.
- No `HEALTHCHECK`: the `api` health check uses `/health`, a later ticket.
- No BuildKit cache mounts; the dependency layer is cached by layer order.
- No code in the `dev` image: the repo is always bind-mounted.

## Implementation Approach

CLAUDE.md rule 3 for configuration: the agent runs every check before the
change and records it failing, then after the change and records it passing.
All commands run in WSL Ubuntu from `/mnt/f/Nevis - Backend Home Assignment`,
through a script file (PowerShell mangles nested quotes).

Images are tagged `nevis-search-api:dev` and `nevis-search-api:runtime`.

### Stages

| Stage | From | Holds |
|---|---|---|
| `python` | `python:3.12-slim@sha256:…` | nothing: the pinned image, named once |
| `base` | `python` | uv binary, uv settings, `pyproject.toml`, `uv.lock` |
| `dev` | `base` | `uv sync --locked` (runtime + dev group) |
| `build` | `base` | `uv sync --locked --no-dev` |
| `runtime` | `python` | `/opt/venv` from `build`, `app/`, user `app` |

`runtime` starts again from the plain base image, so uv and the lock files
never reach it. The virtualenv's interpreter links to
`/usr/local/bin/python3`, identical in both stages.

## Phase 1: Red Checks (agent runs before any change)

### Commands

```bash
docker build --target dev -t nevis-search-api:dev .
docker build --target runtime -t nevis-search-api:runtime .
```

And the context check (independent of the `Dockerfile`, so it passes before
and after). A temporary `.env` and `certs/probe` are created first so their
absence from the context is meaningful, then deleted:

```bash
touch .env && mkdir -p certs && touch certs/probe
docker build --no-cache --progress=plain -f - . <<'EOF'
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
COPY . /ctx
RUN ls -A /ctx
EOF
rm -rf .env certs
```

### Success Criteria:

#### Automated Verification (results recorded):

- [x] Both builds fail: no `Dockerfile`.
- [x] The context listing shows none of `.git`, `.env`, `certs`, `meta`,
      `.claude`, `CLAUDE.md`, `Nevis - Backend Home Assignment.pdf`,
      `Nevis - Assignment.txt`.

---

## Phase 2: `Dockerfile` and `app/__init__.py`

### Changes Required:

#### 1. Dockerfile

**File**: `Dockerfile` (new)

```dockerfile
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS python

FROM python AS base
COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_NO_CACHE=1 \
    PATH=/opt/venv/bin:$PATH
WORKDIR /app
COPY pyproject.toml uv.lock ./

FROM base AS dev
RUN uv sync --locked

FROM base AS build
RUN uv sync --locked --no-dev

FROM python AS runtime
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1
RUN useradd --system --uid 10001 app
WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY app ./app
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Notes (for the user; the file itself has no comments, rule 1):

- `UV_PYTHON_DOWNLOADS=never`: uv uses the image's 3.12, never downloads
  another Python (as in 0003).
- `UV_COMPILE_BYTECODE=1`: `.pyc` files are built once at image build. The
  runtime user can't write to `/opt/venv`, so otherwise every start would
  compile in memory.
- `UV_NO_CACHE=1`: no uv download cache left in the image layers.
- `--locked`: install exactly what `uv.lock` says, and fail the build if the
  lock no longer matches `pyproject.toml` (a stale lock never reaches an
  image).
- Layer order: the lock files and `uv sync` come before `COPY app`, so a code
  change reuses the dependency layer.
- `PYTHONUNBUFFERED=1`: JSON log lines (6.5) reach `docker logs` at once.
- `/opt/venv` and `/app` stay root-owned: the `app` user can read and run the
  code but not change it.
- `.env` is never copied: `runtime` copies only `app/`, and `.dockerignore`
  excludes it from the context. Settings come from the environment (0007).

#### 2. App package placeholder

**File**: `app/__init__.py` (new, empty)

### Success Criteria:

#### Manual Verification:

- [x] User reviews the `Dockerfile` before the first build.

---

## Phase 3: Green Checks

### Commands and expected results

```bash
docker build --target dev -t nevis-search-api:dev .
docker build --target runtime -t nevis-search-api:runtime .
```

Both exit 0.

```bash
docker run --rm nevis-search-api:runtime id -u
```

Prints `10001`.

```bash
docker run --rm nevis-search-api:runtime sh -c \
  'for t in uv pytest ruff mypy; do command -v $t && exit 1; done; echo none-on-path'
docker run --rm nevis-search-api:runtime python -c 'import pytest'
docker run --rm nevis-search-api:runtime python -c 'import ruff'
docker run --rm nevis-search-api:runtime python -c 'import mypy'
docker run --rm nevis-search-api:runtime python -c 'import fastapi, uvicorn, opensearchpy, pydantic_settings'
```

`none-on-path`; the three dev imports fail with `ModuleNotFoundError`; the
runtime imports succeed (control).

```bash
docker run --rm nevis-search-api:runtime sh -c 'touch /app/x'
docker inspect --format '{{json .Config.Cmd}} {{.Config.User}} {{json .Config.ExposedPorts}}' nevis-search-api:runtime
docker run --rm nevis-search-api:runtime
```

`touch` fails (permission denied). The command, user `app` and port `8000/tcp`
are shown. Starting the image fails with uvicorn's
`Could not import module "app.main"`: uvicorn runs and finds the `app`
package; `main.py` arrives in 0005.

```bash
docker run --rm nevis-search-api:dev sh -c \
  'python --version && pytest --version && ruff --version && mypy --version && ls -A /app'
```

Python 3.12.16, pytest 9.2.0, ruff 0.17.6, mypy 2.4.1; `/app` holds only
`pyproject.toml` and `uv.lock`.

```bash
echo 'x = 1' > app/cache_probe.py
docker build --progress=plain --target runtime -t nevis-search-api:runtime . 2>&1 \
  | grep -E 'uv sync|COPY app|CACHED'
rm app/cache_probe.py
```

The `uv sync --locked --no-dev` step is `CACHED`; `COPY app ./app` runs again.

```bash
stale=$(mktemp -d)
cp -r Dockerfile pyproject.toml uv.lock app "$stale"
sed -i 's/^requires-python = .*/requires-python = ">=3.12,<3.14"/' "$stale/pyproject.toml"
docker build --target dev "$stale"
docker build --target runtime "$stale"
rm -rf "$stale"
```

A copy of the context whose `pyproject.toml` no longer matches `uv.lock`
(`requires-python` is recorded in the lock). Both builds fail at `uv sync`
with uv's "lockfile needs to be updated" error.

```bash
docker image ls nevis-search-api
docker history --no-trunc nevis-search-api:runtime | grep -iE 'secret|password|api_key|\.env' || echo no-secrets
```

Image sizes recorded (for reference). `no-secrets`.

Then the Phase 1 context check again (with `app/` now present), and:

```bash
git add Dockerfile app/__init__.py
git ls-files --eol Dockerfile app/__init__.py
```

`Dockerfile` is `i/lf w/lf`; the empty `app/__init__.py` has no line
endings (`i/none w/none`), with `attr/text=auto eol=lf`.

### Success Criteria:

#### Automated Verification (results recorded):

- [x] Both targets build.
- [x] `runtime` runs as UID 10001.
- [x] `runtime` has no `uv`, `pytest`, `ruff` or `mypy`; runtime
      dependencies import.
- [x] `runtime` can't write to `/app`; its command, user and port are as
      specified; starting it fails only on the missing `app.main`.
- [x] `dev` has the dev tools at the locked versions and no code.
- [x] A change under `app/` reuses the cached `uv sync` layer.
- [x] A lock that doesn't match `pyproject.toml` fails both builds.
- [x] The build context excludes every ignored path; no secrets in the image
      history.
- [x] `Dockerfile` and `app/__init__.py` are LF.

---

## Phase 4: Wrap-up (CLAUDE.md rules 2 and 4)

- After each phase, explain what changed, why, and how it affects later
  tickets, and wait for the user to confirm.
- A fresh agent runs the `simplify` skill on `Dockerfile`, keeping the change
  minimal. If the file changes, re-run every Phase 3 check.
- Mark ticket 0004 and this plan complete.
- The agent commits after the user's OK.

## Testing Strategy

Commands, not unit tests: there's no code. Phase 1 is the red run and Phase 3
the green run. Each command and its output goes in the validation file.

## Migration Notes

- Reverting: delete `Dockerfile` and `app/__init__.py`.
- Upgrading Python or uv: change the tag and digest in the first `FROM` line
  (the `python` stage) or the `COPY --from` line (look up with
  `docker buildx imagetools inspect`), together with `requires-python` for
  Python.

## References

- Ticket: `meta/tickets/0004-dockerfile-dev-and-runtime-targets.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (6.1, 6.6,
  8.1, 8.3)
- Previous: `meta/plans/2026-12-01-0003-python-project-definition.md`
- Next: `meta/tickets/0005-app-skeleton-and-test-layout.md`,
  `meta/tickets/0006-tools-service-and-quality-gates.md` (both updated here)
