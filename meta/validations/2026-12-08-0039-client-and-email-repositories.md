---
date: "2026-12-08"
type: validation
ticket: "0039"
plan: meta/plans/2026-12-08-0039-client-and-email-repositories.md
---

# 0039: Client and Email Repositories — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis-lanes/laneA` (the lane A
worktree of an `/orchestrate` run), with `pipefail`, stderr merged into
stdout. `$ cmd` is the command, then its output, then `(exit N)` (the exit
of the whole pipeline). `make` exits 2 when its recipe fails. `$S` is the
lane's scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/laneA`).
Until the integration run, only the `tools` container was used; nothing
touched `opensearch`, `ollama` or `api`, and there is no `.env` in the
worktree.

**Recording.** Each WSL command was run by a helper that writes `$ cmd`,
the merged output and `(exit N)` to its own new file,
`$S/out/NN-<name>.txt`, and refuses to overwrite one that exists
(`$S/lib.sh`). This ticket's files start at 47 (01–46 belong to earlier
tickets in this lane). Git doesn't work inside WSL in this worktree, so the
`git status` blocks (47, 52, 68) were run on the host with read-only
`git -C F:/Nevis-lanes/laneA` and their output was written to the numbered
file unchanged. Every block below is pasted from the file named above it,
unchanged unless marked *trimmed*. A `tail -1` in a collection count is
part of the command. A rerun has a new number.

## Before (Phase 1, item 1)

`$S/out/47-git-status-before.txt`: nothing changed, on the ticket branch.

```
$ git -C F:/Nevis-lanes/laneA status --porcelain
(exit 0)
$ git -C F:/Nevis-lanes/laneA branch --show-current
ticket/0039-client-and-email-repositories
(exit 0)
```

`$S/out/48-collect-unit.txt`, `49-collect-component.txt`,
`50-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
646/802 tests collected (156 deselected) in 6.00s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
113/802 tests collected (689 deselected) in 5.56s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/802 tests collected (759 deselected) in 4.76s
(exit 0)
```

646, 113 and 43, as the plan probed.

`$S/out/51-make-check.txt` (*trimmed*: the per-file progress lines, all
dots, cut where marked)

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
collected 802 items / 43 deselected / 759 selected

[... trimmed: per-file progress lines, all dots ...]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     995      0    200      0   100%

32 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 759 passed, 43 deselected in 35.07s ======================
(exit 0)
```

## Phase 1: the tests, run red

Written first: `tests/unit/loopback.py` (the loopback server, moved from
`test_opensearch.py` and taking any method), `settings_for` moved to
`tests/unit/conftest.py`, `tests/repository_scenarios.py` (8 scenarios),
`tests/unit/test_repositories.py` (52), `tests/unit/test_fake_repositories.py`
(12), additions to `tests/unit/test_domain_errors.py` (+2),
`tests/unit/test_dependencies.py` (+2), `tests/component/test_domain_errors.py`
(+1) and `tests/integration/test_repositories.py` (12).

`$S/out/52-git-status-tests.txt`: no change under `app/` and none to
`tests/fakes.py`.

```
$ git -C F:/Nevis-lanes/laneA status --porcelain
 M tests/component/test_domain_errors.py
 M tests/unit/conftest.py
 M tests/unit/test_dependencies.py
 M tests/unit/test_domain_errors.py
 M tests/unit/test_opensearch.py
?? tests/integration/test_repositories.py
?? tests/repository_scenarios.py
?? tests/unit/loopback.py
?? tests/unit/test_fake_repositories.py
?? tests/unit/test_repositories.py
(exit 0)
```

`$S/out/53-make-test-unit-red.txt` (*trimmed*: the tracebacks of the six
collection errors, cut where marked; each `E` line kept)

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
collected 774 items / 6 errors / 145 deselected / 629 selected

==================================== ERRORS ====================================
____________ ERROR collecting tests/component/test_domain_errors.py ____________
[... trimmed ...]
E   ImportError: cannot import name 'WriteOutcomeUnknown' from 'app.services.errors' (/app/app/services/errors.py)
___________ ERROR collecting tests/integration/test_repositories.py ____________
[... trimmed ...]
E   ModuleNotFoundError: No module named 'app.repositories'
_______________ ERROR collecting tests/unit/test_dependencies.py _______________
[... trimmed ...]
E   ImportError: cannot import name 'get_clients' from 'app.api.dependencies' (/app/app/api/dependencies.py)
______________ ERROR collecting tests/unit/test_domain_errors.py _______________
[... trimmed ...]
E   ImportError: cannot import name 'WriteOutcomeUnknown' from 'app.services.errors' (/app/app/services/errors.py)
____________ ERROR collecting tests/unit/test_fake_repositories.py _____________
[... trimmed ...]
E   ModuleNotFoundError: No module named 'app.repositories'
_______________ ERROR collecting tests/unit/test_repositories.py _______________
[... trimmed ...]
E   ModuleNotFoundError: No module named 'app.repositories'
=========================== short test summary info ============================
ERROR tests/component/test_domain_errors.py
ERROR tests/integration/test_repositories.py
ERROR tests/unit/test_dependencies.py
ERROR tests/unit/test_domain_errors.py
ERROR tests/unit/test_fake_repositories.py
ERROR tests/unit/test_repositories.py
!!!!!!!!!!!!!!!!!!! Interrupted: 6 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 145 deselected, 6 errors in 9.03s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)
```

pytest collects every file before applying `-m`, so each suite's run lists
the six collection errors, the other suites' files included.

`$S/out/54-unit-continue-red.txt` (*trimmed*: the progress dots and the same
six tracebacks as 53, cut where marked)

```
$ docker compose run --rm -T tools pytest -m unit --continue-on-collection-errors -q 2>&1
[... trimmed: progress dots, then the six collection errors as in 53 ...]
=========================== short test summary info ============================
ERROR tests/component/test_domain_errors.py
ERROR tests/integration/test_repositories.py
ERROR tests/unit/test_dependencies.py
ERROR tests/unit/test_domain_errors.py
ERROR tests/unit/test_fake_repositories.py
ERROR tests/unit/test_repositories.py
629 passed, 145 deselected, 6 errors in 17.23s

(exit 1)
```

Every other unit test passes: 629 = 646 − 9 (`test_dependencies.py`) − 8
(`test_domain_errors.py`), the two existing files that now import the new
names and fail to collect. `test_opensearch.py`'s 4 tests, now on the moved
helpers, pass unchanged.

`$S/out/55-make-test-component-red.txt` (*trimmed* as 53)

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
collected 774 items / 6 errors / 672 deselected / 102 selected

==================================== ERRORS ====================================
[... trimmed: the six collection errors as in 53 ...]
=========================== short test summary info ============================
ERROR tests/component/test_domain_errors.py
ERROR tests/integration/test_repositories.py
ERROR tests/unit/test_dependencies.py
ERROR tests/unit/test_domain_errors.py
ERROR tests/unit/test_fake_repositories.py
ERROR tests/unit/test_repositories.py
!!!!!!!!!!!!!!!!!!! Interrupted: 6 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 672 deselected, 6 errors in 7.28s =======================

