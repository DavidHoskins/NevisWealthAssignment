---
date: "2026-12-01"
type: validation
ticket: "0005"
plan: meta/plans/2026-12-01-0005-app-skeleton-and-test-layout.md
---

# 0005: App Skeleton and Test Layout — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`. The build output is filtered to the `runtime` steps. A
`sleep 2` after `docker run -d` lets a failing container exit before
`docker exec`, so the red run doesn't race it.

## Runtime smoke check: red (before `app/main.py`)

```
$ docker build --target runtime -t nevis-search-api:runtime .
#8 [runtime 1/4] RUN useradd --system --uid 10001 app
#12 [runtime 2/4] WORKDIR /app
#14 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#15 [runtime 4/4] COPY app ./app
#16 naming to docker.io/library/nevis-search-api:runtime 0.0s done
(exit 0)

$ docker run -d --name nevis-smoke nevis-search-api:runtime
aace73d06e6f2be8004920ff7505fe391b4c44191d90321697eca6cdd3ea4454
(exit 0)

$ docker exec nevis-smoke python -c '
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
Error response from daemon: container aace73d06e6f2be8004920ff7505fe391b4c44191d90321697eca6cdd3ea4454 is not running
(exit 1)

$ docker logs nevis-smoke
ERROR:    Error loading ASGI app. Could not import module "app.main".
(exit 0)

$ docker rm -f nevis-smoke
nevis-smoke
(exit 0)

$ docker ps -a --filter name=nevis-smoke --format "{{.Names}}"
(exit 0)
```

The container exits at once on the missing `app.main`, `docker exec` finds it
stopped, and no container is left.

## Tests: red (Phase 1, before `app/main.py`)

Run by the agent at the user's request. Each command is
`docker run --rm --user "$(id -u):$(id -g)" -v "$PWD":/app nevis-search-api:dev <command>`.

```
$ pytest
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 0 items / 2 errors

==================================== ERRORS ====================================
_______________________ ERROR collecting tests/component _______________________
...
tests/component/conftest.py:6: in <module>
    from app.main import create_app
E   ModuleNotFoundError: No module named 'app.main'
___________________ ERROR collecting tests/unit/test_main.py ___________________
ImportError while importing test module '/app/tests/unit/test_main.py'.
...
tests/unit/test_main.py:3: in <module>
    from app import main
E   ImportError: cannot import name 'main' from 'app' (/app/app/__init__.py)
=========================== short test summary info ============================
ERROR tests/component - ModuleNotFoundError: No module named 'app.main'
ERROR tests/unit/test_main.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
============================== 2 errors in 1.64s ===============================
(exit 2)

$ ruff check
I001 [*] Import block is un-sorted or un-formatted
 --> tests/component/conftest.py:1:1
  |
1 | / from collections.abc import AsyncIterator
2 | |
3 | | import httpx
4 | | import pytest
5 | |
6 | | from app.main import create_app
  | |_______________________________^
help: Organize imports
  |
4 | import pytest
  -
5 | from app.main import create_app
  |

Found 1 error.
[*] 1 fixable with `--fix`.
(exit 1)

$ ruff format --check
38 files already formatted
(exit 0)

$ mypy
tests/component/conftest.py:6: error: Cannot find implementation or library stub for module named "app.main"  [import-not-found]
tests/component/conftest.py:6: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
Found 1 error in 1 file (checked 10 source files)
(exit 1)
```

Every failure is the missing `app.main`. Two results differ from the plan's
original Phase 1 criteria, so the criteria were amended (the plan keeps the
original lines and the reasons).

### Deviation 1: `pytest` exits with 2, not 4

Planned: `ImportError while loading conftest
'/app/tests/component/conftest.py'` (`No module named 'app.main'`), exit
code 4.

Got: two collection errors, exit code 2.

Why: pytest exits with 4 only when a conftest loaded at startup (the root or
`tests/` one) fails. `tests/component/conftest.py` is loaded during
collection, so its failure is a collection error. The unit test file fails
to import the same way, so each suite shows its own error.

