---
date: "2026-12-01T21:00:00+00:00"
type: plan
skill: create-plan
ticket: "0005"
status: complete
---

# 0005: App Skeleton and Test Layout Implementation Plan

## Overview

Add `app/main.py` with a `create_app()` factory and a module-level `app`, and
the four test suite packages (`unit`, `component`, `integration`,
`evaluation`), each test marked by its folder. Component tests get a shared
`client` fixture over `httpx.ASGITransport`. The tests are written first,
reviewed and run by the user before `app/main.py` exists (CLAUDE.md rule 3).
A smoke check of the `runtime` image is recorded in
`meta/validations/2026-12-01-0005-app-skeleton-and-test-layout.md`.

## Current State Analysis

- `app/` holds only the empty `__init__.py` (0004).
- No `tests/` folder exists.
- `pyproject.toml` (0003) already has:
  - the four markers registered, with `--strict-markers`
    (`pyproject.toml:54`, `pyproject.toml:59`)
  - `asyncio_mode = "auto"` (`pyproject.toml:57`): async tests and fixtures
    need no decorator
  - `filterwarnings = ["error"]` (`pyproject.toml:56`): any warning, such as
    a deprecation from FastAPI, Starlette or httpx, fails the test
  - `pythonpath = ["."]` (`pyproject.toml:53`): `app` imports from the repo
    root
  - mypy `strict = true` over `files = ["app", "tests"]`
    (`pyproject.toml:43`): test code is fully typed too
  - ruff ignores `S101` (`assert`) under `tests/**` (`pyproject.toml:36`)
- The `dev` image (`nevis-search-api:dev`) has the tools on `PATH` and no
  code. The `runtime` image's command is already
  `uvicorn app.main:app --host 0.0.0.0 --port 8000` (`Dockerfile:29`), and it
  fails today with `Could not import module "app.main"`.
- There's no `Makefile` yet (0006). Until then everything runs with
  `docker run` of the `dev` image, the repo bind-mounted over `/app`.

## Desired End State

```
app/
├── __init__.py          (exists)
└── main.py              create_app() -> FastAPI; app = create_app()
tests/
├── __init__.py
├── conftest.py          marks each test by its folder
├── unit/
│   ├── __init__.py
│   └── test_main.py
├── component/
│   ├── __init__.py
│   ├── conftest.py      client fixture
│   └── test_app.py
├── integration/
│   └── __init__.py
└── evaluation/
    └── __init__.py
```

- `pytest` passes (5 tests). `pytest -m unit` runs only the 2 unit tests,
  and `pytest -m component` runs only the 3 component tests.
- `ruff check`, `ruff format --check` and `mypy` are clean.
- The `runtime` image starts and serves `GET /openapi.json` with `200`.

### Key Discoveries:

- Git doesn't track empty folders. `tests/integration/` and
  `tests/evaluation/` have no tests yet, so their `__init__.py` keeps them in
  the repo. The `__init__.py` files also stop pytest's default import mode
  from clashing on test files with the same name in different suites.
- `pytestmark` in a `conftest.py` doesn't apply to the tests below it, so
  folder-wide markers need a collection hook. One
  `pytest_collection_modifyitems` in `tests/conftest.py` marks every test by
  the first folder under `tests/`. A new test file can't be left unmarked.
- `httpx.ASGITransport` doesn't run the app's lifespan hook. There's no
  lifespan yet. The bootstrap ticket (1.2) decides how component tests deal
  with it.