make: *** [Makefile:71: test-component] Error 2
(exit 2)
```

`$S/out/56-component-continue-red.txt` (*trimmed* as 54)

```
$ docker compose run --rm -T tools pytest -m component --continue-on-collection-errors -q 2>&1
[... trimmed: progress dots, then the six collection errors as in 53 ...]
=========================== short test summary info ============================
ERROR tests/component/test_domain_errors.py
ERROR tests/integration/test_repositories.py
ERROR tests/unit/test_dependencies.py
ERROR tests/unit/test_domain_errors.py
ERROR tests/unit/test_fake_repositories.py
ERROR tests/unit/test_repositories.py
102 passed, 672 deselected, 6 errors in 11.04s

(exit 1)
```

`tests/component/test_domain_errors.py` fails to collect on the missing
`WriteOutcomeUnknown`; the other component tests pass: 102 = 113 − its 11.

`$S/out/57-collect-integration-red.txt` (*trimmed*: the 43 collected test
IDs, cut where marked, and the six tracebacks as in 53)

```
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1
[... trimmed: 43 test IDs, from tests/integration/test_client_mapping.py to test_summary_model.py ...]

==================================== ERRORS ====================================
[... trimmed: the six collection errors as in 53 ...]
=========================== short test summary info ============================
ERROR tests/component/test_domain_errors.py
ERROR tests/integration/test_repositories.py
ERROR tests/unit/test_dependencies.py
ERROR tests/unit/test_domain_errors.py
ERROR tests/unit/test_fake_repositories.py
ERROR tests/unit/test_repositories.py
!!!!!!!!!!!!!!!!!!! Interrupted: 6 errors during collection !!!!!!!!!!!!!!!!!!!!
43/774 tests collected (731 deselected), 6 errors in 7.89s

(exit 2)
```

The new integration file fails to collect on `No module named
'app.repositories'`; the other 43 are collected. A collection run in the
`tools` container, so no stack was used.

`$S/out/58-make-lint-red.txt` (*trimmed*: the five `I001` diffs, cut where
marked)

```
$ make lint 2>&1
docker compose run --rm tools ruff check
I001 [*] Import block is un-sorted or un-formatted
  --> tests/integration/test_repositories.py:1:1
[... trimmed ...]
I001 [*] Import block is un-sorted or un-formatted
  --> tests/repository_scenarios.py:1:1
