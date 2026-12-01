---
date: "2026-12-01"
type: validation
ticket: "0004"
plan: meta/plans/2026-12-01-0004-dockerfile-dev-and-runtime-targets.md
---

# 0004: Dockerfile with Dev and Runtime Targets — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`.

`$CTX` is the context check. A temporary `.env` and `certs/probe` are created
first, so their absence is meaningful, and deleted afterwards. The build
output is filtered to the `ls` lines:

```bash
touch .env && mkdir -p certs && touch certs/probe
docker build --no-cache --progress=plain -f - . <<'EOF'
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
COPY . /ctx
RUN ls -A /ctx
EOF
rm -rf .env certs
```

## Phase 1: Red (before any change)

```
$ docker build --target dev -t nevis-search-api:dev .
#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 2B 0.1s done
#1 DONE 0.1s
ERROR: failed to build: failed to solve: failed to read dockerfile: open Dockerfile: no such file or directory
(exit 1)

$ docker build --target runtime -t nevis-search-api:runtime .
#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 2B 0.1s done
#1 DONE 0.1s
ERROR: failed to build: failed to solve: failed to read dockerfile: open Dockerfile: no such file or directory
(exit 1)

$ $CTX
#7 0.566 .dockerignore
#7 0.566 .gitattributes
#7 0.566 .gitignore
#7 0.566 pyproject.toml
#7 0.566 uv.lock
(exit 0)

$ git status --short --ignored
!! .claude/
```

Both builds fail: there is no `Dockerfile`. The context holds only the five
tracked root files: none of `.git`, `.env`, `certs`, `meta`, `.claude`,
`CLAUDE.md`, the assignment PDF or `.txt`. The probe files were removed.

## Phase 3: Green after `Dockerfile` and `app/__init__.py`

Long build output is cut to its last lines; the `+ package==version` lines
match 0003's list (60 packages for `dev`, the runtime subset for `runtime`).

```
$ docker build --target dev -t nevis-search-api:dev .
...
#11 7.823  + yarl==1.25.1
#11 DONE 8.4s
#12 exporting to image
#12 writing image sha256:c490e22816678e615884a12af5f19758cd1e2c9021318ed7b36d397643a8461e done
#12 naming to docker.io/library/nevis-search-api:dev 0.0s done
(exit 0)

$ docker build --target runtime -t nevis-search-api:runtime .
...
#11 3.373  + yarl==1.25.1
#11 DONE 4.3s
#14 [runtime 4/5] COPY --from=build /opt/venv /opt/venv
#14 DONE 1.2s
#15 [runtime 5/5] COPY app ./app
#15 DONE 0.1s
#16 naming to docker.io/library/nevis-search-api:runtime 0.0s done
(exit 0)

$ docker run --rm nevis-search-api:runtime id -u
10001
(exit 0)

$ docker run --rm nevis-search-api:runtime sh -c 'for t in uv pytest ruff mypy; do command -v $t && exit 1; done; echo none-on-path'
none-on-path
(exit 0)

$ docker run --rm nevis-search-api:runtime python -c 'import pytest'
ModuleNotFoundError: No module named 'pytest'
(exit 1)

$ docker run --rm nevis-search-api:runtime python -c 'import ruff'
ModuleNotFoundError: No module named 'ruff'
(exit 1)

$ docker run --rm nevis-search-api:runtime python -c 'import mypy'
ModuleNotFoundError: No module named 'mypy'
(exit 1)

$ docker run --rm nevis-search-api:runtime python -c 'import fastapi, uvicorn, opensearchpy, pydantic_settings'
(exit 0)

$ docker run --rm nevis-search-api:runtime sh -c 'touch /app/x'
touch: cannot touch '/app/x': Permission denied
(exit 1)

$ docker inspect --format '{{json .Config.Cmd}} {{.Config.User}} {{json .Config.ExposedPorts}}' nevis-search-api:runtime
["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"] app {"8000/tcp":{}}
(exit 0)

$ docker run --rm nevis-search-api:runtime
ERROR:    Error loading ASGI app. Could not import module "app.main".
(exit 3)

$ docker run --rm nevis-search-api:dev sh -c 'python --version && pytest --version && ruff --version && mypy --version && ls -A /app'
Python 3.12.16
pytest 9.2.0
ruff 0.17.6
mypy 2.4.1 (compiled: yes)
pyproject.toml
uv.lock
(exit 0)

$ echo 'x = 1' > app/cache_probe.py
$ docker build --progress=plain --target runtime -t nevis-search-api:runtime . 2>&1 \
  | grep -E 'uv sync|COPY app|CACHED'
#8 CACHED
#9 CACHED
#10 CACHED
#11 [build 1/1] RUN uv sync --locked --no-dev
#11 CACHED
#12 CACHED
#13 CACHED
#14 CACHED
#15 [runtime 5/5] COPY app ./app
(exit 0)
$ rm app/cache_probe.py

$ stale=$(mktemp -d)
$ cp -r Dockerfile pyproject.toml uv.lock app "$stale"
$ sed -i 's/^requires-python = .*/requires-python = ">=3.12,<3.14"/' "$stale/pyproject.toml"
$ grep requires-python "$stale/pyproject.toml"
requires-python = ">=3.12,<3.14"

$ docker build --target dev "$stale" 2>&1 | grep -E 'RUN uv sync|error|ERROR'
#11 [dev 1/1] RUN uv sync --locked
#11 1.912 error: The lockfile at `uv.lock` needs to be updated, but `--locked` was provided.
ERROR: failed to build: failed to solve: process "/bin/sh -c uv sync --locked" did not complete successfully: exit code: 1
(exit 1)

$ docker build --target runtime "$stale" 2>&1 | grep -E 'RUN uv sync|error|ERROR'
#11 [build 1/1] RUN uv sync --locked --no-dev
#11 1.717 error: The lockfile at `uv.lock` needs to be updated, but `--locked` was provided.
ERROR: failed to build: failed to solve: process "/bin/sh -c uv sync --locked --no-dev" did not complete successfully: exit code: 1
(exit 1)
$ rm -rf "$stale"

$ docker image ls nevis-search-api
REPOSITORY         TAG       IMAGE ID       CREATED          SIZE
nevis-search-api   runtime   e04f8a495ee8   7 seconds ago    209MB
nevis-search-api   dev       c490e2281667   37 seconds ago   358MB
(exit 0)

$ docker history --no-trunc nevis-search-api:runtime | grep -iE 'secret|password|api_key|\.env' || echo no-secrets
no-secrets
(exit 0)

$ $CTX
#7 0.409 .dockerignore
#7 0.409 .gitattributes
#7 0.409 .gitignore
#7 0.409 Dockerfile
#7 0.409 app
#7 0.409 pyproject.toml
#7 0.409 uv.lock
(exit 0)

$ git add Dockerfile app/__init__.py
$ git ls-files --eol Dockerfile app/__init__.py
i/lf    w/lf    attr/text=auto eol=lf 	Dockerfile
i/none  w/none  attr/text=auto eol=lf 	app/__init__.py

$ git status --short --ignored
A  Dockerfile
A  app/__init__.py
 M meta/plans/2026-12-01-0004-dockerfile-dev-and-runtime-targets.md
 M meta/tickets/0004-dockerfile-dev-and-runtime-targets.md
?? meta/validations/2026-12-01-0004-dockerfile-dev-and-runtime-targets.md
!! .claude/
```