- Our locked FastAPI generates an OpenAPI `3.1.0` document. For an empty app
  that's `{"openapi": "3.1.0", "info": {"title": "FastAPI", "version":
  "0.1.0"}, "paths": {}}` (checked in a throwaway container).

## What We're NOT Doing

- No other packages from the 6.1 tree (`config.py`, `api/`, `services/`,
  and so on): the tickets that fill them create them.
- No title, version or description in the OpenAPI document: the API
  contract tickets set them.
- No problem+json `404` body (5.4): the `404` test checks the status only.
  The problem+json ticket adds the body checks.
- No `openapi-spec-validator` dev dependency. Checked: version 0.9.0 is
  typed, validates FastAPI's 3.1.0 output without warnings, and catches
  errors our key checks miss (for example a parameter with no `in`). But it
  adds 11 packages to `uv.lock`, and an empty app can't produce an invalid
  document. **Add it in the API-contract ticket** that starts customising
  the OpenAPI output (overridden `400`/`415`/`422`, problem+json responses,
  the `SearchResult` `oneOf` and discriminator), with a single
  `validate(spec)` assertion.
- No lifespan hook, settings, logging or middleware.
- No `Makefile`, coverage run or README section (0006).
- No `api` compose service (0007): the `runtime` smoke check uses plain
  `docker run`.

## Implementation Approach

Test-driven, per CLAUDE.md rule 3:

1. The agent writes the tests and shows them to the user for review.
2. The user runs them and sees them fail, because `app.main` doesn't exist.
3. Only then does the agent write `app/main.py`, and the tests go green.

All commands run in WSL Ubuntu from `/mnt/f/Nevis - Backend Home Assignment`.
The agent runs them through a script file, because PowerShell mangles nested
quotes. The `dev` image runs as the WSL user (`--user`), so `.pytest_cache`,
`.mypy_cache`, `.ruff_cache` and `__pycache__` on the bind mount aren't owned
by root:

```bash
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/app nevis-search-api:dev pytest
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/app nevis-search-api:dev ruff check
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/app nevis-search-api:dev ruff format --check
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/app nevis-search-api:dev mypy
```

The `dev` image is rebuilt first (`docker build --target dev -t
nevis-search-api:dev .`), which is fully cached unless the lock changed.

## Phase 1: Tests First (Red)

### Overview

Create the test packages, the marker hook, the `client` fixture and the
first five tests. No production code.

### Changes Required:

#### 1. Suite packages

**Files** (new, empty): `tests/__init__.py`, `tests/unit/__init__.py`,
`tests/component/__init__.py`, `tests/integration/__init__.py`,
`tests/evaluation/__init__.py`

#### 2. Marker hook

**File**: `tests/conftest.py` (new)

```python
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).parent


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        item.add_marker(item.path.relative_to(TESTS_DIR).parts[0])
```

Notes (for the user; the file itself has no comments, rule 1):

- pytest calls this hook once, after collecting every test. Each test gets
  the marker named by the first folder under `tests/`, so
  `pytest -m component` selects exactly `tests/component/`.
- Every test gets the marker named by its first folder under `tests/`.
  `--strict-markers` rejects any folder that isn't a registered marker, so a
  stray test stops the run with an internal error naming it.
- A hook may declare only the arguments it uses (`items`).

Amended after the Phase 4 simplify pass. Original code and note:

```python
SUITES = ("unit", "component", "integration", "evaluation")
TESTS_DIR = Path(__file__).parent


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        suite = item.path.relative_to(TESTS_DIR).parts[0]
        if suite in SUITES:
            item.add_marker(suite)
```

```
- The marker names match the ones registered in `pyproject.toml`, and
  `--strict-markers` would reject a typo.
```

Why: `SUITES` repeated the `markers` list in `pyproject.toml`, and its guard
left any test outside the four folders (directly in `tests/`, or in a
misspelled folder) unmarked. Plain `pytest` ran it, but every `-m` selection,
and so every 0006 `make test-*` target, skipped it silently. Without the
guard, `--strict-markers` rejects such a test (exit code 3, ending
`'<name>' not found in `markers` configuration option`), so
`pyproject.toml` is the only list of suites. Evidence is in the validation
file's simplify section.

#### 3. Component client fixture

**File**: `tests/component/conftest.py` (new)

```python
from collections.abc import AsyncIterator

import httpx
import pytest

