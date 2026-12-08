---
date: "2026-12-08"
type: validation
ticket: "0037"
plan: meta/plans/2026-12-08-0037-domain-errors-as-problem-details.md
---

# 0037: Domain Errors as Problem Details — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each script in one `wsl` call starting with `make up`,
stderr merged into stdout. `$ cmd` is the command, then its output, then
`(exit N)` (the exit of the whole pipeline). `make` exits 2 when its recipe
fails; `grep` exits 1 on no match. `$S` is the session scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s37`).
No command reads or prints `.env`.

**Recording.** Each command was run by a helper that writes `$ cmd`, the
merged output and `(exit N)` to its own new file, `$S/out/NN-<name>.txt`,
and refuses to overwrite one that exists (`$S/lib.sh`). Every block below
is pasted from the file named above it, unchanged unless marked *trimmed*.
Where a command's own pipe (`tail`) shortens its output, that is part of
the command and shown in it (collection counts, the
`--continue-on-collection-errors` summaries and the baseline `make check`
in block 05 only; block 05 passed, and `pipefail` makes its exit the
exit of `make check`; no other test run of `make` is shortened by a pipe).
A rerun has a new number.

## Before (Phase 1, item 1)

Run before any file changed.

`$S/out/01-git-status.txt`

```
$ git status --porcelain; git branch --show-current
ticket/0037-domain-errors-as-problem-details
(exit 0)
```

`$S/out/02-collect-unit.txt`, `03-collect-component.txt`,
`04-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
502/647 tests collected (145 deselected) in 5.41s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
102/647 tests collected (545 deselected) in 6.21s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/647 tests collected (604 deselected) in 5.45s
(exit 0)
```

`$S/out/05-make-check.txt`

```
$ make check 2>&1 | tail -15
tests/unit/test_redaction.py ........................................... [ 84%]
........................................................................ [ 96%]
...............                                                          [ 98%]
tests/unit/test_runner.py ........                                       [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     891      0    190      0   100%

29 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 604 passed, 43 deselected in 36.39s ======================
(exit 0)
```

`$S/out/06-grep-services.txt`

```
$ grep -rnE "^\s*(from|import) (fastapi|starlette)" app/services
(exit 1)
```

## Phase 1: the red run

Written: `tests/unit/test_domain_errors.py` (6 cases) and
`tests/component/test_domain_errors.py` (7 cases). No file under `app/`
changed.

`$S/out/07-git-status-app.txt`

```
$ git status --porcelain app/; git status --porcelain
?? tests/component/test_domain_errors.py
?? tests/unit/test_domain_errors.py
(exit 0)
```

`$S/out/08-make-test-unit.txt`

```
$ make test-unit 2>&1
docker compose run --rm tools pytest -m unit
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 647 items / 2 errors / 145 deselected / 502 selected

==================================== ERRORS ====================================
____________ ERROR collecting tests/component/test_domain_errors.py ____________
ImportError while importing test module '/app/tests/component/test_domain_errors.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/component/test_domain_errors.py:10: in <module>
    from app.services.errors import (
E   ModuleNotFoundError: No module named 'app.services.errors'
______________ ERROR collecting tests/unit/test_domain_errors.py _______________
ImportError while importing test module '/app/tests/unit/test_domain_errors.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_domain_errors.py:8: in <module>
    from app.services.errors import (
E   ModuleNotFoundError: No module named 'app.services.errors'
=========================== short test summary info ============================
ERROR tests/component/test_domain_errors.py
ERROR tests/unit/test_domain_errors.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 145 deselected, 2 errors in 7.45s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)
```

`$S/out/09-unit-continue.txt`: every other unit test passes (502). The exit
is 1 because of the two collection errors.

```
$ docker compose run --rm -T tools pytest -m unit --continue-on-collection-errors 2>&1 | tail -15
______________ ERROR collecting tests/unit/test_domain_errors.py _______________
ImportError while importing test module '/app/tests/unit/test_domain_errors.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_domain_errors.py:8: in <module>
    from app.services.errors import (
E   ModuleNotFoundError: No module named 'app.services.errors'
=========================== short test summary info ============================
ERROR tests/component/test_domain_errors.py
ERROR tests/unit/test_domain_errors.py
================ 502 passed, 145 deselected, 2 errors in 16.53s ================

(exit 1)
```

`$S/out/10-make-test-component.txt` (*trimmed*: the two collection error
blocks, identical to `08`'s, are cut where marked)

```
$ make test-component 2>&1
docker compose run --rm tools pytest -m component
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 647 items / 2 errors / 545 deselected / 102 selected

==================================== ERRORS ====================================
[... trimmed: the same two ModuleNotFoundError blocks as 08 ...]
=========================== short test summary info ============================
ERROR tests/component/test_domain_errors.py
ERROR tests/unit/test_domain_errors.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 545 deselected, 2 errors in 6.82s =======================

make: *** [Makefile:71: test-component] Error 2
(exit 2)
```

`$S/out/11-component-continue.txt` (*trimmed*: the error block above the
summary, identical to `09`'s, cut where marked)

```
$ docker compose run --rm -T tools pytest -m component --continue-on-collection-errors 2>&1 | tail -15
[... trimmed: the tests/unit/test_domain_errors.py ModuleNotFoundError block, as in 09 ...]
=========================== short test summary info ============================
ERROR tests/component/test_domain_errors.py
ERROR tests/unit/test_domain_errors.py
================ 102 passed, 545 deselected, 2 errors in 9.51s =================

(exit 1)
```

`$S/out/12-make-lint.txt` (*trimmed*: the two `I001` blocks, the same as
in `14`, cut where marked)

```
$ make lint
docker compose run --rm tools ruff check
[... trimmed: I001 for tests/component/test_domain_errors.py and tests/unit/test_domain_errors.py, as in 14 ...]
S603 `subprocess` call: check for execution of untrusted input
  --> tests/unit/test_domain_errors.py:47:14
   |
46 | def test_the_services_import_nothing_from_fastapi_or_starlette() -> None:
47 |     result = subprocess.run(
   |              ^^^^^^^^^^^^^^
48 |         [sys.executable, "-c", IMPORT_SERVICES], cwd=ROOT, capture_output=True, text=True
49 |     )
   |

Found 3 errors.
[*] 2 fixable with `--fix`.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

**Deviation from the plan ("`make lint` passes").** Two findings:

- `S603` on the subprocess the plan's no-HTTP test runs. It runs
  `sys.executable` with a constant script, so there's no untrusted input.
  Fixed with a per-file ignore in `pyproject.toml`,
  `"tests/unit/test_domain_errors.py" = ["S603"]`, scoped to this one file
  (the project has no `noqa` comments, and CLAUDE.md rule 1 rules out
  comments).
- `I001` on both new files: while `app.services.errors` doesn't exist, ruff
  sorts it as a third-party module. This is an artifact of the red state; it
  goes away once the module exists (`17`: `All checks passed!`), with the
  imports unchanged.

`$S/out/14-make-lint.txt` (*trimmed*: the `I001` diagnostics' source
excerpts, cut where marked), after the per-file ignore: only the two `I001`
remain.

```
$ make lint
docker compose run --rm tools ruff check
I001 [*] Import block is un-sorted or un-formatted
  --> tests/component/test_domain_errors.py:1:1
[... trimmed: source excerpt and suggested order ...]
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_domain_errors.py:1:1
[... trimmed: source excerpt and suggested order ...]
Found 2 errors.
[*] 2 fixable with `--fix`.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

`$S/out/13-make-typecheck.txt`: fails only on the missing module, in the
two new files.

```
$ make typecheck
docker compose run --rm tools mypy
tests/unit/test_domain_errors.py:8: error: Cannot find implementation or library stub for module named "app.services.errors"  [import-not-found]
tests/component/test_domain_errors.py:10: error: Cannot find implementation or library stub for module named "app.services.errors"  [import-not-found]
tests/component/test_domain_errors.py:10: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
Found 2 errors in 2 files (checked 80 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

`$S/out/15-git-status-app.txt`: end of Phase 1, nothing under `app/`
changed.

```
$ git status --porcelain app/; git status --porcelain
 M pyproject.toml
?? tests/component/test_domain_errors.py
?? tests/unit/test_domain_errors.py
(exit 0)
```

## Phase 2: the code and the docs

`$S/out/16-make-check.txt`: the first run after the code; `ruff check`
passes (the `I001` are gone), `ruff format` wants one decorator on one
line.

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
unformatted: File would be reformatted
  --> tests/unit/test_domain_errors.py:36:26
   |
35 |
   - @pytest.mark.parametrize(
   -     "error_type", [DependencyUnavailable, DependencyTimeout, DependencyFailed]
   - )
36 + @pytest.mark.parametrize("error_type", [DependencyUnavailable, DependencyTimeout, DependencyFailed])
37 | def test_dependency_errors_keep_the_dependency(error_type: type[DependencyError]) -> None:
   |

1 file would be reformatted, 80 files already formatted

make: *** [Makefile:59: lint] Error 1
(exit 2)
```

`$S/out/17-make-check.txt` passed after that fix (617 passed, 100%), before
the docs changed. `$S/out/18-make-check.txt` is the final run, after the
design and README changes (*trimmed*: the per-file progress lines, cut
where marked):

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
81 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 81 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 660 items / 43 deselected / 617 selected

[... trimmed: per-file progress lines, all dots ...]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     923      0    190      0   100%

30 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 617 passed, 43 deselected in 35.37s ======================
(exit 0)
```

`$S/out/19-make-test-integration.txt` (in full)

```
$ make test-integration 2>&1
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 660 items / 617 deselected / 43 selected

tests/integration/test_client_mapping.py ...................             [ 44%]
tests/integration/test_embedding_model.py ..                             [ 48%]
tests/integration/test_health.py .                                       [ 51%]
tests/integration/test_indices.py ..........                             [ 74%]
tests/integration/test_pipelines.py ...                                  [ 81%]
tests/integration/test_radial_search.py .                                [ 83%]
tests/integration/test_stack.py ..                                       [ 88%]
tests/integration/test_startup_check.py ..                               [ 93%]
tests/integration/test_summary_model.py ...                              [100%]

================ 43 passed, 617 deselected in 82.49s (0:01:22) =================
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
(exit 0)
```

`$S/out/20-collect-unit.txt`, `21-collect-component.txt`,
`22-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
508/660 tests collected (152 deselected) in 3.77s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
109/660 tests collected (551 deselected) in 4.87s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/660 tests collected (617 deselected) in 5.05s
(exit 0)
```

Unit 508 as planned (502 + 2 + 3 + 1). Component is 109, not the plan's
110: the plan's sum, 102 + 5 + 1 + 1, is 109. No case was split or merged.

`$S/out/23-grep-services.txt` (acceptance criterion 3)

```
$ grep -rnE "^\s*(from|import) (fastapi|starlette)" app/services
(exit 1)
```

`$S/out/24-grep-docs.txt`: the README sentence, design 5.4 and 6.5.

```
$ grep -n "Dependency error" README.md meta/research/2026-12-01-search-api-architecture.md
README.md:241:A dependency failure is logged once, at `ERROR` as `Dependency error`, with
meta/research/2026-12-01-search-api-architecture.md:930:`Dependency error`, with `dependency`, `status` and `cause` (`Type:
meta/research/2026-12-01-search-api-architecture.md:1257:  its handler, at `ERROR` as `Dependency error` (5.4); its response isn't
(exit 0)
```

`$S/out/25-git-status.txt` (before this validation file was written)

```
$ git status --porcelain
 M README.md
 M app/api/errors.py
 M meta/plans/2026-12-08-0037-domain-errors-as-problem-details.md
 M meta/research/2026-12-01-search-api-architecture.md
 M pyproject.toml
?? app/services/errors.py
?? tests/component/test_domain_errors.py
?? tests/unit/test_domain_errors.py
(exit 0)
```

The plan's list plus `pyproject.toml` (the `S603` per-file ignore, Phase 1)
and this file.

## Review round 1 fixes

Fixes for `meta/reviews/prs/0037-domain-errors-as-problem-details-review-1.md`
findings 1, 2, 3, 5, 6, 7, 9 and 11, recorded as above, numbering on
from 25.

- Finding 1: the README row and design 5.3's row split by dependency:
  OpenSearch `503`; Ollama `503` / `504` / `502`.
- Finding 2: the Recording paragraph names block 05.
- Finding 3: `DependencyError` takes an optional `reason` and an optional
  `fields` mapping; the handler logs `reason` and spreads `fields` into the
  `Dependency error` line. The body is unchanged.
- Finding 5: `DependencyError` is in `ERROR_HANDLERS` as `503`.
- Findings 6, 7: design 5.4 (the `409` reservation conflict, a subclass
  for 0039, the `__context__` fallback, `null`, `reason` and `fields`).
- Finding 9: a route that raises `from` a connection error while handling
  a `ValueError`; the logged cause must be the connection error.
- Finding 11: the no-HTTP test walks subpackages (`walk_packages`).

New tests: unit `test_a_dependency_error_carries_a_reason_and_log_fields`,
and `reason`/`fields` defaults added to
`test_dependency_errors_keep_the_dependency`; component
`test_a_reason_and_log_fields_are_logged_redacted_and_kept_out_of_the_body`,
`test_the_logged_cause_is_the_one_raised_from_not_the_one_handled` and a
`base` case of `test_each_domain_error_becomes_its_problem`. Unit 508 → 509,
component 109 → 112.

### The red run

Only the two test files changed.

`$S/out/26-git-status.txt`

```
$ git status --porcelain
 M tests/component/test_domain_errors.py
 M tests/unit/test_domain_errors.py
(exit 0)
```

`$S/out/27-make-test-unit.txt` (*trimmed*: the collection header, the
other files' progress lines and three of the four tracebacks)

```
$ make test-unit 2>&1
docker compose run --rm tools pytest -m unit
[...]
collected 664 items / 155 deselected / 509 selected
[...]
tests/unit/test_domain_errors.py ..FFFF.                                 [ 48%]
[...]
E       AttributeError: 'DependencyUnavailable' object has no attribute 'reason'
[...]
E       AttributeError: 'DependencyTimeout' object has no attribute 'reason'
[...]
E       AttributeError: 'DependencyFailed' object has no attribute 'reason'
[...]
___________ test_a_dependency_error_carries_a_reason_and_log_fields ____________

    def test_a_dependency_error_carries_a_reason_and_log_fields() -> None:
>       error = DependencyFailed("ollama", reason="model not found", fields={"client_id": "c1"})
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       TypeError: DependencyError.__init__() got an unexpected keyword argument 'reason'

tests/unit/test_domain_errors.py:47: TypeError
=========================== short test summary info ============================
FAILED tests/unit/test_domain_errors.py::test_dependency_errors_keep_the_dependency[DependencyUnavailable]
FAILED tests/unit/test_domain_errors.py::test_dependency_errors_keep_the_dependency[DependencyTimeout]
FAILED tests/unit/test_domain_errors.py::test_dependency_errors_keep_the_dependency[DependencyFailed]
FAILED tests/unit/test_domain_errors.py::test_a_dependency_error_carries_a_reason_and_log_fields
================ 4 failed, 505 passed, 155 deselected in 20.00s ================

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

The `walk_packages` test is among the passes: it changes no behaviour.

`$S/out/28-make-test-component.txt` (*trimmed*: the tracebacks, except
each one's last frame)

```
$ make test-component 2>&1
docker compose run --rm tools pytest -m component
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 664 items / 552 deselected / 112 selected

tests/component/test_app.py .....                                        [  4%]
tests/component/test_auth.py ..................                          [ 20%]
tests/component/test_body_limit.py .................                     [ 35%]
tests/component/test_domain_errors.py .....F...F                         [ 44%]
tests/component/test_errors.py ........................                  [ 66%]
tests/component/test_health.py ...........                               [ 75%]
tests/component/test_request_id.py ...........................           [100%]

=================================== FAILURES ===================================
_ test_each_domain_error_becomes_its_problem[base-503-Service Unavailable-A dependency is unavailable-opensearch] _
[...]
E       assert 500 == 503
E        +  where 500 = <Response [500 Internal Server Error]>.status_code
[...]
  File "/app/tests/component/test_domain_errors.py", line 69, in domain
    raise ERRORS[name]()
app.services.errors.DependencyError: opensearch
INFO     app.api.middleware:middleware.py:69 Request handled
__ test_a_reason_and_log_fields_are_logged_redacted_and_kept_out_of_the_body ___
[...]
E       assert 500 == 502
E        +  where 500 = <Response [500 Internal Server Error]>.status_code
[...]
  File "/app/tests/component/test_domain_errors.py", line 66, in reasoned
    raise DependencyFailed("ollama", reason=REASON, fields=fields)
          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: DependencyError.__init__() got an unexpected keyword argument 'reason'
INFO     app.api.middleware:middleware.py:69 Request handled
=========================== short test summary info ============================
FAILED tests/component/test_domain_errors.py::test_each_domain_error_becomes_its_problem[base-503-Service Unavailable-A dependency is unavailable-opensearch]
FAILED tests/component/test_domain_errors.py::test_a_reason_and_log_fields_are_logged_redacted_and_kept_out_of_the_body
================ 2 failed, 110 passed, 552 deselected in 10.40s ================

make: *** [Makefile:71: test-component] Error 1
(exit 2)
```

A bare `DependencyError` is a `500`, and `reason` isn't accepted. The
chained-cause test passes already: the handler already prefers `__cause__`.

### The green run

`$S/out/29-make-test-unit.txt` (*trimmed* to its summary):
`509 passed, 155 deselected`, `(exit 0)`.

`$S/out/30-make-test-component.txt`

```
$ make test-component 2>&1
docker compose run --rm tools pytest -m component
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 664 items / 552 deselected / 112 selected

tests/component/test_app.py .....                                        [  4%]
tests/component/test_auth.py ..................                          [ 20%]
tests/component/test_body_limit.py .................                     [ 35%]
tests/component/test_domain_errors.py ..........                         [ 44%]
tests/component/test_errors.py ........................                  [ 66%]
tests/component/test_health.py ...........                               [ 75%]
tests/component/test_request_id.py ...........................           [100%]

===================== 112 passed, 552 deselected in 9.36s ======================
(exit 0)
```

`$S/out/31-make-check.txt` (*trimmed*: the pytest header and every file's
progress line other than the two `test_domain_errors.py` lines)

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
81 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 81 source files
docker compose run --rm tools pytest -m "unit or component" --cov
[...]
collected 664 items / 43 deselected / 621 selected
[...]
tests/component/test_domain_errors.py ..........                         [  8%]
[...]
tests/unit/test_domain_errors.py .......                                 [ 57%]
[...]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     927      0    190      0   100%

30 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 621 passed, 43 deselected in 35.10s ======================
(exit 0)
```

621 = 509 + 112; the review's 617 plus four.

`$S/out/32-make-test-integration.txt`

```
$ make test-integration 2>&1
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 664 items / 621 deselected / 43 selected

tests/integration/test_client_mapping.py ...................             [ 44%]
tests/integration/test_embedding_model.py ..                             [ 48%]
tests/integration/test_health.py .                                       [ 51%]
tests/integration/test_indices.py ..........                             [ 74%]
tests/integration/test_pipelines.py ...                                  [ 81%]
tests/integration/test_radial_search.py .                                [ 83%]
tests/integration/test_stack.py ..                                       [ 88%]
tests/integration/test_startup_check.py ..                               [ 93%]
tests/integration/test_summary_model.py ...                              [100%]

================ 43 passed, 621 deselected in 83.70s (0:01:23) =================
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
(exit 0)
```

`$S/out/33-grep-docs.txt` (findings 1, 3, 6)

```
$ grep -nE "OpenSearch (fails|can.t be reached)|Ollama (fails|can.t be reached)|reason. \(optional|Conflict. \(.409.\)|outcome is" README.md meta/research/2026-12-01-search-api-architecture.md
README.md:224:| OpenSearch fails during a request on a business endpoint (unreachable, a timeout or an error) | `503`, with a generic detail |
README.md:225:| Ollama fails during a request on a business endpoint | `503` unreachable, `504` timed out, `502` an error, with a generic detail |
README.md:370:   the list again. It stops at once if Ollama can't be reached or answers
meta/research/2026-12-01-search-api-architecture.md:869:| OpenSearch can't be reached, times out or returns an error | — | `503` |
meta/research/2026-12-01-search-api-architecture.md:870:| Ollama can't be reached / times out / returns an error | — | `503` / `504` / `502` |
meta/research/2026-12-01-search-api-architecture.md:935:through redaction. `reason` (optional text) and `fields` (an optional
meta/research/2026-12-01-search-api-architecture.md:941:reservation's `ConflictError` on `_create`, which is `Conflict` (`409`),
meta/research/2026-12-01-search-api-architecture.md:944:that needs its own path, such as a timed-out write whose outcome is
(exit 0)
```

`$S/out/34-git-status.txt` (before this section was written)

```
$ git status --porcelain
 M README.md
 M app/api/errors.py
 M app/services/errors.py
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md
 M tests/component/test_domain_errors.py
 M tests/unit/test_domain_errors.py
(exit 0)
```

`meta/validations/...` is modified by finding 2's fix, made before the run.

## Review round 2 fixes

Fixes for `meta/reviews/prs/0037-domain-errors-as-problem-details-review-2.md`
findings 1–8, 10 and 11, recorded as above, numbering on from 34.

- Finding 1: the plan has a "Changes After Review" section for both
  rounds, and its "no imports" claim, sketches (`reason`, `fields`, the
  `DependencyError` entry), `walk_packages` and README rows are corrected
  in place.
- Findings 2, 4: the handler logs `fields` as one object, `context`,
  instead of spreading it into `extra`. A key that is a `LogRecord`
  attribute no longer raises, and none can replace `request_id`, `event`
  or the line's own keys. The redaction filter walks a nested mapping by
  key (`walk` → `entry` → `field`), so `email` is still masked and
  credential names still `[REDACTED]`.
- Findings 3, 6: design 5.4 and the README describe `context`, and say
  `reason` is free text with only the pattern scrubbing, so it never holds
  a document, summary or client value.
- Finding 5: a unit test runs the same import walk on a temporary package
  whose `sub.leaf` imports `fastapi`, and expects it found (block 39 shows
  it fails with `iter_modules`).
- Finding 7: block 31's trim note is corrected.
- Finding 8: the context and chained-cause tests check the body and the
  masked email in the cause.
- Finding 10: the README's "logged once" is scoped to business endpoints.
- Finding 11: the `503` handler is bound once, `dependency_unavailable`,
  and used for `DependencyUnavailable` and `DependencyError`.

Finding 9 (an optional mutation run for the chained cause) was not done.

New tests: unit `test_the_import_check_finds_fastapi_in_a_subpackage`
(the no-HTTP test now shares its subprocess with it, through
`imports_of`); component `test_log_fields_cannot_replace_the_line_s_own_keys`
(`fields` holding `name`, `message`, `request_id`, `event`, `dependency`,
`status` and `email`). Changed: the reasoned test expects `context`, and
no `client_id` or `email` at the top level; the context and chained tests
gain `assert_problem` and the masked email. Unit 509 → 510, component
112 → 113.

### The red run

Only the two test files changed.

`$S/out/35-git-status.txt`

```
$ git status --porcelain
 M tests/component/test_domain_errors.py
 M tests/unit/test_domain_errors.py
(exit 0)
```

`$S/out/36-make-test-unit.txt` (*trimmed*: the pytest header and every
file's progress line other than `test_domain_errors.py`)

```
$ make test-unit 2>&1
docker compose run --rm tools pytest -m unit
[...]
collected 666 items / 156 deselected / 510 selected
[...]
tests/unit/test_domain_errors.py ........                                [ 48%]
[...]
===================== 510 passed, 156 deselected in 18.62s =====================
(exit 0)
```

The new recursion test passes: the walk already recursed (round 1). That
it would catch a non-recursive walk is shown by block 39.

`$S/out/37-make-test-component.txt` (*trimmed*: each failure's fixture
values, source and intermediate frames above the innermost failing line
(for the colliding test, its own `assert_problem` line, its
`test_domain_errors.py:208:` location and the `_ _ _` separator), and the
`Unhandled error` tracebacks except the outer one's first frame and the
inner one's last frame, the chained `DependencyUnavailable` line, the
`During handling of the above exception` line and the second `Traceback`
header included)

```
$ make test-component 2>&1
docker compose run --rm tools pytest -m component
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 666 items / 553 deselected / 113 selected

tests/component/test_app.py .....                                        [  4%]
tests/component/test_auth.py ..................                          [ 20%]
tests/component/test_body_limit.py .................                     [ 35%]
tests/component/test_domain_errors.py .........FF                        [ 45%]
tests/component/test_errors.py ........................                  [ 66%]
tests/component/test_health.py ...........                               [ 76%]
tests/component/test_request_id.py ...........................           [100%]

=================================== FAILURES ===================================
__ test_a_reason_and_log_fields_are_logged_redacted_and_kept_out_of_the_body ___
[...]
>       assert error["context"] == {"client_id": CLIENT_ID, "email": "j***@neviswealth.com"}
               ^^^^^^^^^^^^^^^^
E       KeyError: 'context'

tests/component/test_domain_errors.py:197: KeyError
------------------------------ Captured log call -------------------------------
ERROR    app.api.errors:errors.py:92 Dependency error
INFO     app.api.middleware:middleware.py:69 Request handled
______________ test_log_fields_cannot_replace_the_line_s_own_keys ______________
[...]
    def assert_problem(response: httpx.Response, status: int, title: str, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 503
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_domain_errors.py:92: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
[...]
  File "/usr/local/lib/python3.12/logging/__init__.py", line 1656, in makeRecord
    raise KeyError("Attempt to overwrite %r in LogRecord" % key)
KeyError: "Attempt to overwrite 'name' in LogRecord"
INFO     app.api.middleware:middleware.py:69 Request handled
=========================== short test summary info ============================
FAILED tests/component/test_domain_errors.py::test_a_reason_and_log_fields_are_logged_redacted_and_kept_out_of_the_body
FAILED tests/component/test_domain_errors.py::test_log_fields_cannot_replace_the_line_s_own_keys
================ 2 failed, 111 passed, 553 deselected in 10.02s ================

make: *** [Makefile:71: test-component] Error 1
(exit 2)
```

The colliding `fields` turn the `503` into a `500` (`name` is a
`LogRecord` attribute), and the line has no `context`. The context and
chained tests pass already, with their new body and masking checks: the
handler already met them.

`$S/out/38-make-lint.txt`

```
$ make lint 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
81 files already formatted
(exit 0)
```

`$S/out/39-mutant-iter-modules.txt`: the new recursion test, run with
`iter_modules` in place of `walk_packages` in its script (a one-off
mutation in memory; no file changed). It fails, so a revert would be
caught.

```
$ docker compose run --rm -T tools python -c "import pathlib, tempfile; import tests.unit.test_domain_errors as t; t.IMPORT_PACKAGE = t.IMPORT_PACKAGE.replace(\"walk_packages\", \"iter_modules\"); t.test_the_import_check_finds_fastapi_in_a_subpackage(pathlib.Path(tempfile.mkdtemp()))" 2>&1
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/app/tests/unit/test_domain_errors.py", line 79, in test_the_import_check_finds_fastapi_in_a_subpackage
    assert "layered.sub.leaf" in found["names"]
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError

(exit 1)
```

### The green run

`$S/out/40-make-test-unit.txt` (*trimmed* to its summary):
`510 passed, 156 deselected`, `(exit 0)`.

`$S/out/41-make-test-component.txt`

```
$ make test-component 2>&1
docker compose run --rm tools pytest -m component
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 666 items / 553 deselected / 113 selected

tests/component/test_app.py .....                                        [  4%]
tests/component/test_auth.py ..................                          [ 20%]
tests/component/test_body_limit.py .................                     [ 35%]
tests/component/test_domain_errors.py ...........                        [ 45%]
tests/component/test_errors.py ........................                  [ 66%]
tests/component/test_health.py ...........                               [ 76%]
tests/component/test_request_id.py ...........................           [100%]

===================== 113 passed, 553 deselected in 9.73s ======================
(exit 0)
```

`$S/out/42-make-check.txt`

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
81 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 81 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 666 items / 43 deselected / 623 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  3%]
tests/component/test_body_limit.py .................                     [  6%]
tests/component/test_domain_errors.py ...........                        [  8%]
tests/component/test_errors.py ........................                  [ 12%]
tests/component/test_health.py ...........                               [ 13%]
tests/component/test_request_id.py ...........................           [ 18%]
tests/unit/steps/test_cluster.py ....................................    [ 23%]
tests/unit/steps/test_embedding_model.py ........................        [ 27%]
tests/unit/steps/test_indices.py ......................                  [ 31%]
tests/unit/steps/test_order.py .                                         [ 31%]
tests/unit/steps/test_pipelines.py .................                     [ 34%]
tests/unit/steps/test_summary_model.py ................                  [ 36%]
tests/unit/test_asgi.py .......                                          [ 37%]
tests/unit/test_config.py .............................................. [ 45%]
...........................................................              [ 54%]
tests/unit/test_context.py ..                                            [ 55%]
tests/unit/test_dependencies.py .........                                [ 56%]
tests/unit/test_domain_errors.py ........                                [ 57%]
tests/unit/test_errors.py ...............                                [ 60%]
tests/unit/test_health.py ....................                           [ 63%]
tests/unit/test_indices.py .........................                     [ 67%]
tests/unit/test_logging.py ...................                           [ 70%]
tests/unit/test_main.py ..........                                       [ 72%]
tests/unit/test_middleware.py ...............                            [ 74%]
tests/unit/test_ollama.py ........                                       [ 75%]
tests/unit/test_opensearch.py ....                                       [ 76%]
tests/unit/test_pipelines.py .........                                   [ 77%]
tests/unit/test_redaction.py ........................................... [ 84%]
........................................................................ [ 96%]
...............                                                          [ 98%]
tests/unit/test_runner.py ........                                       [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     928      0    190      0   100%

30 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 623 passed, 43 deselected in 35.50s ======================
(exit 0)
```

623 = 510 + 113; round 1's 621 plus two.

`$S/out/43-make-test-integration.txt`

```
$ make test-integration 2>&1
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Started
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 666 items / 623 deselected / 43 selected

tests/integration/test_client_mapping.py ...................             [ 44%]
tests/integration/test_embedding_model.py ..                             [ 48%]
tests/integration/test_health.py .                                       [ 51%]
tests/integration/test_indices.py ..........                             [ 74%]
tests/integration/test_pipelines.py ...                                  [ 81%]
tests/integration/test_radial_search.py .                                [ 83%]
tests/integration/test_stack.py ..                                       [ 88%]
tests/integration/test_startup_check.py ..                               [ 93%]
tests/integration/test_summary_model.py ...                              [100%]

================ 43 passed, 623 deselected in 83.78s (0:01:23) =================
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_llm  Removing
 Network nevis-test_search  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_llm  Removed
 Network nevis-test_search  Removed
(exit 0)
```

`$S/out/44-grep-docs.txt` (findings 3, 6, 10)

```
$ grep -nE "context. object|one object, .context.|only gets the pattern scrubbing|only the pattern scrubbing|on a business endpoint is logged" README.md meta/research/2026-12-01-search-api-architecture.md
README.md:242:A dependency failure during a request on a business endpoint is logged
README.md:245:extra fields as one `context` object. Each `context` key is redacted by its
README.md:246:name. `reason` is free text that only gets the pattern scrubbing, so it
meta/research/2026-12-01-search-api-architecture.md:938:neither reaches the body. `fields` is logged as one object, `context`, so
meta/research/2026-12-01-search-api-architecture.md:941:only gets the pattern scrubbing, so it holds a constant description or the
(exit 0)
```

`$S/out/45-grep-services.txt` (acceptance criterion 3, unchanged)

```
$ grep -rnE "^\s*(from|import) (fastapi|starlette)" app/services
(exit 1)
```

`$S/out/46-git-status.txt` (before this section was written)

```
$ git status --porcelain
 M README.md
 M app/api/errors.py
 M meta/plans/2026-12-08-0037-domain-errors-as-problem-details.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md
 M tests/component/test_domain_errors.py
 M tests/unit/test_domain_errors.py
(exit 0)
```

`meta/plans/...` and `meta/validations/...` (finding 7's trim note) were
edited after the red run (block 35) and before the green run.

## Close-out

Review round 3 (`meta/reviews/prs/0037-domain-errors-as-problem-details-review-3.md`)
found no critical or major issue. Its findings 1–4 are fixed in the
documentation only: design 5.4 and the README say which `context` keys are
redacted by name (finding 1), block 37's trim note and the note under
block 46 are corrected (findings 2 and 4), and the plan's test descriptions
name the qualified modules and the six cases (finding 3). No code or test
changed. Numbering goes on from 46.

`$S/out/47-make-check.txt`

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
81 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 81 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 666 items / 43 deselected / 623 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  3%]
tests/component/test_body_limit.py .................                     [  6%]
tests/component/test_domain_errors.py ...........                        [  8%]
tests/component/test_errors.py ........................                  [ 12%]
tests/component/test_health.py ...........                               [ 13%]
tests/component/test_request_id.py ...........................           [ 18%]
tests/unit/steps/test_cluster.py ....................................    [ 23%]
tests/unit/steps/test_embedding_model.py ........................        [ 27%]
tests/unit/steps/test_indices.py ......................                  [ 31%]
tests/unit/steps/test_order.py .                                         [ 31%]
tests/unit/steps/test_pipelines.py .................                     [ 34%]
tests/unit/steps/test_summary_model.py ................                  [ 36%]
tests/unit/test_asgi.py .......                                          [ 37%]
tests/unit/test_config.py .............................................. [ 45%]
...........................................................              [ 54%]
tests/unit/test_context.py ..                                            [ 55%]
tests/unit/test_dependencies.py .........                                [ 56%]
tests/unit/test_domain_errors.py ........                                [ 57%]
tests/unit/test_errors.py ...............                                [ 60%]
tests/unit/test_health.py ....................                           [ 63%]
tests/unit/test_indices.py .........................                     [ 67%]
tests/unit/test_logging.py ...................                           [ 70%]
tests/unit/test_main.py ..........                                       [ 72%]
tests/unit/test_middleware.py ...............                            [ 74%]
tests/unit/test_ollama.py ........                                       [ 75%]
tests/unit/test_opensearch.py ....                                       [ 76%]
tests/unit/test_pipelines.py .........                                   [ 77%]
tests/unit/test_redaction.py ........................................... [ 84%]
........................................................................ [ 96%]
...............                                                          [ 98%]
tests/unit/test_runner.py ........                                       [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     928      0    190      0   100%

30 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 623 passed, 43 deselected in 36.59s ======================
(exit 0)
```

`$S/out/48-git-status.txt` (before this section, the PR document, the run
log entry and the ticket were written)

```
$ git status --porcelain
 M README.md
 M meta/plans/2026-12-08-0037-domain-errors-as-problem-details.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md
(exit 0)
```
