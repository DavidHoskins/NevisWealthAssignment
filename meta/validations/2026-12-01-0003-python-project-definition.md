---
date: "2026-12-01"
type: validation
ticket: "0003"
plan: meta/plans/2026-12-01-0003-python-project-definition.md
---

# 0003: Python Project Definition — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`.

Image: `python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`
(`python:3.12-slim`).

Every container command is run through this wrapper, written below as
`uvc '<commands>'`:

```bash
uvc() {
  docker run --rm -u "$(id -u):$(id -g)" \
    -e HOME=/tmp -e PATH=/tmp/.local/bin:/usr/local/bin:/usr/bin:/bin \
    -e UV_PYTHON_DOWNLOADS=never \
    -e UV_PROJECT_ENVIRONMENT=/tmp/venv \
    -v "$PWD":/src -w /src python:3.12-slim \
    sh -c "pip install --quiet --disable-pip-version-check --user uv==0.13.10 && $1"
}
```

`$PROBE` is `printf 'def f(x):\n    return x\n' > /tmp/probe.py`, run inside
the container.

## Phase 1: Red (before any change)

```
$ uvc 'uv lock --check'
error: No `pyproject.toml` found in current directory or any parent directory
(exit 2)

$ uvc 'uv sync --frozen --no-build'
error: No `pyproject.toml` found in current directory or any parent directory
(exit 2)

$ uvc 'uv run python --version'
Python 3.12.16
(exit 0)

$ uvc "$PROBE && uvx ruff@0.17.6 check --show-settings /tmp/probe.py \
  | grep -E '^Settings path|^linter.unresolved_target_version|^linter.line_length'"
linter.unresolved_target_version = none
linter.line_length = 88
(exit 0)

$ uvc "$PROBE && uvx mypy==2.4.1 /tmp/probe.py"
Success: no issues found in 1 source file
(exit 0)

$ ls -d .venv
ls: cannot access '.venv': No such file or directory
```

`uv lock --check` and `uv sync` fail: there is no project. ruff has no
`Settings path` and uses its defaults. mypy accepts the untyped probe, so
strict is not on.

`uv run python --version` passes, unlike the plan expected: outside a project
uv runs the image's Python. It is not a red check on its own. In the green run
it is chained after `uv sync --frozen --no-build`, which needs the project and
the lock.

## Phase 3: Green after `pyproject.toml` and `uv lock`

`uv sync` output (the 60 `+ package==version` lines) is shown once; later
runs use `-q`.