from app.main import create_app


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
```

Notes:

- A new app per test (function-scoped fixture): no state leaks between
  tests. Later tickets add `dependency_overrides` on that app.
- `ASGITransport` calls the app in-process. Real routing, middleware and
  error handlers run, with no server or network.
- `base_url` is required by httpx for relative paths. The host is never
  resolved.

#### 4. Component tests

**File**: `tests/component/test_app.py` (new)

```python
import httpx


async def test_openapi_document_is_served(client: httpx.AsyncClient) -> None:
    response = await client.get("/openapi.json")

    assert response.status_code == 200
    document = response.json()
    assert document["openapi"].startswith("3.")
    assert "info" in document
    assert "paths" in document


async def test_swagger_ui_is_served(client: httpx.AsyncClient) -> None:
    response = await client.get("/docs")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


async def test_unknown_path_returns_404(client: httpx.AsyncClient) -> None:
    response = await client.get("/no-such-path")

    assert response.status_code == 404
```

#### 5. Unit tests

**File**: `tests/unit/test_main.py` (new)

```python
from fastapi import FastAPI

from app import main


def test_create_app_returns_a_new_app_each_call() -> None:
    assert main.create_app() is not main.create_app()


def test_module_exposes_an_app_for_uvicorn() -> None:
    assert isinstance(main.app, FastAPI)
```

Notes:

- The first test is the ticket's "no shared global state" criterion: every
  call builds its own app, so the fixture's apps are independent.
- The second guards the `runtime` command, `uvicorn app.main:app`.

### Success Criteria:

#### Automated Verification (the user runs these):

- [x] `pytest` fails with exit code 2: two collection errors, both on the
      missing module (`tests/component`: `No module named 'app.main'`;
      `tests/unit/test_main.py`: `cannot import name 'main' from 'app'`).
- [x] `ruff check` fails only with `I001` on `tests/component/conftest.py`.
- [x] `ruff format --check` passes.
- [x] `mypy` fails only on the missing `app.main` module.

#### Amended after the first red run

The criteria above replace the original ones, which the first red run
didn't match. The test files are unchanged. The run is in
`meta/validations/2026-12-01-0005-app-skeleton-and-test-layout.md`.

Original:

```
- [ ] `pytest` fails: `ImportError while loading conftest
      '/app/tests/component/conftest.py'` (`No module named 'app.main'`),
      exit code 4.
- [ ] `ruff check` and `ruff format --check` pass on the tests.
- [ ] `mypy` fails only on the missing `app.main` module.
```

Why:

- **pytest exit code 2, not 4.** pytest exits with 4 only when a conftest
  it loads at startup (the root or `tests/` one) fails. `tests/component/conftest.py`
  is loaded during collection, so its import error is a collection error
  (exit 2). The unit test file's import fails the same way, so both suites
  show their own error.
- **`ruff check` fails with `I001`.** Ruff marks an import as first-party
  only when it finds the module under its `src` roots. With no
  `app/main.py`, `app.main` is taken as third-party and ruff wants it
  grouped with `httpx` and `pytest`. In a temporary copy with an empty
  `app/main.py`, ruff marks it first-party and passes, so the current
  order is the right one for Phase 2 and the tests aren't changed.
- **`mypy` and `ruff format --check`** matched the original criteria.

#### Manual Verification:

- [x] The user reviews the tests and confirms they cover the ticket's
      acceptance criteria.
- [x] The agent commits the tests after the user's OK.

---

## Phase 2: Implementation (Green)

### Changes Required:

#### 1. App factory

**File**: `app/main.py` (new)

```python
from fastapi import FastAPI


def create_app() -> FastAPI:
    return FastAPI()