### Deviation 2: `ruff check` reports `I001`

Planned: `ruff check` passes on the tests.

Got: `I001` on `tests/component/conftest.py`, asking for `app.main` to be
grouped with `httpx` and `pytest`.

Why: ruff marks an import as first-party only when it finds the module under
its `src` roots (`/app`, `/app/src`). With no `app/main.py`, `app.main` is
categorised third-party. `from app import main` in `tests/unit/test_main.py`
isn't flagged because the `app` package exists. Evidence, from `ruff check
-v`:

```
$ ruff check -v tests/component/conftest.py 2>&1 | grep Categorized
Categorized 'pytest' as Known(ThirdParty) (NoMatch)
Categorized 'httpx' as Known(ThirdParty) (NoMatch)
Categorized 'app.main' as Known(ThirdParty) (NoMatch)
Categorized 'collections.abc' as Known(StandardLibrary) (KnownStandardLibrary)
```

The same check in a temporary copy of `pyproject.toml`, `app` and `tests`,
with an empty `app/main.py` added (the copy was deleted afterwards):

```
$ copy=$(mktemp -d)
$ cp -r pyproject.toml app tests "$copy"
$ touch "$copy/app/main.py"
$ docker run --rm --user "$(id -u):$(id -g)" -v "$copy":/app nevis-search-api:dev \
    ruff check -v tests/component/conftest.py 2>&1 | grep -E "Categorized 'app|All checks|Found"
Categorized 'app.main' as Known(FirstParty) (SourceMatch("/app"))
All checks passed!
(exit 0)
$ rm -rf "$copy"
```

So the current import order is correct once `app/main.py` exists, and the
test file is left as written. Phase 2 confirms `ruff check` passes.

## Tests: green (Phase 2, after `app/main.py`)

Same `docker run` prefix as the red run. The pytest header lines are cut.

```
$ pytest
collected 5 items

tests/component/test_app.py ...                                          [ 60%]
tests/unit/test_main.py ..                                               [100%]

============================== 5 passed in 1.37s ===============================
(exit 0)

$ pytest -m unit
collected 5 items / 3 deselected / 2 selected

tests/unit/test_main.py ..                                               [100%]

======================= 2 passed, 3 deselected in 1.02s ========================
(exit 0)

$ pytest -m component
collected 5 items / 2 deselected / 3 selected

tests/component/test_app.py ...                                          [100%]

======================= 3 passed, 2 deselected in 0.92s ========================
(exit 0)

$ pytest -m "integration or evaluation"
collected 5 items / 5 deselected / 0 selected

============================ 5 deselected in 0.86s =============================
(exit 5)

$ ruff check
All checks passed!
(exit 0)

$ ruff format --check
39 files already formatted
(exit 0)

$ mypy
Success: no issues found in 11 source files
(exit 0)

$ git add app/main.py
$ git ls-files --eol app/main.py tests
i/lf    w/lf    attr/text=auto eol=lf 	app/main.py
i/none  w/none  attr/text=auto eol=lf 	tests/__init__.py
i/none  w/none  attr/text=auto eol=lf 	tests/component/__init__.py
i/lf    w/lf    attr/text=auto eol=lf 	tests/component/conftest.py
i/lf    w/lf    attr/text=auto eol=lf 	tests/component/test_app.py
i/lf    w/lf    attr/text=auto eol=lf 	tests/conftest.py
i/none  w/none  attr/text=auto eol=lf 	tests/evaluation/__init__.py
i/none  w/none  attr/text=auto eol=lf 	tests/integration/__init__.py
i/none  w/none  attr/text=auto eol=lf 	tests/unit/__init__.py
i/lf    w/lf    attr/text=auto eol=lf 	tests/unit/test_main.py
$ git reset -q app/main.py
```

Every Phase 2 criterion passes with no warnings. Each marker selects exactly
its own folder. `ruff check` now passes with the test files unchanged,
confirming deviation 2: `app.main` is first-party once it exists. Every
non-empty file is LF; the `__init__.py` files are empty (`i/none`).