```
$ uvc 'uv lock'
Using CPython 3.12.16 interpreter at: /usr/local/bin/python3
Resolved 62 packages in 1.15s
(exit 0)

$ uvc 'uv lock --check'
Using CPython 3.12.16 interpreter at: /usr/local/bin/python3
Resolved 62 packages in 8ms
(exit 0)

$ uvc 'uv sync --frozen --no-build'
Using CPython 3.12.16 interpreter at: /usr/local/bin/python3
Creating virtual environment at: /tmp/venv
Prepared 60 packages in 4.86s
Installed 60 packages in 108ms
 + aiohappyeyeballs==2.7.1
 + aiohttp==3.14.5
 + aiosignal==1.4.0
 + annotated-doc==0.0.7
 + annotated-types==0.8.0
 + anyio==4.16.0
 + ast-serialize==0.13.1
 + attrs==26.1.0
 + certifi==2026.11.20
 + charset-normalizer==3.5.3
 + click==8.5.1
 + coverage==7.18.0
 + dnspython==2.9.2
 + email-validator==2.4.0
 + events==0.5
 + fastapi==0.165.0
 + frozenlist==1.8.0
 + grpcio==1.86.0
 + h11==0.16.0
 + httpcore==1.0.9
 + httptools==0.9.0
 + httpx==0.29.0
 + idna==3.20
 + iniconfig==2.3.1
 + librt==0.17.0
 + multidict==7.2.1
 + mypy==2.4.1
 + mypy-extensions==1.2.0
 + opensearch-protobufs==1.2.0
 + opensearch-py==3.2.0
 + opentelemetry-api==1.45.3
 + packaging==26.4
 + pathspec==1.1.1
 + pluggy==1.7.0
 + propcache==0.5.4
 + protobuf==7.36.2
 + pydantic==2.14.4
 + pydantic-core==2.50.5
 + pydantic-settings==2.16.3
 + pygments==2.21.0
 + pytest==9.2.0
 + pytest-asyncio==1.5.0
 + pytest-cov==7.1.0
 + python-dateutil==4.0.0
 + python-dotenv==1.2.4
 + python-json-logger==4.2.0
 + pyyaml==6.0.4
 + requests==2.34.2
 + respx==0.23.1
 + ruff==0.17.6
 + starlette==1.10.0
 + typing-extensions==4.16.0
 + typing-inspection==0.4.5
 + tzdata==2026.6
 + urllib3==2.8.0
 + uvicorn==0.55.0
 + uvloop==0.23.0
 + watchfiles==1.3.0
 + websockets==17.4
 + yarl==1.25.1
(exit 0)

$ uvc 'uv sync --frozen --no-build -q && uv tree --frozen --depth 1'
nevis-search-api v0.1.0
├── email-validator v2.4.0
├── fastapi v0.165.0
├── httpx v0.29.0
├── opensearch-py[async] v3.2.0
├── pydantic v2.14.4
├── pydantic-settings v2.16.3
├── python-json-logger v4.2.0
├── uvicorn[standard] v0.55.0
├── mypy v2.4.1 (group: dev)
├── pytest v9.2.0 (group: dev)
├── pytest-asyncio v1.5.0 (group: dev)
├── pytest-cov v7.1.0 (group: dev)
├── respx v0.23.1 (group: dev)
└── ruff v0.17.6 (group: dev)
(exit 0)

$ uvc 'uv sync --frozen --no-build && uv run python --version'
Python 3.12.16
(exit 0)

$ uvc "uv sync --frozen --no-build && $PROBE && uv run ruff check --show-settings /tmp/probe.py \
  | grep -E '^Settings path|^linter.unresolved_target_version|^linter.line_length'"
Settings path: "/src/pyproject.toml"
linter.unresolved_target_version = 3.12
linter.line_length = 100
(exit 0)

$ uvc "uv sync --frozen --no-build -q && $PROBE && uv run mypy --cache-dir /tmp/mypy_cache /tmp/probe.py"
/tmp/probe.py:1: error: Function is missing a type annotation  [no-untyped-def]
Found 1 error in 1 file (checked 1 source file)
(exit 1)

$ uvc "uv sync --frozen --no-build -q && uv run pytest --markers . \
  | grep -E '^@pytest.mark.(unit|component|integration|evaluation)'"
@pytest.mark.unit: single functions or classes, no I/O
@pytest.mark.component: whole app in-process over ASGITransport, fakes injected
@pytest.mark.integration: real stack (OpenSearch, Ollama)
@pytest.mark.evaluation: search quality on the labelled dataset
(exit 0)

$ uvc "uv sync --frozen --no-build -q && uv run pytest --markers -p no:cacheprovider . >/dev/null && echo no-config-error"
no-config-error
(exit 0)

$ uvc "uv sync --frozen --no-build && uv run coverage debug config \
  | grep -E '^ *(branch|fail_under|source):'"
                         branch: True
                     fail_under: 90.0
                         source: app
(exit 0)

$ ls -ln uv.lock
-rwxrwxrwx 1 1000 1000 146513 Dec  1 18:19 uv.lock
$ id -u
1000

$ ls -d .venv
ls: cannot access '.venv': No such file or directory
(exit 2)

$ git add pyproject.toml uv.lock
$ git ls-files --eol pyproject.toml uv.lock
i/lf    w/lf    attr/text=auto eol=lf 	pyproject.toml
i/lf    w/lf    attr/text=auto eol=lf 	uv.lock

$ git status --short --ignored
 M meta/plans/2026-12-01-0003-python-project-definition.md
A  pyproject.toml
A  uv.lock
?? meta/validations/2026-12-01-0003-python-project-definition.md
```

