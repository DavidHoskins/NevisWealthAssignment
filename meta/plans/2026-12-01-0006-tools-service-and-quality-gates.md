---
date: "2026-12-01T22:00:00+00:00"
type: plan
skill: create-plan
ticket: "0006"
status: draft
---

# 0006: Tools Service and Quality-Gate Make Targets Implementation Plan

## Overview

Add a `docker-compose.yml` with the `tools` service and a `Makefile` with
`help` (default), `build`, `shell`, `lint`, `format`, `typecheck`,
`test-unit`, `test-component`, `check` and `lock`. Exclude Markdown from ruff.
Create `README.md` with a "Developer workflow" section. Everything here is
configuration with no code to test, so each change is proved by commands run
before and after it (CLAUDE.md rule 3), recorded in
`meta/validations/2026-12-01-0006-tools-service-and-quality-gates.md`.

## Current State Analysis

- No `Makefile`, `docker-compose.yml` or `README.md` exist.
- The `dev` image (`nevis-search-api:dev`, `Dockerfile:13`) has the tools in
  `/opt/venv`, owned by root and on `PATH`, with `UV_PROJECT_ENVIRONMENT`,
  `UV_PYTHON_DOWNLOADS=never` and `UV_NO_CACHE=1` set (`Dockerfile:5`). It
  has no `USER`, so it runs as root unless told otherwise.
- `pyproject.toml` already has mypy `strict = true` with `files`
  (`pyproject.toml:42`), the pytest markers with `--strict-markers`, and
  coverage `source = ["app"]`, `branch = true`, `fail_under = 90`
  (`pyproject.toml:63`). `[tool.ruff]` has only `line-length`
  (`pyproject.toml:29`).
- `tests/conftest.py` marks every test with its first folder under `tests/`,
  so `-m unit` and `-m component` select exactly those folders (0005).
- Checked on 2026-12-01 with the current `dev` image, run as the WSL user:
  - `ruff check` passes; `ruff format --check` reports `39 files already
    formatted` (11 `.py`, 28 `.md`).
  - `pytest --cov`: 5 passed, `Total coverage: 100.00%`.
  - `uv lock --check` passes, and `uv lock` in a temporary copy succeeds and
    leaves the files owned by the WSL user.
  - Inside the container `HOME` is `/` and the UID has no `/etc/passwd`
    entry.
  - WSL Ubuntu has GNU Make 4.3, Docker 28.3.2, Compose v2.38.2; `/bin/sh` is
    `dash`.

### Key Discoveries:

- **File ownership can't be seen on `/mnt/f`.** It's a `drvfs` mount
  (`uid=1000;gid=1000`, no `metadata`), so every file shows as `david:david`,
  even one a root container wrote. On the WSL ext4 filesystem the same write
  shows `root:root`. The ownership criterion is therefore checked on a clone
  in `~/`, which is also the clean-clone criterion (Phase 4).
- **Why `--user` is needed.** The container runs as root and the repo is
  bind-mounted, so on native Linux every file it writes (caches,
  `.coverage`, files rewritten by `make format`, `uv.lock`) is owned by root,
  and the developer needs `sudo` to change or delete them. Running the
  container as the host UID/GID makes those files the developer's. Docker
  Desktop and `drvfs` map ownership themselves, which is why the problem
  isn't seen there; the flag changes nothing in those setups.
- **Compose project name.** Without `name:`, Compose derives it from the
  folder `Nevis - Backend Home Assignment`. `name: nevis` makes it stable;
  0008 uses `-p nevis-test` for its own project.
- **Clean clone and image source.** With only `image:`, `docker compose run`
  on a clone without the image would try to pull `nevis-search-api:dev` from
  Docker Hub. With `build:` as well, Compose builds it when missing.
- **`make` exits with 2** when a recipe fails, whatever the tool's own exit
  code was. That's the non-zero code the acceptance criteria check.

## Desired End State

```
docker-compose.yml   name: nevis; service tools (dev target, repo at /app)
Makefile             help build shell lint format typecheck test-unit
                     test-component check lock
README.md            title, one-line description, "Developer workflow"
pyproject.toml       [tool.ruff] extend-exclude = ["*.md"]
```

- `make` prints the targets. `make build` builds both images. `make check`
  passes on a clean clone in WSL Ubuntu.
- A lint error, a formatting error, a type error, or coverage below 90%
  each make `make check` exit non-zero, and the matching target fails too.
- `make test-unit` and `make test-component` each run only their own suite.
- `make format` and ruff leave Markdown alone.
- No file the containers write is owned by root.

## What We're NOT Doing

- No `opensearch`, `ollama` or `api` services, `.env`, `env`, `up`, `down`,
  `clean`, `logs`, `ps` (0007). 0007 also decides whether `tools` needs a
  Compose profile so `make up` doesn't start it, and moves the runtime build
  into the `api` service.