[... trimmed ...]
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_dependencies.py:1:1
[... trimmed ...]
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_fake_repositories.py:1:1
[... trimmed ...]
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_repositories.py:1:1
[... trimmed ...]
ASYNC109 Async function definition with a `timeout` parameter
   --> tests/unit/test_repositories.py:100:52
    |
 98 | @asynccontextmanager
 99 | async def repositories(
100 |     settings_for: SettingsFor, loopback: Loopback, timeout: float = 15
    |                                                    ^^^^^^^^^^^^^^^^^^^
101 | ) -> AsyncIterator[Repositories]:
102 |     async with (
    |
help: Use `asyncio.timeout` instead

ASYNC109 Async function definition with a `timeout` parameter
   --> tests/unit/test_repositories.py:117:62
    |
116 | async def failing(
117 |     settings_for: SettingsFor, method: str, *replies: Reply, timeout: float = 15
    |                                                              ^^^^^^^^^^^^^^^^^^^
118 | ) -> tuple[pytest.ExceptionInfo[DependencyUnavailable], Loopback]:
119 |     loopback = Loopback(*replies)
    |
help: Use `asyncio.timeout` instead

Found 7 errors.
[*] 5 fixable with `--fix`.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

The five `I001`s depend on the missing package: until `app/repositories/`
exists, ruff sorts `app.repositories` as third-party (each diff moves it
next to `pytest`). The two `ASYNC109`s were real: the test helpers' `timeout`
parameter was renamed `seconds` straight after this run, before any
production code. Both are gone in 61.

`$S/out/59-make-typecheck-red.txt`

```
$ make typecheck 2>&1
docker compose run --rm tools mypy
tests/unit/test_domain_errors.py:8: error: Module "app.services.errors" has no attribute "WriteOutcomeUnknown"  [attr-defined]
tests/repository_scenarios.py:6: error: Cannot find implementation or library stub for module named "app.repositories.clients"  [import-not-found]
tests/repository_scenarios.py:7: error: Cannot find implementation or library stub for module named "app.repositories.emails"  [import-not-found]
tests/unit/test_dependencies.py:9: error: Module "app.api.dependencies" has no attribute "get_clients"  [attr-defined]
tests/unit/test_dependencies.py:9: error: Module "app.api.dependencies" has no attribute "get_email_reservations"  [attr-defined]
tests/unit/test_dependencies.py:12: error: Cannot find implementation or library stub for module named "app.repositories.clients"  [import-not-found]
tests/unit/test_dependencies.py:13: error: Cannot find implementation or library stub for module named "app.repositories.emails"  [import-not-found]
tests/component/test_domain_errors.py:10: error: Module "app.services.errors" has no attribute "WriteOutcomeUnknown"  [attr-defined]
tests/unit/test_fake_repositories.py:5: error: Cannot find implementation or library stub for module named "app.repositories.clients"  [import-not-found]
tests/unit/test_fake_repositories.py:6: error: Cannot find implementation or library stub for module named "app.repositories.emails"  [import-not-found]
tests/unit/test_fake_repositories.py:8: error: Module "tests.fakes" has no attribute "FakeClients"  [attr-defined]
tests/unit/test_fake_repositories.py:8: error: Module "tests.fakes" has no attribute "FakeEmailReservations"  [attr-defined]
tests/integration/test_repositories.py:6: error: Cannot find implementation or library stub for module named "app.repositories.clients"  [import-not-found]
tests/integration/test_repositories.py:6: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
tests/integration/test_repositories.py:7: error: Cannot find implementation or library stub for module named "app.repositories.emails"  [import-not-found]
tests/unit/test_repositories.py:15: error: Cannot find implementation or library stub for module named "app.repositories.clients"  [import-not-found]
tests/unit/test_repositories.py:16: error: Cannot find implementation or library stub for module named "app.repositories.emails"  [import-not-found]
tests/unit/test_repositories.py:18: error: Module "app.services.errors" has no attribute "WriteOutcomeUnknown"  [attr-defined]
Found 17 errors in 7 files (checked 89 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

Only the missing names.

## Phase 2: the code and the fakes

One test was added before the code and after the red run:
`test_a_missing_index_on_release_s_delete_is_unavailable` in
`tests/unit/test_repositories.py`. The plan's error-answer tests put every
error on `release`'s `GET`, so nothing tested a `DELETE` answered with an
index-level `404` (`index_not_found_exception`), which must be `503`, not
"already released". Without it that branch was untested and uncovered. The
unit count is 715, not 714.

`$S/out/60-make-format.txt`: nothing to reformat.

```
$ make format 2>&1
docker compose run --rm tools ruff format
93 files left unchanged
(exit 0)
```

`$S/out/61-make-check.txt` (*trimmed*: the progress lines of the files
this ticket doesn't touch, cut where marked)

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
93 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 93 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 884 items / 55 deselected / 829 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  2%]
tests/component/test_body_limit.py .................                     [  4%]
tests/component/test_domain_errors.py ............                       [  6%]
[... trimmed ...]
tests/unit/test_dependencies.py ...........                              [ 59%]
tests/unit/test_domain_errors.py ..........                              [ 60%]
tests/unit/test_errors.py ...............                                [ 62%]
tests/unit/test_fake_repositories.py ............                        [ 63%]
[... trimmed ...]
tests/unit/test_opensearch.py ....                                       [ 75%]
[... trimmed ...]
tests/unit/test_repositories.py ........................................ [ 97%]
.............                                                            [ 99%]
tests/unit/test_runner.py ........                                       [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1086      0    216      0   100%

36 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 829 passed, 55 deselected in 35.96s ======================
(exit 0)
```

Green on the first run after the code. Coverage is 100% and the four new
modules are among the 36 files skipped for complete coverage.

`$S/out/62-collect-unit.txt`, `63-collect-component.txt`,
`64-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
715/884 tests collected (169 deselected) in 5.27s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
114/884 tests collected (770 deselected) in 5.70s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
55/884 tests collected (829 deselected) in 5.32s
(exit 0)
```

Unit 715 (the plan's 714, plus the test above), component 114, integration
55.

### Integration run (STACK)

Run once the shared stack was free. This is the only command in this
ticket that used `opensearch` and `ollama`, on the separate `nevis-test`
project, which it tears down with `down -v`.

`$S/out/69-make-test-integration.txt` (in full)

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
 Container nevis-test-ollama-1  Creating
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Starting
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
collected 884 items / 829 deselected / 55 selected

tests/integration/test_client_mapping.py ...................             [ 34%]
tests/integration/test_embedding_model.py ..                             [ 38%]
tests/integration/test_health.py .                                       [ 40%]
tests/integration/test_indices.py ..........                             [ 58%]
tests/integration/test_pipelines.py ...                                  [ 63%]
tests/integration/test_radial_search.py .                                [ 65%]
tests/integration/test_repositories.py ............                      [ 87%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py ..                               [ 94%]
tests/integration/test_summary_model.py ...                              [100%]

================ 55 passed, 829 deselected in 87.08s (0:01:27) =================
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

All 55 integration tests pass, including the 12 in
`tests/integration/test_repositories.py`: the 8 shared scenarios on the
real repositories, the 3 key tests (`/`, `?`, `#`) and the `term` search
straight after `save`. The stack was torn down afterwards. This run
predates the simplify edits to `tests/integration/test_repositories.py`;
the run of the final file is in "Review round 1 fixes".

## Phase 3: the documentation

Design 2.3 (a bullet on `EmailReservations`), 3.1 step 5 ("release the
reservation"), 5.4 (`EmailTaken`, `WriteOutcomeUnknown`), 6.1 (the
`repositories/` line), 6.2 (the dependencies and fakes); ticket 0040's
technical note on retrying `release`.

`$S/out/65-grep-docs.txt`

```
$ grep -n "EmailTaken\|WriteOutcomeUnknown\|release" meta/research/2026-12-01-search-api-architecture.md meta/tickets/0040-create-client-endpoint.md
meta/research/2026-12-01-search-api-architecture.md:422:  `EmailTaken`. `release(key, client_id)` reads the reservation and deletes
meta/research/2026-12-01-search-api-architecture.md:424:  so a retried release can't remove a reservation another request has made
meta/research/2026-12-01-search-api-architecture.md:502:5. **If step 4 fails:** release the reservation (2.3; the compensating step) with
meta/research/2026-12-01-search-api-architecture.md:1001:`EmailTaken` and the service turns into `Conflict` (`409`), not a `503`
meta/research/2026-12-01-search-api-architecture.md:1002:(3.1, 5.6). A timed-out write (`reserve`, `save`, `release`'s delete)
meta/research/2026-12-01-search-api-architecture.md:1003:raises `WriteOutcomeUnknown`, a `DependencyUnavailable` (`503`), so a
meta/research/2026-12-01-search-api-architecture.md:1193:| **3.12** | **Chosen.** Declared and tested by every dependency. Security fixes only (no bugfix releases since April 2025; end of life October 2028) |
meta/tickets/0040-create-client-endpoint.md:93:  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (0035). Retrying `release` is safe:
(exit 0)
```

Lines 422–424 are 2.3, 502 is 3.1 step 5, 1001–1003 are 5.4, and 93 is the
0040 note. Line 1193 (6.3, "bugfix releases") is an unrelated match. The
plan's pattern can't match the new 6.2 text, which names the dependencies,
so 6.1 and 6.2 are checked by a second `grep`:

`$S/out/67-grep-docs-6x.txt`

```
$ grep -n "get_email_reservations\|clients.py, emails.py" meta/research/2026-12-01-search-api-architecture.md
1102:│   ├── repositories/           # all OpenSearch access, behind protocols: clients.py, emails.py (later documents.py); opensearch.py turns the library's errors into domain errors
1140:  context through `get_clients` and `get_email_reservations` in
(exit 0)
```

`$S/out/66-make-check.txt` (*trimmed* as 61; the rest of the file is the
same as 61 apart from the time)

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
93 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 93 source files
docker compose run --rm tools pytest -m "unit or component" --cov
[... trimmed: session header and progress lines, as in 61 ...]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1086      0    216      0   100%

36 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 829 passed, 55 deselected in 39.96s ======================
(exit 0)
```

`$S/out/68-git-status.txt`: only this ticket's files, the list of the
plan's Phase 3 item 3.

```
$ git -C F:/Nevis-lanes/laneA status --porcelain --untracked-files=all
 M app/api/dependencies.py
 M app/services/errors.py
 M meta/plans/2026-12-08-0039-client-and-email-repositories.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/tickets/0040-create-client-endpoint.md
 M tests/component/test_domain_errors.py
 M tests/fakes.py
 M tests/unit/conftest.py
 M tests/unit/test_dependencies.py
 M tests/unit/test_domain_errors.py
 M tests/unit/test_opensearch.py
?? app/repositories/__init__.py
?? app/repositories/clients.py
?? app/repositories/emails.py
?? app/repositories/opensearch.py
?? meta/validations/2026-12-08-0039-client-and-email-repositories.md
?? tests/integration/test_repositories.py
?? tests/repository_scenarios.py
?? tests/unit/loopback.py
?? tests/unit/test_fake_repositories.py
?? tests/unit/test_repositories.py
(exit 0)
```

## Simplify

A fresh agent ran the `simplify` skill on the change. These changes are to tests only:

- `tests/unit/test_repositories.py`:
  - `Loopback` kept a separate `raw_paths` list next to `seen`. The raw path is now a `Seen.raw_path` field with `compare=False`.
  - The `SLOW` reply sleeps 0.5s instead of 1s. The client timeout in these tests is 0.1s.
- `tests/unit/test_domain_errors.py`: removed the `isinstance(error, DependencyError)` check. It is redundant because the `DependencyUnavailable` check before it already implies it.
- `tests/integration/test_repositories.py`:
  - Uses the `CLIENT_EMAILS` and `CLIENTS` constants instead of the index name literals.
  - Builds its client with the existing `tests.integration.helpers.client()`.

`$S/out/70-make-format.txt`:

```
$ make format 2>&1
docker compose run --rm tools ruff format
93 files left unchanged
(exit 0)
```

`$S/out/71-make-check.txt` (*trimmed*: first and last lines; the trim
marker was `...` until review round 1)

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
93 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 93 source files
docker compose run --rm tools pytest -m "unit or component" --cov
[... trimmed: session header, progress lines and the coverage table's header ...]
TOTAL    1086      0    216      0   100%

36 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 829 passed, 55 deselected in 43.76s ======================
(exit 0)
```

`$S/out/72-collect-integration.txt`: the integration tests still collect. They were not run
here; run 69 predates the simplify edits, and the run after them is in
"Review round 1 fixes" below.

```
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
55/884 tests collected (829 deselected) in 5.37s
(exit 0)
```

## Review round 1 fixes

Fixes for `meta/reviews/prs/0039-client-and-email-repositories-review-1.md`:
findings 1–4 (major) and 6, 7, 8, 12, 13 (minor). Same recording rules as
above; files 73 onwards. Tests first: 81 is the red run, 83 the green one.

**Finding 1.** Two lines retyped in blocks 57 and 59 were replaced by
copying them from their files with `sed`: block 57's `7.88s` is `7.89s`,
and block 59's `Error 2` is `Error 1` (make's own exit is still 2). Block
71's trim marker `...` became a `[... trimmed ...]` line. Every block was
then compared with its file by a script (88, at the end of this section).

**Finding 2: how a connect failure differs from a lost connection.**
opensearch-py 3.2 wraps every aiohttp failure other than a timeout in
`ConnectionError("N/A", str(e), e)`, so `error.info` is aiohttp's exception.
Probe 73 (a refused port, an unresolvable host, a server that reads the
request and closes, and one that resets) shows that a connect failure is
an `aiohttp.ClientConnectorError` (the DNS case its subclass
`ClientConnectorDNSError`), and a lost connection is not
(`ServerDisconnectedError`, `ClientOSError`). 74 shows that aiohttp raises
the `ClientConnector*` errors only in `connector.py`, while it opens the
connection, so nothing has been sent. They can be told apart reliably, so
only a write's `ConnectionError` whose `info` is not a
`ClientConnectorError` is `WriteOutcomeUnknown`. A timeout is a
`ConnectionError` too, so it stays `WriteOutcomeUnknown` on a write.

`$S/out/73-probe-connection-errors.txt` (in full; the probe is
`$S/r3-probe.py`)

```
$ docker compose run --rm -T tools python - < "$S/r3-probe.py" 2>&1
aiohttp 3.14.5
ClientConnectorError mro ['ClientConnectorError', 'ClientOSError', 'ClientConnectionError', 'ClientError', 'OSError', 'Exception', 'BaseException', 'object']
ServerDisconnectedError mro ['ServerDisconnectedError', 'ServerConnectionError', 'ClientConnectionError', 'ClientError', 'Exception', 'BaseException', 'object']
refused ConnectionError ClientConnectorError connector "Cannot connect to host 127.0.0.1:47555 ssl:default [Connect call failed ('127.0.0.1', 47555)]"
dns ConnectionError ClientConnectorDNSError connector 'Cannot connect to host no-such-host.invalid:9200 ssl:default [Name or service not known]'
drop ConnectionError ServerDisconnectedError not-connector 'Server disconnected'
reset ConnectionError ClientOSError not-connector '[Errno 104] Connection reset by peer'
(exit 0)
```

`$S/out/74-grep-aiohttp-connector-errors.txt` (in full)

```
$ docker compose run --rm -T tools sh -c "grep -n \"raise ClientConnector\|raise client_error\|client_error(\|ClientConnectorDNSError(\" \$(python -c \"import aiohttp, os; print(os.path.dirname(aiohttp.__file__))\")/connector.py" 2>&1
1339:            raise ClientConnectorCertificateError(req.connection_key, exc) from exc
1341:            raise ClientConnectorSSLError(req.connection_key, exc) from exc
1345:            raise client_error(req.connection_key, exc) from exc
1361:            raise ClientConnectorCertificateError(req.connection_key, exc) from exc
1363:            raise ClientConnectorSSLError(req.connection_key, exc) from exc
1367:            raise client_error(req.connection_key, exc) from exc
1519:            raise ClientConnectorCertificateError(req.connection_key, exc) from exc
1521:            raise ClientConnectorSSLError(req.connection_key, exc) from exc
1525:            raise client_error(req.connection_key, exc) from exc
1540:                raise client_error(req.connection_key, OSError(msg))
1598:            raise ClientConnectorDNSError(req.connection_key, exc) from exc
1882:            raise ClientConnectorError(req.connection_key, exc) from exc
(exit 0)
```

`$S/out/75-git-status-tests.txt` was meant to hold a `git status`, but the
helper ran `true` by mistake. It holds nothing else and is not used.

```
$ true
(exit 0)
```

**Tests written first.**

- `tests/unit/test_repositories.py`:
  - `test_a_write_dropped_after_it_was_sent_is_outcome_unknown` (reserve,
    save, release's delete): the loopback reads the request and aborts the
    connection (`DROP`); expects one request each, `WriteOutcomeUnknown`,
    cause a `ConnectionError` that is not a timeout.
  - `test_a_dropped_read_is_unavailable` (exists, release's `GET`): one
    request, plain `DependencyUnavailable`.
  - The refused connection is the existing
    `test_a_refused_connection_is_unavailable` (all four calls): not
    `WriteOutcomeUnknown`, cause `ConnectionError`.
  - `test_an_unexpected_answer_is_unavailable`: an answer that isn't a dict
    for each call, and on `release` a missing `_primary_term`, a missing or
    `null` `_source`, and a missing or non-string `client_id` (findings 7, 8).
  - `test_a_404_that_is_not_json_is_unavailable` (exists, release; finding 8).
  - `test_the_key_is_sent_as_one_opaque_path_segment` also asserts no `/`
    after `/client-emails/_create/` in the raw path, so `/` is sent as
    `%2F` (finding 6).
  - The timeout tests use a 0.3 s client timeout and a `SLOW` reply of 1 s
    (were 0.1 s and 0.5 s), so the timed-out-delete case's `GET` has 0.3 s
    to answer and the `DELETE` is 0.7 s past the timeout (finding 13).
- `tests/unit/test_opensearch.py`: `test_a_dropped_connection_is_not_resent`.
- `tests/unit/test_redaction.py` (finding 3): two pattern-net cases
  (`zo%C3%AB%40b%C3%BCcher.de`, and a domain and TLD that are all escapes)
  and `test_opensearch_s_failed_request_line_masks_an_encoded_international_email`,
  which logs opensearch-py's failed-request line for that key.

**A resend found on the way.** In the first red run (76) the drop tests
failed on a `500`, not on the error type: after the connection dropped, a
second request reached the loopback, which had no reply for it
(`IndexError`). 77 shows the same with `abort()`. aiohttp's
`ClientSession` resends a `GET`, `PUT` or `DELETE` once when the
connection drops (`ClientOSError` or `ServerDisconnectedError`), and has
no public setting for it (78–80; `_retry_connection` is set `True` in the
constructor, and only aiohttp's own `test_utils` turns it off). So a
`reserve` applied before the drop would be sent again and answer `409`,
which is `EmailTaken` for the request's own reservation, and a `save`
would answer `409`, a plain `DependencyUnavailable` that 0040 compensates
by releasing the reservation: the duplicate email of finding 2 again,
without any `ConnectionError`. Design 1.3 and 0035 already say OpenSearch
requests are never retried by the client. The drop tests were reordered to
check the request count first, `test_a_dropped_connection_is_not_resent`
was added, and the fix turns the resend off (below).

`$S/out/76-make-test-unit-red.txt` (*trimmed*: the session header kept,
then only the summary)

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
collected 903 items / 169 deselected / 734 selected
[... trimmed: the failures, including the drop tests' 500s ...]
=========================== short test summary info ============================
FAILED tests/unit/test_redaction.py::test_the_pattern_net_replaces_personal_data_in_the_message[GET /k/zo%C3%AB%40b%C3%BCcher.de-GET /k/z***@b%C3%BCcher.de]
FAILED tests/unit/test_redaction.py::test_the_pattern_net_replaces_personal_data_in_the_message[GET /k/a%40%D0%BF%D1%80.%D1%80%D1%84 x-GET /k/a***@%D0%BF%D1%80.%D1%80%D1%84 x]
FAILED tests/unit/test_redaction.py::test_opensearch_s_failed_request_line_masks_an_encoded_international_email
FAILED tests/unit/test_repositories.py::test_a_write_dropped_after_it_was_sent_is_outcome_unknown[reserve]
FAILED tests/unit/test_repositories.py::test_a_write_dropped_after_it_was_sent_is_outcome_unknown[save]
FAILED tests/unit/test_repositories.py::test_a_write_dropped_after_it_was_sent_is_outcome_unknown[release]
FAILED tests/unit/test_repositories.py::test_a_dropped_read_is_unavailable[exists]
FAILED tests/unit/test_repositories.py::test_a_dropped_read_is_unavailable[release]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[reserve-not-a-dict]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[save-not-a-dict]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[exists-not-a-dict]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-not-a-dict]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-no-source]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-null-source]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-no-client-id]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-int-client-id]
=============== 16 failed, 718 passed, 169 deselected in 24.87s ================

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

`$S/out/77-drop-tests-abort.txt` (*trimmed*: the command, the first test's
captured log, and the summary)

```
$ docker compose run --rm -T tools pytest -m unit tests/unit/test_repositories.py -k dropped -q -rA 2>&1
[... trimmed ...]
ERROR    aiohttp.server:web_protocol.py:548 Error handling request from 127.0.0.1
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/web_protocol.py", line 577, in _handle_request
    resp = await request_handler(request)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/web_app.py", line 563, in _handle
    return await handler(request)
           ^^^^^^^^^^^^^^^^^^^^^^
  File "/app/tests/unit/test_repositories.py", line 101, in handle
    reply = self.replies[len(self.seen) - 1]
            ~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
IndexError: list index out of range
WARNING  opensearch:base.py:280 PUT http://127.0.0.1:37417/client-emails/_create/jane.doe%40neviswealth.com [status:500 request:0.025s]
[... trimmed: the other four tests, each with the same IndexError and a 500 ...]
=========================== short test summary info ============================
FAILED tests/unit/test_repositories.py::test_a_write_dropped_after_it_was_sent_is_outcome_unknown[reserve]
FAILED tests/unit/test_repositories.py::test_a_write_dropped_after_it_was_sent_is_outcome_unknown[save]
FAILED tests/unit/test_repositories.py::test_a_write_dropped_after_it_was_sent_is_outcome_unknown[release]
FAILED tests/unit/test_repositories.py::test_a_dropped_read_is_unavailable[exists]
FAILED tests/unit/test_repositories.py::test_a_dropped_read_is_unavailable[release]
5 failed, 64 deselected in 1.47s

(exit 1)
```

`$S/out/78-grep-aiohttp-retry.txt`, `79-aiohttp-retry-source.txt`,
`80-aiohttp-retry-knobs.txt` (in full; 80's traceback is the command's
own mistake: the `python -c` ran inside aiohttp's folder, where
`aiohttp/http.py` hides the standard library's `http`)

```
$ docker compose run --rm -T tools sh -c "cd \$(python -c \"import aiohttp, os; print(os.path.dirname(aiohttp.__file__))\") && grep -n \"retry_persistent_connection\|is_idempotent\|IDEMPOTENT\|attempt\" client.py client_reqrep.py" 2>&1
client.py:277:IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE", "PUT", "DELETE"})
client.py:739:                retry_persistent_connection = (
client.py:740:                    self._retry_connection and method in IDEMPOTENT_METHODS
client.py:852:                            req._upload_gen = tracker._attempt_started()
client.py:910:                        if not retry_persistent_connection:
client.py:912:                        retry_persistent_connection = False
client.py:1001:                                "Server attempted redirecting to a location that does not look like a URL",
client_reqrep.py:289:    read ``bytes_written``, ``attempts`` and ``upload_complete`` while the
client_reqrep.py:297:        self.attempts = 0
client_reqrep.py:302:        # Outcome of the latest attempt: finished, failed with _exc, or
client_reqrep.py:307:        # no further attempts can start after that.
client_reqrep.py:309:        # Set while the current attempt's body is being written.
client_reqrep.py:311:        # Payload bytes handed to the writer for the current attempt.
client_reqrep.py:321:        """Payload bytes of the current attempt sent to the kernel.
client_reqrep.py:343:        # A live _writer implies the sentinel pair from _attempt_writing
client_reqrep.py:359:    def _attempt_started(self) -> int:
client_reqrep.py:360:        """A new upload attempt is dispatched; returns its generation token.
client_reqrep.py:363:        aborted instead of reporting the superseded attempt's outcome.
client_reqrep.py:365:        self.attempts += 1
client_reqrep.py:372:        return self.attempts
client_reqrep.py:374:    def _attempt_writing(self, gen: int, writer: AbstractStreamWriter) -> None:
client_reqrep.py:375:        """The attempt's body write has begun; settling now defers to it."""
client_reqrep.py:376:        if gen == self.attempts:
client_reqrep.py:383:        # A stale writer of a superseded attempt (e.g. still being torn
client_reqrep.py:385:        if gen == self.attempts and self._writer is not None:
client_reqrep.py:397:    def _attempt_finished(self, gen: int) -> None:
client_reqrep.py:398:        if gen == self.attempts:
client_reqrep.py:408:    def _attempt_failed(self, gen: int, exc: BaseException | None) -> None:
client_reqrep.py:409:        """The attempt did not send the body in full.
client_reqrep.py:411:        ``exc`` is the upload error, or ``None`` when the attempt was cut
client_reqrep.py:414:        if gen == self.attempts:
client_reqrep.py:424:        """Mark the request terminal: no further attempts will start.
client_reqrep.py:426:        Settles upload_complete unless the final attempt is still writing,
client_reqrep.py:427:        in which case the attempt's own terminal event settles it.
client_reqrep.py:1575:            tracker._attempt_writing(gen, writer)
client_reqrep.py:1610:                    tracker._attempt_failed(gen, reraised_exc)
client_reqrep.py:1618:                    tracker._attempt_failed(gen, wrapped_exc)
client_reqrep.py:1623:                    tracker._attempt_finished(gen)
client_reqrep.py:1629:            # be notified. Record the attempt first: the tracker
client_reqrep.py:1632:                tracker._attempt_failed(
client_reqrep.py:1736:                # dispatched attempt is trivially complete with zero bytes.
client_reqrep.py:1737:                tracker._attempt_finished(self._upload_gen)
(exit 0)
$ docker compose run --rm -T tools sh -c "cd \$(python -c \"import aiohttp, os; print(os.path.dirname(aiohttp.__file__))\") && sed -n 730,745p client.py && echo ... && sed -n 895,920p client.py && grep -n \"_retry_connection\" client.py" 2>&1
                )
                await trace.send_request_start(
                    method, url.update_query(params), headers
                )
                traces.append(trace)

            timer = tm.timer()
            with timer:
                # https://www.rfc-editor.org/rfc/rfc9112.html#name-retrying-requests
                retry_persistent_connection = (
                    self._retry_connection and method in IDEMPOTENT_METHODS
                )
                while True:
                    url, auth_from_url = strip_auth_from_url(url)
                    if not url.raw_host:
                        # NOTE: Bail early, otherwise, causes `InvalidURL` through
...
                        )
                    else:
                        handler = _connect_and_send_request

                    try:
                        resp = await handler(req)
                    # Client connector errors should not be retried
                    except (
                        ConnectionTimeoutError,
                        ClientConnectorError,
                        ClientConnectorCertificateError,
                        ClientConnectorSSLError,
                    ):
                        raise
                    except (ClientOSError, ServerDisconnectedError):
                        if not retry_persistent_connection:
                            raise
                        retry_persistent_connection = False
                        if data is not None:
                            # Rebuilding from `data` would resend only the unread
                            # remainder of a file object; reuse the payload, which
                            # rewinds itself once the cancelled writer has settled.
                            await req.close()
                            if req._body is not None and req._body.consumed:
                                raise
                            data = req._body
321:            "_retry_connection",
503:        self._retry_connection: bool = True
740:                    self._retry_connection and method in IDEMPOTENT_METHODS
(exit 0)
$ docker compose run --rm -T tools sh -c "cd \$(python -c \"import aiohttp, os; print(os.path.dirname(aiohttp.__file__))\") && sed -n 495,510p client.py && grep -rn \"_retry_connection\" . ; python -c \"import inspect, opensearchpy._async.http_aiohttp as m; print(inspect.getsource(m.AIOHttpConnection._create_aiohttp_session))\"" 2>&1
        self._trace_configs = trace_configs or []
        for trace_config in self._trace_configs:
            trace_config.freeze()

        self._resolve_charset = fallback_charset_resolver

        self._default_proxy = proxy
        self._default_proxy_auth = proxy_auth
        self._retry_connection: bool = True
        self._middlewares = middlewares

    def __init_subclass__(cls: type["ClientSession"]) -> None:
        warnings.warn(
            f"Inheritance class {cls.__name__} from ClientSession is discouraged",
            DeprecationWarning,
            stacklevel=2,
grep: ./__pycache__/test_utils.cpython-312.pyc: binary file matches
grep: ./__pycache__/client.cpython-312.pyc: binary file matches
./client.py:321:            "_retry_connection",
./client.py:503:        self._retry_connection: bool = True
./client.py:740:                    self._retry_connection and method in IDEMPOTENT_METHODS
./test_utils.py:306:        self._session._retry_connection = False
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/opt/venv/lib/python3.12/site-packages/opensearchpy/__init__.py", line 45, in <module>
    from .client import OpenSearch
  File "/opt/venv/lib/python3.12/site-packages/opensearchpy/client/__init__.py", line 40, in <module>
    from ..transport import Transport, TransportError
  File "/opt/venv/lib/python3.12/site-packages/opensearchpy/transport.py", line 34, in <module>
    from .connection import Connection, Urllib3HttpConnection
  File "/opt/venv/lib/python3.12/site-packages/opensearchpy/connection/__init__.py", line 30, in <module>
    from .http_urllib3 import Urllib3HttpConnection, create_ssl_context
  File "/opt/venv/lib/python3.12/site-packages/opensearchpy/connection/http_urllib3.py", line 32, in <module>
    import urllib3
  File "/opt/venv/lib/python3.12/site-packages/urllib3/__init__.py", line 14, in <module>
    from . import exceptions
  File "/opt/venv/lib/python3.12/site-packages/urllib3/exceptions.py", line 7, in <module>
    from http.client import IncompleteRead as httplib_IncompleteRead
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/http.py", line 3, in <module>
    from http import HTTPStatus
ImportError: cannot import name 'HTTPStatus' from partially initialized module 'http' (most likely due to a circular import) (/opt/venv/lib/python3.12/site-packages/aiohttp/http.py)

(exit 1)
```

`$S/out/81-make-test-unit-red.txt` (*trimmed*: the session header, the
first `E` line of each drop test, and the summary)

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
collected 904 items / 169 deselected / 735 selected
[... trimmed ...]
E       AssertionError: assert 2 == 1
[... trimmed ...]
E       AssertionError: assert 2 == 1
[... trimmed ...]
E       AssertionError: assert 3 == 2
[... trimmed ...]
E       AssertionError: assert ['GET', 'GET'] == ['GET']
[... trimmed ...]
E       AssertionError: assert ['GET', 'GET'] == ['GET']
[... trimmed ...]
=========================== short test summary info ============================
FAILED tests/unit/test_opensearch.py::test_a_dropped_connection_is_not_resent
FAILED tests/unit/test_redaction.py::test_the_pattern_net_replaces_personal_data_in_the_message[GET /k/zo%C3%AB%40b%C3%BCcher.de-GET /k/z***@b%C3%BCcher.de]
FAILED tests/unit/test_redaction.py::test_the_pattern_net_replaces_personal_data_in_the_message[GET /k/a%40%D0%BF%D1%80.%D1%80%D1%84 x-GET /k/a***@%D0%BF%D1%80.%D1%80%D1%84 x]
FAILED tests/unit/test_redaction.py::test_opensearch_s_failed_request_line_masks_an_encoded_international_email
FAILED tests/unit/test_repositories.py::test_a_write_dropped_after_it_was_sent_is_outcome_unknown[reserve]
FAILED tests/unit/test_repositories.py::test_a_write_dropped_after_it_was_sent_is_outcome_unknown[save]
FAILED tests/unit/test_repositories.py::test_a_write_dropped_after_it_was_sent_is_outcome_unknown[release]
FAILED tests/unit/test_repositories.py::test_a_dropped_read_is_unavailable[exists]
FAILED tests/unit/test_repositories.py::test_a_dropped_read_is_unavailable[release]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[reserve-not-a-dict]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[save-not-a-dict]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[exists-not-a-dict]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-not-a-dict]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-no-source]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-null-source]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-no-client-id]
FAILED tests/unit/test_repositories.py::test_an_unexpected_answer_is_unavailable[release-int-client-id]
=============== 17 failed, 718 passed, 169 deselected in 23.69s ================

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

