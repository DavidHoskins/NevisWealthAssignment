---
date: "2026-12-08"
type: validation
ticket: "0038"
plan: meta/plans/2026-12-08-0038-client-schemas.md
---

# 0038: Client Schemas — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis-lanes/laneA` (the lane A
worktree of an `/orchestrate` run), with `pipefail`, stderr merged into
stdout. `$ cmd` is the command, then its output, then `(exit N)` (the exit
of the whole pipeline). `make` exits 2 when its recipe fails. `$S` is the
lane's scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneA`).
Only the `tools` container was used; nothing touched `opensearch`,
`ollama` or `api`, and there is no `.env` in the worktree.

**Recording.** Each WSL command was run by a helper that writes `$ cmd`,
the merged output and `(exit N)` to its own new file,
`$S/out/NN-<name>.txt`, and refuses to overwrite one that exists
(`$S/lib.sh`). Git doesn't work inside WSL in this worktree, so the
`git status` blocks (01, 14, 25) were run on the host with read-only
`git -C F:/Nevis-lanes/laneA` and their output was written to the numbered
file unchanged. Every block below is pasted from the file named above it,
unchanged unless marked *trimmed*. A `tail -1` in a collection count is
part of the command. A rerun has a new number.

## Before (Phase 1, item 1)

`$S/out/01-git-status.txt`: nothing changed, on the ticket branch.

```
$ git -C F:/Nevis-lanes/laneA status --porcelain; git -C F:/Nevis-lanes/laneA branch --show-current
ticket/0038-client-schemas
(exit 0)
```

`$S/out/02-collect-unit.txt`, `03-collect-component.txt`,
`04-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
510/666 tests collected (156 deselected) in 6.01s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
113/666 tests collected (553 deselected) in 5.07s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/666 tests collected (623 deselected) in 4.88s
(exit 0)
```

510, 113 and 43, as the plan probed.

`$S/out/05-make-check.txt` (*trimmed*: the per-file progress lines, all
dots, cut where marked)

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

[... trimmed: per-file progress lines, all dots ...]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     928      0    190      0   100%

30 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 623 passed, 43 deselected in 35.99s ======================
(exit 0)
```

## Phase 1: the red run

Written: `tests/unit/test_client_schemas.py`, the plan's 19 tests, 73
cases. No file under `app/` changed.

`$S/out/07-make-test-unit.txt`: the new file fails to collect.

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
collected 666 items / 1 error / 156 deselected / 510 selected

==================================== ERRORS ====================================
______________ ERROR collecting tests/unit/test_client_schemas.py ______________
ImportError while importing test module '/app/tests/unit/test_client_schemas.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_client_schemas.py:7: in <module>
    from app.schemas.clients import Client, ClientCreate, email_key
E   ModuleNotFoundError: No module named 'app.schemas'
=========================== short test summary info ============================
ERROR tests/unit/test_client_schemas.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================= 156 deselected, 1 error in 6.27s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)
```

`$S/out/08-unit-continue.txt`: every other unit test passes (510). The
exit is 1 because of the collection error.

```
$ docker compose run --rm -T tools pytest -m unit --continue-on-collection-errors 2>&1 | tail -15
==================================== ERRORS ====================================
______________ ERROR collecting tests/unit/test_client_schemas.py ______________
ImportError while importing test module '/app/tests/unit/test_client_schemas.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_client_schemas.py:7: in <module>
    from app.schemas.clients import Client, ClientCreate, email_key
E   ModuleNotFoundError: No module named 'app.schemas'
=========================== short test summary info ============================
ERROR tests/unit/test_client_schemas.py
================ 510 passed, 156 deselected, 1 error in 19.86s =================

(exit 1)
```

`$S/out/09-make-lint.txt`: `ruff check` fails only on `I001`, import order
that depends on the missing module: while `app.schemas` doesn't exist,
ruff sorts it as third-party. It goes away once the module exists (block
18), with the imports unchanged. `ruff format --check` didn't run here
(`make` stops at the first failure); see block 15.