Every check passes. `runtime` runs as UID 10001, has no uv or dev tools, can't
write to `/app`, and fails to start only on the missing `app.main` (0005).
`dev` has the locked tool versions and no code. A code change rebuilds only
`COPY app`. A stale lock fails both builds at `uv sync`. The context gains only
`Dockerfile` and `app`.

### Deviations from the plan

**`--locked` instead of `--frozen`.** Agreed with the user before the first
build: a lock that doesn't match `pyproject.toml` now fails the build instead
of installing silently. The plan and ticket were updated, and the stale-lock
check was added to prove it.

**Stale-lock exit codes.** The first run piped the builds through `tail`,
which hid Docker's exit code (`(exit 0)`) and cut uv's error line. The check
was re-run with `set -o pipefail` and a `grep`; that run is shown above.

## Phase 4: Simplify pass

A fresh agent reviewed the `Dockerfile` and proposed changes without editing.
Both were accepted:

- The pinned base image is named once, as a `python` stage, and `base` and
  `runtime` start `FROM python`. A Python upgrade changes one line, and the
  two stages can't drift.
- `useradd` drops `--no-create-home`: Debian's `useradd` creates no home
  directory without `-m`.

Rejected by the agent (each needed by the ticket or plan): removing any `UV_*`
setting, `EXPOSE`, `PYTHONUNBUFFERED`, `WORKDIR /app` in `runtime`, or the
separate `build` stage; `--frozen`; a build `ARG` for the image (it would
allow the digest to be overridden).

### Before the change

```
$ docker run --rm nevis-search-api:runtime sh -c 'getent passwd app; test -d /home/app || echo no-home'
app:x:10001:999::/home/app:/bin/sh
no-home
(exit 0)
```

The other checks are Phase 3 above.

### After the change

Every command runs with `pipefail`, so exit codes are Docker's.