All 14 direct dependencies are at the design 6.3 versions and every package
installed from a wheel. Python is 3.12.16. ruff, mypy, pytest and coverage
each read their settings from `pyproject.toml`: ruff names the file, mypy
applies `strict`, pytest lists the four markers with no error under
`--strict-config`, and coverage reports branch, `fail_under` and source.

### Deviations from the plan

**pytest `--markers` with no path fails until `tests/` exists.** The plan's
command crashed:

```
$ uvc "uv sync --frozen --no-build && uv run pytest --markers \
  | grep -E '^@pytest.mark.(unit|component|integration|evaluation)'"
...
pytest.PytestConfigWarning: No files were found in testpaths; consider removing or adjusting your testpaths configuration. Searching recursively from the current directory instead.
(exit 1)
```

`testpaths = ["tests"]` names a folder that ticket 0005 creates, and
`filterwarnings = ["error"]` turns the warning into an error. The config is
correct; the failure shows `filterwarnings` is read. Until 0005, a bare
`pytest` fails the same way.

Passing a path skips `testpaths`. `/tmp` does not work: pytest then looks for
its config from `/tmp`, never reads `pyproject.toml`, and warns that
`asyncio_default_fixture_loop_scope` is unset:

```
$ uvc "uv sync --frozen --no-build -q && uv run pytest --markers /tmp \
  | grep -E '^@pytest.mark.(unit|component|integration|evaluation)'"
PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.
...
(exit 1)
```

`.` keeps `/src` as the rootdir, so the config is read. That is the command
used above.

**mypy wrote `.mypy_cache/` into the repo.** The first mypy run used the
default cache directory, the working directory. The folder is git-ignored
and was deleted. The re-run above passes `--cache-dir /tmp/mypy_cache`, and
`git status --ignored` shows nothing left behind.

**The ownership check is weak on `/mnt/f`.** `uv.lock` shows UID 1000, the
WSL user. But the repo is on a Windows drive mounted with drvfs, where every
file is shown as 1000 with mode `rwxrwxrwx`, so a root-owned file would look
the same. The container ran with `-u 1000:1000`, which is what keeps the
files from being written as root.

## Phase 4: Simplify pass

A fresh agent reviewed `pyproject.toml` and proposed changes without editing.
Accepted: remove ruff `target-version`, mypy `python_version` and
`[tool.ruff.lint.isort] known-first-party`, which all restate defaults. The
design (6.3) and ticket 0003 were updated to match.

Rejected: replacing `--strict-markers`, `--strict-config` and `xfail_strict`
with pytest's `strict`. In pytest 9.2 it also turns on
`strict_parametrization_ids`, and its help says the set may grow:

```
$ uvc "uv sync --frozen --no-build -q && uv run pytest --help -p no:cacheprovider . | grep -iA3 strict"
...
  strict (bool):        Enables all strictness options, currently:
                        strict_config, strict_markers, strict_xfail,
                        strict_parametrization_ids
...
```

`$PROBE312` is `printf 'type X = int\n' > /tmp/probe312.py`, syntax new in
3.12. `$ISORT` copies `pyproject.toml` to `/tmp/proj` next to an `app/`
package whose `main.py` is `import app` then `import fastapi`, and runs
`ruff check --no-cache --select I --diff app/main.py` there.

### Before the change

```
$ uvc "uv sync --frozen --no-build -q && $PROBE && uv run ruff check --show-settings /tmp/probe.py \
  | grep -E '^Settings path|^linter.unresolved_target_version|^linter.line_length'"
Settings path: "/src/pyproject.toml"
linter.unresolved_target_version = 3.12
linter.line_length = 100
(exit 0)

$ uvc "uv sync --frozen --no-build -q && $PROBE312 && uv run mypy --cache-dir /tmp/mypy_cache /tmp/probe312.py"
Success: no issues found in 1 source file
(exit 0)

$ uvc "uv sync --frozen --no-build -q && $ISORT"
--- app/main.py
+++ app/main.py
@@ -1,4 +1,5 @@
-import app
 import fastapi
 
+import app
+
 print(app, fastapi)

Would fix 1 error.
(exit 1)
```