```
$ make lint 2>&1
docker compose run --rm tools ruff check
I001 [*] Import block is un-sorted or un-formatted
 --> tests/unit/test_client_schemas.py:1:1
  |
1 | / import json
2 | | import unicodedata
3 | |
4 | | import pytest
5 | | from pydantic import ValidationError
6 | |
7 | | from app.schemas.clients import Client, ClientCreate, email_key
  | |_______________________________________________________________^
8 |
9 |   VALID = {"first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com"}
  |
help: Organize imports
  |
4 | import pytest
  - from pydantic import ValidationError
  -
5 | from app.schemas.clients import Client, ClientCreate, email_key
6 + from pydantic import ValidationError
7 |
  |

Found 1 error.
[*] 1 fixable with `--fix`.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

`$S/out/10-make-typecheck.txt`: the missing module, and one real finding
in the test: `expected` in the `Client` dump test needed an annotation.

```
$ make typecheck 2>&1
docker compose run --rm tools mypy
tests/unit/test_client_schemas.py:7: error: Cannot find implementation or library stub for module named "app.schemas.clients"  [import-not-found]
tests/unit/test_client_schemas.py:7: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
tests/unit/test_client_schemas.py:234: error: Need type annotation for "expected"  [var-annotated]
Found 2 errors in 1 file (checked 82 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

After annotating `expected: dict[str, object]`,
`$S/out/11-make-typecheck.txt` fails only on the missing module:

```
$ make typecheck 2>&1
docker compose run --rm tools mypy
tests/unit/test_client_schemas.py:7: error: Cannot find implementation or library stub for module named "app.schemas.clients"  [import-not-found]
tests/unit/test_client_schemas.py:7: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
Found 1 error in 1 file (checked 82 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

`$S/out/12-ruff-format-check.txt`: two asserts fit on one line.

```
$ docker compose run --rm -T tools ruff format --check 2>&1
unformatted: File would be reformatted
   --> tests/unit/test_client_schemas.py:151:68
    |
150 |
    -     assert [(error["loc"], error["type"]) for error in errors] == [
    -         (("social_links",), "list_type")
    -     ]
151 +     assert [(error["loc"], error["type"]) for error in errors] == [(("social_links",), "list_type")]
152 |
--------------------------------------------------------------------------------
156 |
    -     assert [(error["loc"], error["type"]) for error in errors] == [
    -         (("emial",), "extra_forbidden")
    -     ]
157 +     assert [(error["loc"], error["type"]) for error in errors] == [(("emial",), "extra_forbidden")]
158 |
    |

1 file would be reformatted, 81 files already formatted

(exit 1)
```

`$S/out/13-make-test-unit.txt` repeated block 07 after the annotation
(same collection error, `(exit 2)`). After joining the two asserts,
`$S/out/15-ruff-format-check.txt`:

```
$ docker compose run --rm -T tools ruff format --check 2>&1
82 files already formatted
(exit 0)
```

`$S/out/14-git-status-app.txt`: end of Phase 1, nothing under `app/`
changed.

```
$ git -C F:/Nevis-lanes/laneA status --porcelain app/; git -C F:/Nevis-lanes/laneA status --porcelain
?? tests/unit/test_client_schemas.py
(exit 0)
```

## Phase 2: the code and the docs

Written: `app/schemas/__init__.py` (empty) and `app/schemas/clients.py`,
as the plan sketches it. Every test passed on the first run.

`$S/out/16-make-test-unit.txt` (*trimmed*: the header and every file's
progress line other than `test_client_schemas.py`)

```
$ make test-unit 2>&1
docker compose run --rm tools pytest -m unit
[...]
collected 739 items / 156 deselected / 583 selected
[...]
tests/unit/test_client_schemas.py ...................................... [ 27%]
...................................                                      [ 33%]
[...]
===================== 583 passed, 156 deselected in 18.15s =====================
(exit 0)
```

`$S/out/17-make-check.txt` passed (696 passed, 100%) before the design
changed. `$S/out/18-make-check.txt` is the final run, after the design
changes:

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
84 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 84 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 739 items / 43 deselected / 696 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  3%]
tests/component/test_body_limit.py .................                     [  5%]
tests/component/test_domain_errors.py ...........                        [  7%]
tests/component/test_errors.py ........................                  [ 10%]
tests/component/test_health.py ...........                               [ 12%]
tests/component/test_request_id.py ...........................           [ 16%]
tests/unit/steps/test_cluster.py ....................................    [ 21%]
tests/unit/steps/test_embedding_model.py ........................        [ 24%]
tests/unit/steps/test_indices.py ......................                  [ 28%]
tests/unit/steps/test_order.py .                                         [ 28%]
tests/unit/steps/test_pipelines.py .................                     [ 30%]
tests/unit/steps/test_summary_model.py ................                  [ 32%]
tests/unit/test_asgi.py .......                                          [ 33%]
tests/unit/test_client_schemas.py ...................................... [ 39%]
...................................                                      [ 44%]
tests/unit/test_config.py .............................................. [ 51%]
...........................................................              [ 59%]
tests/unit/test_context.py ..                                            [ 59%]
tests/unit/test_dependencies.py .........                                [ 61%]
tests/unit/test_domain_errors.py ........                                [ 62%]
tests/unit/test_errors.py ...............                                [ 64%]
tests/unit/test_health.py ....................                           [ 67%]
tests/unit/test_indices.py .........................                     [ 70%]
tests/unit/test_logging.py ...................                           [ 73%]
tests/unit/test_main.py ..........                                       [ 75%]
tests/unit/test_middleware.py ...............                            [ 77%]
tests/unit/test_ollama.py ........                                       [ 78%]
tests/unit/test_opensearch.py ....                                       [ 78%]
tests/unit/test_pipelines.py .........                                   [ 80%]
tests/unit/test_redaction.py ........................................... [ 86%]
........................................................................ [ 96%]
...............                                                          [ 98%]
tests/unit/test_runner.py ........                                       [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     977      0    192      0   100%

32 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 696 passed, 43 deselected in 34.38s ======================
(exit 0)
```

Both new files are covered in full: "32 files skipped due to complete
coverage", up from 30, and nothing listed as missing. 696 = 583 + 113.

`$S/out/19-collect-unit.txt`, `20-collect-component.txt`,
`21-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
583/739 tests collected (156 deselected) in 5.09s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
113/739 tests collected (626 deselected) in 5.27s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/739 tests collected (696 deselected) in 6.68s
(exit 0)
```

Unit 583 (510 + 73), component 113, integration 43, as planned.

`$S/out/22-grep-design.txt`: 3.1 and 5.2.

```
$ grep -n "email_key\|NFC" meta/research/2026-12-01-search-api-architecture.md
481:   - `first_name` and `last_name`: required, trimmed, NFC-normalised, can't
485:   - `description`: optional, trimmed, NFC-normalised, at most 2,000
509:key (step 3) is `email_key`: `email-validator`'s normalised address (domain
510:lower-cased, NFC), lower-cased, so `John.Doe@NevisWealth.COM` is stored as
520:description are NFC-normalised on write, so a decomposed accent (`e` +
522:NFC is lossless. `q` stays NFKC (4.1).
855:| `ClientCreate` (request) | `first_name` (1–100), `last_name` (1–100), `email` (a valid address, ≤254, kept as sent), `description` (≤2,000, optional), `social_links` (≤10 http(s) URLs with a host, each ≤2,048, kept as sent, optional) | Trimmed; names and description NFC; blank name → `422`, blank description → `null`; unknown fields → `422`; no error message holds a value |
(exit 0)
```

`$S/out/23-grep-email-id.txt`: 2.3 and 3.1 step 3 name the email key.

```
$ grep -n "email key\|email-validator.s check" meta/research/2026-12-01-search-api-architecture.md
411:- `_id` = the email key (3.1); the only field is `client_id` (`keyword`)
490:3. **Reserve the email:** `client-emails/_create/{email key}` with
(exit 0)
```

The second pattern missed 4.1 (the backtick before `'s`);
`$S/out/24-grep-record-id.txt` shows the 4.1 row:

```
$ grep -n "Email as a record ID" meta/research/2026-12-01-search-api-architecture.md | cut -c1-140
658:| Email as a record ID | The same, through `client-emails/_create/{email}` | `email-validator`'s check (5.2) plus URL encoding. Checked 
(exit 0)
```

`$S/out/25-git-status.txt` (before this file was written and the plan's
boxes were ticked)

```
$ git -C F:/Nevis-lanes/laneA status --porcelain
 M meta/research/2026-12-01-search-api-architecture.md
?? app/schemas/
?? tests/unit/test_client_schemas.py
(exit 0)
```

The plan's list: this validation and the ticked plan are added after it.
2.3's `_id` line ("the lowercased email") was also brought in line with the
key, beyond the plan's list of design edits.

## Simplify

`_check_link` in `app/schemas/clients.py` caught
`(ValidationError, ValueError)`. pydantic's `ValidationError` is a
`ValueError`, so it now catches `ValueError` alone, and the
`ValidationError` import is gone. Behaviour is unchanged: the
`http://nevis wealth.com` case (an `HttpUrl` `ValidationError`) still gets
the constant message.

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
84 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 84 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
TOTAL     977      0    192      0   100%

32 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 696 passed, 43 deselected in 30.47s ======================
(exit 0)
```