- No `test-integration`, `test-eval`, `test`, `seed` (0008 and later).
- No automatic rebuild before each target (decided: the README says to run
  `make build` after changing dependencies).
- No cache relocation out of the repo (discussed: the caches are git-ignored,
  and `format` and `lock` must write to the repo anyway, so `--user` is still
  needed).
- No macOS support work (decided: ignored for now; Apple ships GNU Make 3.81
  and Docker Desktop maps file ownership).
- No CI.

## Implementation Approach

Config-only, so for each phase the agent runs the checks before the change
(recording the failure) and after it (recording the pass), and writes each
command and its output to the validation file. Deliberate breakages are
temporary probe files, deleted after each check, so the repo is never left
changed.

All commands run in WSL Ubuntu from `/mnt/f/Nevis - Backend Home Assignment`
(Phase 4: from the clone in `~/`). The agent calls them through a script file
(`wsl -d Ubuntu -- bash <script>`), because PowerShell mangles nested quotes.

Plan commit (before any implementation): this plan, plus two document updates
agreed with the user:

- Design 6.6 (`meta/research/2026-12-01-search-api-architecture.md`):
  - target table: `make lint` also runs `ruff format --check`; new rows for
    `make lock` and `make help`
  - `tools` bullet: runs as the host user
- Ticket 0006: the `lint` requirement includes `ruff format --check`, an
  acceptance criterion for a formatting error, and the drafting note updated.

## Phase 1: Keep ruff Away from Markdown

### Overview

Stop `ruff format` rewriting ` ```python ` blocks in `.md` files.

### Changes Required:

**File**: `pyproject.toml`

```toml
[tool.ruff]
line-length = 100
extend-exclude = ["*.md"]
```

`extend-exclude` adds to ruff's default excludes (`.git`, `.venv` and so on)
rather than replacing them. A pattern without a `/` matches the file name in
any folder.

### Commands (before and after)

Each runs as
`docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/app nevis-search-api:dev <command>`
(no Makefile yet). A probe file `meta/_ruff_probe.md` holds a badly
formatted block:

````markdown
```python
x = {  'a':1 }
```
````

```bash
ruff format --check
ruff check
ruff format; cat meta/_ruff_probe.md
rm meta/_ruff_probe.md
```

`ruff format` runs without a path, as `make format` will. A path given on
the command line is formatted even when excluded, unless `force-exclude` is
set; no target passes paths, so that isn't needed.

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [ ] Before: `ruff format --check` exits 1 with `Would reformat:
      meta/_ruff_probe.md` and counts 40 files; `ruff format` rewrites the
      block to `x = {"a": 1}`.
- [ ] After: `ruff format --check` passes with `11 files already
      formatted`; `ruff format` reports `11 files left unchanged` and the
      probe's block is unchanged.
- [ ] `ruff check` passes before and after (it never read `.md`).
- [ ] The probe file is deleted; `git status` shows only `pyproject.toml`.

#### Manual Verification:

- [ ] The user reviews the change and the recorded output.
- [ ] The agent commits after the user's OK.

---

## Phase 2: `tools` Service and `Makefile`

### Overview

Add the compose file and the Makefile, then prove every target, including
that each gate fails when it should.

### Changes Required:

#### 1. Compose file

**File**: `docker-compose.yml` (new)

```yaml
name: nevis

services:
  tools:
    build:
      context: .
      target: dev
    image: nevis-search-api:dev
    environment:
      HOME: /tmp
    volumes:
      - .:/app
```

Notes (for the user; the file has no comments, rule 1):

- `build` and `image` together: `make build` builds and tags the `dev`
  image; `docker compose run` builds it if missing, never pulls it.
- `.:/app` mounts the repo over the image's `/app`, so the tools see the
  current code without a rebuild.
- `HOME: /tmp`: the container runs as a UID with no home folder; this gives
  `make shell` a writable `HOME`.
- No `user:` here. The UID/GID is passed by the Makefile, so the compose
  file needs no variables that `make up` (0007) would also have to supply.

#### 2. Makefile

**File**: `Makefile` (new; recipe lines start with a tab)

```make
TOOLS := docker compose run --rm --user "$(shell id -u):$(shell id -g)" tools

.DEFAULT_GOAL := help
.PHONY: help build shell lint format typecheck test-unit test-component check lock

help:
	@printf '%s\n' \
		'make build           Build the dev and runtime images' \
		'make shell           Shell in the tools container' \
		'make lint            ruff check and ruff format --check' \
		'make format          ruff format' \
		'make typecheck       mypy (strict)' \
		'make test-unit       Unit tests' \
		'make test-component  Component tests' \
		'make check           lint, typecheck, unit and component tests with coverage' \
		'make lock            Regenerate uv.lock'