app = create_app()
```

Notes:

- `create_app()` is where later tickets add routers, middleware, exception
  handlers and the lifespan hook.
- `app` is built once at import for uvicorn. Tests always call
  `create_app()` and never share it.

### Success Criteria:

#### Automated Verification:

- [x] `pytest`: 5 passed, no warnings (`filterwarnings = error`).
- [x] `pytest -m unit`: 2 passed, 3 deselected.
- [x] `pytest -m component`: 3 passed, 2 deselected.
- [x] `pytest -m "integration or evaluation"`: 5 deselected, no tests run
      (exit code 5).
- [x] `ruff check`, `ruff format --check` and `mypy` pass.
- [x] `git ls-files --eol app/main.py tests` shows LF (`i/lf`) for every
      non-empty file.

#### Manual Verification:

- [x] The user runs `pytest` and sees it pass (run by the agent at the user's
      request).
- [x] The agent commits `app/main.py` after the user's OK.

---

## Phase 3: Runtime Smoke Check

### Overview

Show the `runtime` image now starts and serves the app. The same script runs
before Phase 2 (red) and after it (green), and each command and its output
goes in `meta/validations/2026-12-01-0005-app-skeleton-and-test-layout.md`.
The red run happens at the start of the ticket, against the current image.

### Commands

```bash
docker build --target runtime -t nevis-search-api:runtime .
docker run -d --name nevis-smoke nevis-search-api:runtime
docker exec nevis-smoke python -c '
import time, urllib.request
for _ in range(30):
    try:
        response = urllib.request.urlopen("http://127.0.0.1:8000/openapi.json")
        print(response.status, response.read().decode())
        break
    except OSError:
        time.sleep(0.5)
else:
    raise SystemExit("not serving")
'
docker logs nevis-smoke
docker rm -f nevis-smoke
```

The request runs inside the container, with the image's own Python, so no
port is published and nothing is needed on the host.

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [x] Before: the container exits at once, `docker exec` fails (container
      not running), and the logs show `Could not import module "app.main"`.
- [x] After: `200` and the OpenAPI document; the logs show uvicorn's startup
      lines and the `GET /openapi.json` request.
- [x] No `nevis-smoke` container is left (`docker ps -a`).

---

## Phase 4: Wrap-up (CLAUDE.md rules 2 and 4)

- After each phase, explain what changed, why, and how it affects later
  tickets, and wait for the user to confirm.
- A fresh agent runs the `simplify` skill on the change, keeping it minimal.
  If anything changes, re-run the Phase 2 and Phase 3 checks.
- Mark ticket 0005 and this plan complete.
- The agent commits after the user's OK.

## Testing Strategy

### Unit Tests:

- `create_app()` builds a new app each call.
- `app.main.app` is a `FastAPI` instance (what uvicorn loads).

### Component Tests:

- `GET /openapi.json` returns `200` with an OpenAPI 3.x document that has
  `info` and `paths`.
- `GET /docs` returns `200` HTML.
- An unknown path returns `404`.

### Integration and Evaluation:

- None yet: the folders exist and are marked, and 0008 adds the first
  integration test.

### Manual Testing Steps:

1. Run `pytest` in the `dev` image before Phase 2: it fails on the missing
   `app.main`.
2. Run it after Phase 2: 5 passed.
3. Run `pytest -m unit` and `pytest -m component`: each runs only its suite.

## Performance Considerations

None. The component tests run in-process and take well under a second.

## Migration Notes

- Reverting: delete `app/main.py` and `tests/`. The `runtime` image goes back
  to failing on start, as after 0004.
- 0006 replaces the `docker run` commands with `make test-unit`,
  `make test-component`, `make lint` and `make typecheck`, which rely on the
  markers set here.

## References

- Ticket: `meta/tickets/0005-app-skeleton-and-test-layout.md`
- Design: `meta/research/2026-12-01-search-api-architecture.md` (6.1, 6.2,
  7, 7.2). Section 7 corrected in this plan's commit: the 90% coverage
  minimum is `fail_under = 90` in `pyproject.toml`, not
  `--cov-fail-under=90`.
- Previous: `meta/plans/2026-12-01-0004-dockerfile-dev-and-runtime-targets.md`
- Next: `meta/tickets/0006-tools-service-and-quality-gates.md`