```
$ docker build --progress=plain --target dev -t nevis-search-api:dev . 2>&1 | grep -E "^#[0-9]+ \[|naming to"
#1 [internal] load build definition from Dockerfile
#2 [internal] load metadata for docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#3 [internal] load metadata for ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#4 [internal] load .dockerignore
#6 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 [internal] load build context
#8 [base 3/3] COPY pyproject.toml uv.lock ./
#9 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#10 [base 2/3] WORKDIR /app
#11 [dev 1/1] RUN uv sync --locked
#12 naming to docker.io/library/nevis-search-api:dev done
(exit 0)

$ docker build --progress=plain --target runtime -t nevis-search-api:runtime . 2>&1 | grep -E "^#[0-9]+ \[|naming to"
...
#6 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#11 [build 1/1] RUN uv sync --locked --no-dev
#12 [runtime 1/4] RUN useradd --system --uid 10001 app
#13 [runtime 2/4] WORKDIR /app
#14 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#15 [runtime 4/4] COPY app ./app
#16 naming to docker.io/library/nevis-search-api:runtime 0.0s done
(exit 0)

$ docker run --rm nevis-search-api:runtime id -u
10001
(exit 0)

$ docker run --rm nevis-search-api:runtime sh -c 'getent passwd app; test -d /home/app || echo no-home'
app:x:10001:999::/home/app:/bin/sh
no-home
(exit 0)

$ docker run --rm nevis-search-api:runtime sh -c 'for t in uv pytest ruff mypy; do command -v $t && exit 1; done; echo none-on-path'
none-on-path
(exit 0)

$ docker run --rm nevis-search-api:runtime python -c 'import pytest' 2>&1 | tail -n 1
ModuleNotFoundError: No module named 'pytest'
(exit 1)

$ docker run --rm nevis-search-api:runtime python -c 'import ruff' 2>&1 | tail -n 1
ModuleNotFoundError: No module named 'ruff'
(exit 1)

$ docker run --rm nevis-search-api:runtime python -c 'import mypy' 2>&1 | tail -n 1
ModuleNotFoundError: No module named 'mypy'
(exit 1)

$ docker run --rm nevis-search-api:runtime python -c 'import fastapi, uvicorn, opensearchpy, pydantic_settings'
(exit 0)

$ docker run --rm nevis-search-api:runtime sh -c 'touch /app/x'
touch: cannot touch '/app/x': Permission denied
(exit 1)

$ docker inspect --format '{{json .Config.Cmd}} {{.Config.User}} {{json .Config.ExposedPorts}}' nevis-search-api:runtime
["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"] app {"8000/tcp":{}}
(exit 0)

$ docker run --rm nevis-search-api:runtime
ERROR:    Error loading ASGI app. Could not import module "app.main".
(exit 3)

$ docker run --rm nevis-search-api:dev sh -c 'python --version && pytest --version && ruff --version && mypy --version && ls -A /app'
Python 3.12.16
pytest 9.2.0
ruff 0.17.6
mypy 2.4.1 (compiled: yes)
pyproject.toml
uv.lock
(exit 0)

$ echo 'x = 1' > app/cache_probe.py
$ docker build --progress=plain --target runtime -t nevis-search-api:runtime . 2>&1 \
  | grep -E 'uv sync|COPY app|CACHED'
#8 CACHED
#9 CACHED
#10 CACHED
#11 CACHED
#12 [build 1/1] RUN uv sync --locked --no-dev
#12 CACHED
#13 CACHED
#14 CACHED
#15 [runtime 4/4] COPY app ./app
(exit 0)
$ rm app/cache_probe.py

$ (stale-lock copy, as in Phase 3)
$ docker build --target dev "$stale" 2>&1 | grep -E "RUN uv sync|error:"
#11 [dev 1/1] RUN uv sync --locked
#11 2.374 error: The lockfile at `uv.lock` needs to be updated, but `--locked` was provided.
(exit 1)

$ docker build --target runtime "$stale" 2>&1 | grep -E "RUN uv sync|error:"
#11 [build 1/1] RUN uv sync --locked --no-dev
#11 1.777 error: The lockfile at `uv.lock` needs to be updated, but `--locked` was provided.
(exit 1)

$ docker image ls nevis-search-api
REPOSITORY         TAG       IMAGE ID       CREATED         SIZE
nevis-search-api   runtime   c67cc3390725   7 seconds ago   209MB
nevis-search-api   dev       c490e2281667   8 minutes ago   358MB
(exit 0)

$ docker history --no-trunc nevis-search-api:runtime | grep -iE 'secret|password|api_key|\.env' || echo no-secrets
no-secrets
(exit 0)

$ $CTX
#7 0.400 .dockerignore
#7 0.400 .gitattributes
#7 0.400 .gitignore
#7 0.400 Dockerfile
#7 0.400 app
#7 0.400 pyproject.toml
#7 0.400 uv.lock
(exit 0)

$ git add Dockerfile app/__init__.py
$ git ls-files --eol Dockerfile app/__init__.py
i/lf    w/lf    attr/text=auto eol=lf 	Dockerfile
i/none  w/none  attr/text=auto eol=lf 	app/__init__.py
```

Every result matches Phase 3. The `dev` image ID is unchanged
(`c490e2281667`): naming the base image as a stage produced an identical image.
`runtime` has a new ID only because the `useradd` line changed; the user, UID,
missing home directory and size are the same.