build:
	docker compose build
	docker build --target runtime -t nevis-search-api:runtime .

shell:
	$(TOOLS) bash

lint:
	$(TOOLS) ruff check
	$(TOOLS) ruff format --check

format:
	$(TOOLS) ruff format

typecheck:
	$(TOOLS) mypy

test-unit:
	$(TOOLS) pytest -m unit

test-component:
	$(TOOLS) pytest -m component

check: lint typecheck
	$(TOOLS) pytest -m "unit or component" --cov

lock:
	$(TOOLS) uv lock
```

Notes:

- `TOOLS` is the one place the container is started, so every target runs
  as the host user and none can forget it. `:=` runs `id` once, when make
  reads the file.
- `check` runs `lint` and `typecheck` first, then one pytest run over both
  suites, so coverage is combined without `--cov-append`. `--cov` with no
  argument uses `[tool.coverage.run]`, and `fail_under = 90` fails the run.
  make stops at the first failing step.
- `lint` runs two commands; make stops after the first failure, and the
  exit code is non-zero either way.
- `lock` is plain `uv lock`. The image sets `UV_PYTHON_DOWNLOADS=never` and
  `UV_PROJECT_ENVIRONMENT=/opt/venv`, and `uv lock` doesn't touch the
  environment, so it works as the host user. The tools run directly, never
  through `uv run`, which would try to sync root-owned `/opt/venv`.
- `help` is a fixed list rather than parsing `##` comments (rule 1).
- `docker compose run` creates the `nevis_default` network on first use. It
  stays until `docker compose down` (0007 adds `make down`).

### Commands

Probe files (each created, checked, then deleted):

| Probe | Content | Breaks |
|---|---|---|
| `app/_lint_probe.py` | `import os` | `ruff check` (`F401`) |
| `app/_format_probe.py` | `x  =  1` | `ruff format --check` |
| `app/_type_probe.py` | `def f() -> int:` / `    return "a"` | `mypy` |
| `app/_coverage_probe.py` | a typed function with four statements, never called | coverage below 90% only |
| `meta/_ruff_probe.md` | the Phase 1 block | (must stay unchanged) |
| `app/_format_fix_probe.py` | `x  =  1` | (`make format` must fix it) |

```bash
make; echo "exit $?"                    # before and after
make check; echo "exit $?"              # before and after
docker compose config; echo "exit $?"   # before and after
make build
make help
make lint; make typecheck; make test-unit; make test-component; make check
printf 'id -u\necho "$HOME"\npwd\n' | make shell
# for each breaking probe: create it, then
make <target>; echo "exit $?"; make check; echo "exit $?"; rm <probe>
# format probes:
make format; cat meta/_ruff_probe.md app/_format_fix_probe.py; rm both
make lock; git status --porcelain uv.lock
git status --porcelain
```

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [ ] Before: `make` and `make check` exit 2 with `No targets specified and
      no makefile found` / `No rule to make target`; `docker compose config`
      fails with no configuration file.
- [ ] `docker compose config` validates and shows `name: nevis` and the
      `tools` service.
- [ ] `make` (no target) prints the target list and exits 0.
- [ ] `make build` exits 0 and both `nevis-search-api:dev` and
      `nevis-search-api:runtime` exist.
- [ ] `make lint`, `make typecheck` and `make check` exit 0; `make check`
      reports `Total coverage: 100.00%`.
- [ ] `make test-unit`: 2 passed, 3 deselected. `make test-component`: 3
      passed, 2 deselected.
- [ ] Lint probe: `make lint` and `make check` exit 2 (`F401`).
- [ ] Format probe: `make lint` and `make check` exit 2 (`Would reformat`).
- [ ] Type probe: `make typecheck` and `make check` exit 2; `make lint`
      passes.
- [ ] Coverage probe: `make lint` and `make typecheck` pass; `make check`
      exits 2 with `FAIL Required test coverage of 90% not reached`.
- [ ] `make format` leaves `meta/_ruff_probe.md` unchanged and rewrites
      `app/_format_fix_probe.py` to `x = 1`.
- [ ] `make lock` exits 0 and `uv.lock` is unchanged.
- [ ] `make shell` with piped commands prints `1000`, `/tmp` and `/app`.
- [ ] Afterwards `git status --porcelain` shows only the new `Makefile` and
      `docker-compose.yml`; every probe is gone.

#### Manual Verification:

- [ ] The user runs `make`, `make check` and `make shell` (interactively)
      and confirms they behave as described.

---

## Phase 3: README

### Overview

Create `README.md` with the developer workflow.

### Changes Required:

**File**: `README.md` (new)