### After the change

```
$ cp uv.lock /tmp/uv.lock.before
$ uvc 'uv lock'
Using CPython 3.12.16 interpreter at: /usr/local/bin/python3
Resolved 62 packages in 7ms
(exit 0)

$ diff /tmp/uv.lock.before uv.lock
(exit 0)

$ uvc 'uv lock --check'
Using CPython 3.12.16 interpreter at: /usr/local/bin/python3
Resolved 62 packages in 7ms
(exit 0)

$ uvc "uv sync --frozen --no-build 2>&1 | grep -E 'Installed|Prepared'"
Prepared 60 packages in 4.78s
Installed 60 packages in 102ms
(exit 0)

$ uvc 'uv sync --frozen --no-build -q && uv tree --frozen --depth 1'
(same 14 direct dependencies and versions as Phase 3)
(exit 0)

$ uvc 'uv sync --frozen --no-build -q && uv run python --version'
Python 3.12.16
(exit 0)

$ uvc "uv sync --frozen --no-build -q && $PROBE && uv run ruff check --show-settings /tmp/probe.py \
  | grep -E '^Settings path|^linter.unresolved_target_version|^linter.line_length'"
Settings path: "/src/pyproject.toml"
linter.unresolved_target_version = 3.12
linter.line_length = 100
(exit 0)

$ uvc "uv sync --frozen --no-build -q && $PROBE && uv run mypy --cache-dir /tmp/mypy_cache /tmp/probe.py"
/tmp/probe.py:1: error: Function is missing a type annotation  [no-untyped-def]
Found 1 error in 1 file (checked 1 source file)
(exit 1)

$ uvc "uv sync --frozen --no-build -q && $PROBE312 && uv run mypy --cache-dir /tmp/mypy_cache /tmp/probe312.py"
Success: no issues found in 1 source file
(exit 0)

$ uvc "uv sync --frozen --no-build -q && $ISORT"
--- app/main.py
+++ app/main.py
@@ -1,4 +1,5 @@
-import app
 import fastapi
 
+import app
+
 print(app, fastapi)

Would fix 1 error.
(exit 1)

$ uvc "uv sync --frozen --no-build -q && uv run pytest --markers . \
  | grep -E '^@pytest.mark.(unit|component|integration|evaluation)'"
@pytest.mark.unit: single functions or classes, no I/O
@pytest.mark.component: whole app in-process over ASGITransport, fakes injected
@pytest.mark.integration: real stack (OpenSearch, Ollama)
@pytest.mark.evaluation: search quality on the labelled dataset
(exit 0)

$ uvc "uv sync --frozen --no-build -q && uv run pytest --markers -p no:cacheprovider . >/dev/null && echo no-config-error"
no-config-error
(exit 0)

$ uvc "uv sync --frozen --no-build -q && uv run coverage debug config \
  | grep -E '^ *(branch|fail_under|source):'"
                         branch: True
                     fail_under: 90.0
                         source: app
(exit 0)

$ ls -d .venv
ls: cannot access '.venv': No such file or directory
(exit 2)

$ git add pyproject.toml uv.lock
$ git ls-files --eol pyproject.toml uv.lock
i/lf    w/lf    attr/text=auto eol=lf 	pyproject.toml
i/lf    w/lf    attr/text=auto eol=lf 	uv.lock
```

Every result matches the run before the change: ruff still targets 3.12,
mypy still accepts 3.12-only syntax and applies `strict`, and isort still
sorts `app` as first-party. `uv.lock` is byte-identical, because the lock
does not hold tool settings.