17 failures, each for the missing behaviour: the drop tests see the
resend (`2 == 1`, `3 == 2`, `['GET', 'GET']`); the not-a-dict and `_source`
cases raise `AttributeError` or return without raising; the three
redaction cases leave the escaped address unmasked. The 718 others pass,
including the refused-connection, non-JSON-`404`, `_primary_term`, `%2F`
and widened timeout tests, which pin behaviour the code already had.

**The code.**

- `app/bootstrap/opensearch.py`: `build_opensearch` uses
  `SingleAttemptConnection`, an `AIOHttpConnection` that sets the aiohttp
  session's `_retry_connection` to `False` once the session is created.
  This touches 0035's code. **The fix relies on aiohttp's private
  `_retry_connection` attribute**, so an aiohttp upgrade could rename or
  ignore it and undo the fix without any error.
  `test_a_dropped_connection_is_not_resent` in
  `tests/unit/test_opensearch.py` guards it: it fails if a dropped request
  is sent a second time. The repository drop tests fail too.
- `app/repositories/opensearch.py`: `opensearch_errors` catches
  `ConnectionError` (timeouts included) and raises `WriteOutcomeUnknown`
  on a write unless `error.info` is a `ClientConnectorError`. New
  `mapping(value)` returns a dict or calls `unexpected()`.