```markdown
# Nevis Search API

A search API over clients and their documents, built with FastAPI and
OpenSearch.

## Developer workflow

Everything runs in Docker through `make`, on Linux (on Windows, inside WSL
Ubuntu). The host needs only Docker with Compose v2 and GNU make.

| Target | What it does |
|---|---|
| `make` / `make help` | List the targets |
| `make build` | Build the `dev` and `runtime` images |
| `make shell` | Shell in the `tools` container |
| `make lint` | `ruff check` and `ruff format --check` |
| `make format` | `ruff format` |
| `make typecheck` | `mypy` in strict mode |
| `make test-unit` | Unit tests |
| `make test-component` | Component tests |
| `make check` | Lint, type check, unit and component tests, with a 90% coverage minimum. Run before committing |
| `make lock` | Regenerate `uv.lock` after changing `pyproject.toml` |

Run `make build` after changing dependencies: the other targets use the
existing `dev` image.

The containers run as your user, so files they write into the repo (caches,
formatted code, `uv.lock`) belong to you, not root.
```

### Success Criteria:

#### Automated Verification:

- [ ] `make lint` still passes (ruff ignores `README.md`).
- [ ] Every target in the README table exists in `make help`, and the
      reverse.

#### Manual Verification:

- [ ] The user reviews the README.
- [ ] The agent commits Phases 2 and 3 together after the user's OK.

---

## Phase 4: Clean Clone in the Linux Filesystem

### Overview

Prove the clean-clone and file-ownership criteria where ownership is
visible, and show what goes wrong without `--user`.

### Commands

```bash
clone=~/nevis-0006-check
git clone --branch ticket/0006-tools-service-and-quality-gates \
  "/mnt/f/Nevis - Backend Home Assignment" "$clone"
cd "$clone"
make build
make check
make format
make lock
git status --porcelain
find . -path ./.git -prune -o ! -user "$(id -u)" -print

docker compose run --rm tools pytest -m unit
find . -path ./.git -prune -o ! -user "$(id -u)" -print | head
rm -rf .pytest_cache; echo "exit $?"
docker compose run --rm tools rm -rf .pytest_cache tests/__pycache__ tests/unit/__pycache__ app/__pycache__

cd ~ && rm -rf "$clone"
```

The second part is the demonstration without `--user`: the same container
run as root, the root-owned files it leaves, and `rm` failing on them. The
root-owned files are then removed from inside a container (as root), so the
clone can be deleted without `sudo`.

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [ ] In the clone, `make build` and `make check` exit 0.
- [ ] After `make check`, `make format` and `make lock`, `git status
      --porcelain` is empty and `find … ! -user` prints nothing.
- [ ] Without `--user`, `find` lists root-owned paths (for example
      `./.pytest_cache`) and `rm -rf .pytest_cache` fails with `Permission
      denied`.
- [ ] The clone is deleted; no stopped `tools` containers are left
      (`docker ps -a --filter label=com.docker.compose.project=nevis`).

#### Manual Verification:

- [ ] The user reads the recorded demonstration in the validation file.

---

## Phase 5: Wrap-up (CLAUDE.md rules 2 and 4)

- After each phase, explain what changed, why, and how it affects later
  tickets, and wait for the user to confirm.
- A fresh agent runs the `simplify` skill on the change, keeping it minimal.
  If anything changes, re-run the affected Phase 2 checks.
- Mark ticket 0006 and this plan complete.
- The agent commits after the user's OK.

## Testing Strategy

No new tests: there's no Python code. Each gate is tested by running it on
the real repo (pass) and with a temporary probe file (fail). The existing 5
tests run through the new targets.

### Manual Testing Steps:

1. `make` lists the targets.
2. `make check` passes.
3. `make shell` opens a shell as your user in `/app`.

## Performance Considerations

Each target starts one or more containers (about a second each), and bind
mounts on `/mnt/f` are slower; accepted in design 6.6. `make check` starts
four containers. Not merging them into one `sh -c` keeps each target usable
on its own.

## Migration Notes

- Replaces the `docker run …` commands used in 0003–0005 with `make`
  targets.
- Reverting: delete `Makefile`, `docker-compose.yml` and `README.md`, and the
  `extend-exclude` line.
- 0007 adds services to `docker-compose.yml` and stack targets to the
  `Makefile`, and moves the runtime build into the `api` service.

## References

- Ticket: `meta/tickets/0006-tools-service-and-quality-gates.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (6.6, 7).
  6.6 updated in this plan's commit: `make lint` includes
  `ruff format --check`, rows for `make lock` and `make help`, and the
  `tools` service runs as the host user.
- Previous: `meta/plans/2026-12-01-0005-app-skeleton-and-test-layout.md`
- Next: `meta/tickets/0007-full-stack-in-docker-compose.md`