- `app/repositories/clients.py`, `emails.py`: every answer goes through
  `mapping`; `release` requires `_source` to be a dict with a string
  `client_id`, an `int` `_seq_no` and an `int` `_primary_term`, or it is
  `unexpected()`.
- `app/logging/redaction.py` (**this is 0026's code**; 0026 is not merged
  yet): each domain label of `EMAIL`, and the TLD, may contain `%XX`
  escapes. The local part already allowed `%`. A key such as
  `zo%C3%AB%40b%C3%BCcher.de` is masked as `z***@b%C3%BCcher.de`.

`$S/out/82-make-format.txt` (in full; the reformatted file is
`tests/unit/test_repositories.py`)

```
$ make format 2>&1
docker compose run --rm tools ruff format
1 file reformatted, 92 files left unchanged
(exit 0)
```

`$S/out/83-make-check.txt` (*trimmed*: the per-file progress lines)

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
93 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 93 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 904 items / 55 deselected / 849 selected

[... trimmed: per-file progress lines, all dots ...]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1102      0    218      0   100%

36 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 849 passed, 55 deselected in 43.86s ======================
(exit 0)
```

`$S/out/84-collect-unit.txt`, `85-collect-component.txt`,
`86-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
735/904 tests collected (169 deselected) in 6.56s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
114/904 tests collected (790 deselected) in 6.53s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
55/904 tests collected (849 deselected) in 5.77s
(exit 0)
```

Unit 735 = 715 + 20: 3 dropped writes, 2 dropped reads, 9 unexpected
answers, 2 non-JSON `404`s, 3 redaction tests and 1 in
`test_opensearch.py`. Component 114 and integration 55, unchanged.
849 = 735 + 114, as in 83.

**Documents.** Design 3.1 step 5 ("Except an unknown outcome") and 5.4
(a write whose outcome is unknown, a connection never made, and the normal
`404`s and `409`, finding 12); 6.2 (the resend turned off). Ticket 0039's
requirements: `release(key, client_id)` and its condition, and
`WriteOutcomeUnknown` (finding 4). The plan's "Logs." paragraph
(finding 3). Ticket 0040's note on a timed-out save, which now also
covers a save that lost its connection after it may have been sent; that
edit came after 87, so 89 (below) is the final `git status`.

`$S/out/87-git-status.txt` (run on the host with read-only `git -C`, as
47)

```
$ git -C F:/Nevis-lanes/laneA status --porcelain --untracked-files=all
 M app/bootstrap/opensearch.py
 M app/logging/redaction.py
 M app/repositories/clients.py
 M app/repositories/emails.py
 M app/repositories/opensearch.py
 M meta/plans/2026-12-08-0039-client-and-email-repositories.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/tickets/0039-client-and-email-repositories.md
 M meta/validations/2026-12-08-0039-client-and-email-repositories.md
 M tests/unit/test_opensearch.py
 M tests/unit/test_redaction.py
 M tests/unit/test_repositories.py
(exit 0)
```

**Every block against its file (finding 1).** `$S/compare_blocks.py` reads
the validation, takes the `NN-name.txt` files named in the prose before
each block, and compares the block with them. A block without a trim line
must equal the files exactly. A block with trim lines (`[... trimmed`, or
a bare `...`) is split at them, and each part must appear as consecutive
lines of the files, in order, the first at the start and the last at the
end. It ran first on the record as committed
(`git -C F:/Nevis-lanes/laneA show HEAD:...`, saved as
`$S/validation-at-HEAD.md`), where it finds the two lines of finding 1 and
nothing else, then on the corrected record. The `...` line in file 79 is
the command's own `echo ...`, so 78–80 count as "trimmed" but are in full.
Every block matches; no other mismatch was found.

`$S/out/88-compare-blocks.txt` (in full)

```
$ docker compose run --rm -T -v "$S:/s:ro" tools python /s/compare_blocks.py /s/validation-at-HEAD.md /s/out 2>&1 && echo --- && docker compose run --rm -T -v "$S:/s:ro" tools python /s/compare_blocks.py meta/validations/2026-12-08-0039-client-and-email-repositories.md /s/out 2>&1
[47] OK (exact)
[48, 49, 50] OK (exact)
[51] OK (trimmed, 29 lines matched in 2 segments)
[52] OK (exact)
[53] OK (trimmed, 36 lines matched in 7 segments)
[54] OK (trimmed, 11 lines matched in 2 segments)
[55] OK (trimmed, 24 lines matched in 2 segments)
[56] OK (trimmed, 11 lines matched in 2 segments)
[57] MISMATCH in segment 3, line 9: '43/774 tests collected (731 deselected), 6 errors in 7.88s'
[58] OK (trimmed, 40 lines matched in 6 segments)
[59] MISMATCH at block line 23: 'make: *** [Makefile:65: typecheck] Error 2' != file 'make: *** [Makefile:65: typecheck] Error 1'
[60] OK (exact)
[61] OK (trimmed, 41 lines matched in 4 segments)
[62, 63, 64] OK (exact)
[69] OK (exact)
[65] OK (exact)
[67] OK (exact)
[66] OK (trimmed, 19 lines matched in 2 segments)
[68] OK (exact)
[70] OK (exact)
[71] OK (trimmed, 14 lines matched in 2 segments)
[72] OK (exact)
---
[47] OK (exact)
[48, 49, 50] OK (exact)
[51] OK (trimmed, 29 lines matched in 2 segments)
[52] OK (exact)
[53] OK (trimmed, 36 lines matched in 7 segments)
[54] OK (trimmed, 11 lines matched in 2 segments)
[55] OK (trimmed, 24 lines matched in 2 segments)
[56] OK (trimmed, 11 lines matched in 2 segments)
[57] OK (trimmed, 14 lines matched in 3 segments)
[58] OK (trimmed, 40 lines matched in 6 segments)
[59] OK (exact)
[60] OK (exact)
[61] OK (trimmed, 41 lines matched in 4 segments)
[62, 63, 64] OK (exact)
[69] OK (exact)
[65] OK (exact)
[67] OK (exact)
[66] OK (trimmed, 19 lines matched in 2 segments)
[68] OK (exact)
[70] OK (exact)
[71] OK (trimmed, 14 lines matched in 2 segments)
[72] OK (exact)
[73] OK (exact)
[74] OK (exact)
[75] OK (exact)
[76] OK (trimmed, 31 lines matched in 2 segments)
[77] OK (trimmed, 23 lines matched in 3 segments)
[78, 79, 80] OK (trimmed, 135 lines matched in 2 segments)
[81] OK (trimmed, 37 lines matched in 7 segments)
[82] OK (exact)
[83] OK (trimmed, 28 lines matched in 2 segments)
[84, 85, 86] OK (exact)
[87] OK (exact)
(exit 0)
```

`$S/out/89-git-status.txt` (run on the host with read-only `git -C`, as 47): the final list, with ticket 0040 added since 87.

```
$ git -C F:/Nevis-lanes/laneA status --porcelain --untracked-files=all
 M app/bootstrap/opensearch.py
 M app/logging/redaction.py
 M app/repositories/clients.py
 M app/repositories/emails.py
 M app/repositories/opensearch.py
 M meta/plans/2026-12-08-0039-client-and-email-repositories.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/tickets/0039-client-and-email-repositories.md
 M meta/tickets/0040-create-client-endpoint.md
 M meta/validations/2026-12-08-0039-client-and-email-repositories.md
 M tests/unit/test_opensearch.py
 M tests/unit/test_redaction.py
 M tests/unit/test_repositories.py
(exit 0)
```

### Integration run, review round 1 (STACK)

The run of the final files, including the simplify edits to
`tests/integration/test_repositories.py` (finding 5) and the round 1 code.
This is the only command in this round that used `opensearch` and `ollama`,
on the separate `nevis-test` project, which it tears down with `down -v`.

`$S/out/90-make-test-integration.txt` (in full)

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
collected 904 items / 849 deselected / 55 selected

tests/integration/test_client_mapping.py ...................             [ 34%]
tests/integration/test_embedding_model.py ..                             [ 38%]
tests/integration/test_health.py .                                       [ 40%]
tests/integration/test_indices.py ..........                             [ 58%]
tests/integration/test_pipelines.py ...                                  [ 63%]
tests/integration/test_radial_search.py .                                [ 65%]
tests/integration/test_repositories.py ............                      [ 87%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py ..                               [ 94%]
tests/integration/test_summary_model.py ...                              [100%]

================ 55 passed, 849 deselected in 86.80s (0:01:26) =================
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

All 55 integration tests pass, including the 12 in
`tests/integration/test_repositories.py`. The stack was torn down
afterwards.

Every block, this one included, compared again with its file:

`$S/out/91-compare-blocks.txt` (in full)

```
$ docker compose run --rm -T -v "$S:/s:ro" tools python /s/compare_blocks.py meta/validations/2026-12-08-0039-client-and-email-repositories.md /s/out 2>&1
[47] OK (exact)
[48, 49, 50] OK (exact)
[51] OK (trimmed, 29 lines matched in 2 segments)
[52] OK (exact)
[53] OK (trimmed, 36 lines matched in 7 segments)
[54] OK (trimmed, 11 lines matched in 2 segments)
[55] OK (trimmed, 24 lines matched in 2 segments)
[56] OK (trimmed, 11 lines matched in 2 segments)
[57] OK (trimmed, 14 lines matched in 3 segments)
[58] OK (trimmed, 40 lines matched in 6 segments)
[59] OK (exact)
[60] OK (exact)
[61] OK (trimmed, 41 lines matched in 4 segments)
[62, 63, 64] OK (exact)
[69] OK (exact)
[65] OK (exact)
[67] OK (exact)
[66] OK (trimmed, 19 lines matched in 2 segments)
[68] OK (exact)
[70] OK (exact)
[71] OK (trimmed, 14 lines matched in 2 segments)
[72] OK (exact)
[73] OK (exact)
[74] OK (exact)
[75] OK (exact)
[76] OK (trimmed, 31 lines matched in 2 segments)
[77] OK (trimmed, 23 lines matched in 3 segments)
[78, 79, 80] OK (trimmed, 135 lines matched in 2 segments)
[81] OK (trimmed, 37 lines matched in 7 segments)
[82] OK (exact)
[83] OK (trimmed, 28 lines matched in 2 segments)
[84, 85, 86] OK (exact)
[87] OK (exact)
[88] OK (exact)
[89] OK (exact)
[90] OK (exact)
(exit 0)
```

## Review round 2 fixes

Finding 1 (major): `%40` as a domain character made `EMAIL` cubic.
A timing test went in first and ran red on the old pattern (71 s for
`"a%40" * 1000`). `DOMAIN_CHAR` and `TLD_CHAR` then excluded `%40`
(`%(?!40)[0-9A-Fa-f]{2}`), and `make check` passed. The repeats were
not bounded: a bounded local part would leave the prefix of a long
percent-encoded local part unmasked. Finding 2 (major) is a document
edit to design 6.5, with 3.1 and 5.4 (finding 3).

`$S/out/92-make-test-unit-red.txt` (trimmed: progress lines)

```
$ make test-unit 2>&1
docker compose run --rm tools pytest -m unit
collected 905 items / 169 deselected / 736 selected
=================================== FAILURES ===================================
___________ test_a_long_run_of_encoded_at_signs_is_scrubbed_quickly ____________

    def test_a_long_run_of_encoded_at_signs_is_scrubbed_quickly() -> None:
        text = "a%40" * 1000
        start = clock.perf_counter()
    
        scrub(text)
    
>       assert clock.perf_counter() - start < 0.5
E       assert (495.894607605 - 424.409517666) < 0.5
E        +  where 495.894607605 = <built-in function perf_counter>()
E        +    where <built-in function perf_counter> = clock.perf_counter

tests/unit/test_redaction.py:551: AssertionError
=========================== short test summary info ============================
FAILED tests/unit/test_redaction.py::test_a_long_run_of_encoded_at_signs_is_scrubbed_quickly
=========== 1 failed, 735 passed, 169 deselected in 96.41s (0:01:36) ===========

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

`$S/out/94-make-check.txt` (trimmed: progress lines)

```
$ make check 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
93 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 93 source files
docker compose run --rm tools pytest -m "unit or component" --cov
collected 905 items / 55 deselected / 850 selected
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1102      0    218      0   100%

36 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 850 passed, 55 deselected in 36.99s ======================
(exit 0)
```
