---
date: "2026-12-07"
type: validation
ticket: "0029"
plan: meta/plans/2026-12-07-0029-api-key-authentication.md
---

# 0029: API Key Authentication — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call, with stderr
merged into stdout. `make` exits 2 whenever its recipe fails. `$ cmd` is the
command, then its output, then `(exit N)` (the exit of the whole pipeline).
`grep -c` exits 1 when it counts 0. `wait_api` is the 0025 helper (0025
plan, Phase 3), shown inline where it is used. `$SAVED` stands for the copy
of `.env` in the session scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s29/env.phase3`);
the script restored `.env` from it on exit if they differed. No command
prints a key: `.env` is only checked with `grep -c`, `wc -l` and `cmp`.

## Phase 1: Failing tests

The tests (`tests/conftest.py`'s `environment` fixture and `TEST_API_KEY`,
the fixture's users, `tests/unit/test_config.py`, `tests/unit/test_asgi.py`,
`tests/unit/test_redaction.py`, the new `tests/unit/test_dependencies.py`
and `tests/component/test_auth.py`, and `tests/component/test_app.py`) were
written before any change under `app/`.

### Red run

```
$ make format 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started'
docker compose run --rm tools ruff format
51 files left unchanged
(exit 0)

$ git status --porcelain app/; echo '(status end)'
(status end)
(exit 0)

$ make lint 2>&1 | grep -E '^[A-Z]+[0-9]+|-->|Found|Error|would|reformat|passed'
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_dependencies.py:1:1
Found 1 error.
make: *** [Makefile:58: lint] Error 1
(exit 2)

$ make typecheck 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started'
docker compose run --rm tools mypy
tests/unit/test_dependencies.py:7: error: Cannot find implementation or library stub for module named "app.api.dependencies"  [import-not-found]
tests/unit/test_dependencies.py:7: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
tests/component/test_auth.py:45: error: Unexpected keyword argument "routers" for "create_app"  [call-arg]
tests/component/test_auth.py:45: note: "create_app" defined in "app.main"
tests/component/test_auth.py:111: error: Argument "headers" to "get" of "AsyncClient" has incompatible type "dict[str, bytes]"; expected "Headers | Mapping[str, str] | Mapping[bytes, bytes] | Sequence[tuple[str, str]] | Sequence[tuple[bytes, bytes]] | None"  [arg-type]
tests/unit/test_config.py:228: error: "Settings" has no attribute "api_keys"  [attr-defined]
tests/unit/test_config.py:245: error: "Settings" has no attribute "api_keys"  [attr-defined]
Found 5 errors in 3 files (checked 51 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)

$ make test-unit 2>&1 | tail -8
    from app.api import dependencies
E   ImportError: cannot import name 'dependencies' from 'app.api' (/app/app/api/__init__.py)
=========================== short test summary info ============================
ERROR tests/unit/test_dependencies.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================= 114 deselected, 1 error in 5.01s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)

$ make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/unit/test_dependencies.py
FAILED tests/unit/test_asgi.py::test_module_stops_without_api_keys - Failed: ...
FAILED tests/unit/test_config.py::test_defaults_follow_the_design - Assertion...
FAILED tests/unit/test_config.py::test_api_keys_are_required - Failed: DID NO...
FAILED tests/unit/test_config.py::test_api_keys_are_read_as_trimmed_comma_separated_keys
FAILED tests/unit/test_config.py::test_rejects_invalid_api_keys[] - Failed: D...
FAILED tests/unit/test_config.py::test_rejects_invalid_api_keys[ ] - Failed: ...
FAILED tests/unit/test_config.py::test_rejects_invalid_api_keys[key-1,,key-2]
FAILED tests/unit/test_config.py::test_rejects_invalid_api_keys[key-1,] - Fai...
FAILED tests/unit/test_config.py::test_rejects_invalid_api_keys[k\xe9y-1] - F...
FAILED tests/unit/test_config.py::test_rejects_invalid_api_keys[two words] - ...
FAILED tests/unit/test_config.py::test_the_api_keys_are_never_shown - Attribu...
FAILED tests/unit/test_config.py::test_a_settings_error_names_the_variable_but_not_the_value[API_KEYS-marker-7f3a,]
FAILED tests/unit/test_config.py::test_a_settings_error_names_the_variable_but_not_the_value[API_KEYS-marker-7f3a x]
FAILED tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default
FAILED tests/unit/test_redaction.py::test_the_configured_api_keys_never_reach_a_log_line
=========== 15 failed, 418 passed, 114 deselected, 1 error in 13.53s ===========
(exit 2)

$ make test-component TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/unit/test_dependencies.py
ERROR tests/component/test_auth.py::test_a_missing_empty_or_wrong_key_returns_401[missing]
ERROR tests/component/test_auth.py::test_a_missing_empty_or_wrong_key_returns_401[empty]
ERROR tests/component/test_auth.py::test_a_missing_empty_or_wrong_key_returns_401[wrong]
ERROR tests/component/test_auth.py::test_a_missing_empty_or_wrong_key_returns_401[longer]
ERROR tests/component/test_auth.py::test_a_missing_empty_or_wrong_key_returns_401[shorter]
ERROR tests/component/test_auth.py::test_a_missing_empty_or_wrong_key_returns_401[upper-cased]
ERROR tests/component/test_auth.py::test_either_configured_key_returns_200[first]
ERROR tests/component/test_auth.py::test_either_configured_key_returns_200[second]
ERROR tests/component/test_auth.py::test_either_configured_key_returns_200[lower-case-name]
ERROR tests/component/test_auth.py::test_the_key_is_read_only_from_x_api_key
ERROR tests/component/test_auth.py::test_a_non_ascii_key_returns_401 - TypeEr...
ERROR tests/component/test_auth.py::test_open_routes_need_no_key[/docs] - Typ...
ERROR tests/component/test_auth.py::test_open_routes_need_no_key[/openapi.json]
ERROR tests/component/test_auth.py::test_open_routes_need_no_key[/test/open]
ERROR tests/component/test_auth.py::test_without_a_key_validation_waits_for_the_key
ERROR tests/component/test_auth.py::test_malformed_json_without_a_key_returns_400
ERROR tests/component/test_auth.py::test_the_openapi_schema_declares_the_api_key_scheme
ERROR tests/component/test_auth.py::test_the_key_never_appears_in_log_output
================ 55 passed, 474 deselected, 19 errors in 8.36s =================
(exit 2)

$ docker compose run --rm -T tools pytest -m component tests/component/test_app.py -v 2>&1 | grep -E 'PASSED|FAILED|ERROR|passed|failed'
tests/component/test_app.py::test_openapi_document_is_served PASSED      [ 25%]
tests/component/test_app.py::test_swagger_ui_is_served PASSED            [ 50%]
tests/component/test_app.py::test_unknown_path_returns_404 PASSED        [ 75%]
tests/component/test_app.py::test_the_app_has_no_business_routes_yet PASSED [100%]
============================== 4 passed in 0.42s ===============================
(exit 0)
```

The first `make typecheck` had one error in a test, not in the code
(`test_auth.py:111`: the raw-bytes header was passed in a `dict[str,
bytes]`). The header name was made bytes too, and typecheck was run again,
still before any change under `app/`:

```
$ git status --porcelain app/; echo '(status end)'
(status end)
(exit 0)

$ make lint 2>&1 | grep -E '^[A-Z]+[0-9]+|-->|Found|Error|would|reformat|passed'
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_dependencies.py:1:1
Found 1 error.
make: *** [Makefile:58: lint] Error 1
(exit 2)

$ make typecheck 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started'
docker compose run --rm tools mypy
tests/unit/test_config.py:228: error: "Settings" has no attribute "api_keys"  [attr-defined]
tests/unit/test_config.py:245: error: "Settings" has no attribute "api_keys"  [attr-defined]
tests/unit/test_dependencies.py:7: error: Cannot find implementation or library stub for module named "app.api.dependencies"  [import-not-found]
tests/unit/test_dependencies.py:7: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
tests/component/test_auth.py:45: error: Unexpected keyword argument "routers" for "create_app"  [call-arg]
tests/component/test_auth.py:45: note: "create_app" defined in "app.main"
Found 4 errors in 3 files (checked 51 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)

$ make test-component TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed' | grep -v 'test_auth.py::'
ERROR tests/unit/test_dependencies.py
================ 55 passed, 474 deselected, 19 errors in 7.77s =================
(exit 2)
```

### Against the plan

- **Lint, typecheck, `make test-unit`:** as planned.
- **Unit tests with `--continue-on-collection-errors`:** as planned. The
  failures include `test_defaults_follow_the_design`, because `DEFAULTS`
  now has `api_keys`. It is one of the "changed tests in `test_config.py`".
- **Component tests run the same way:** as planned, with one addition.
  `ERROR tests/unit/test_dependencies.py` is listed too, because pytest
  collects every module before it filters by `-m component`. The 18
  `test_auth.py` errors are the 18 tests in the module, and
  `test_the_app_has_no_business_routes_yet` passes.

Later, in Phase 2, two more fixes were made to the tests. Neither changes
what is tested:

- mypy flagged `assert await require_api_key(...) is None` (a function that
  returns `None`). It became a bare `await`.
- It also flagged `dependencies.hmac` (not exported). The patch target
  became the string `"app.api.dependencies.hmac.compare_digest"`.

One test was added after the code: `test_api_keys_can_be_passed_directly`.
It covers the non-string branch of the `API_KEYS` parser, which coverage
showed was missed (99.78%, `app/config.py` line 58).

## Phase 2: Implementation

```
$ make format 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started'
docker compose run --rm tools ruff format
1 file reformatted, 51 files left unchanged
(exit 0)

$ make check 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started' | tail -40
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
52 files already formatted
docker compose run --rm tools mypy
tests/unit/test_dependencies.py:21: error: Function does not return a value (it only ever returns None)  [func-returns-value]
tests/unit/test_dependencies.py:48: error: Module "app.api.dependencies" does not explicitly export attribute "hmac"  [attr-defined]
Found 2 errors in 1 file (checked 52 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

After the two test fixes above:

```
$ make check 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started' | tail -25
tests/unit/test_dependencies.py .........                                [ 55%]
tests/unit/test_errors.py .............                                  [ 57%]
tests/unit/test_indices.py .........................                     [ 62%]
tests/unit/test_logging.py ...................                           [ 66%]
tests/unit/test_main.py .......                                          [ 67%]
tests/unit/test_middleware.py ....                                       [ 68%]
tests/unit/test_ollama.py ........                                       [ 69%]
tests/unit/test_pipelines.py .........                                   [ 71%]
tests/unit/test_redaction.py ........................................... [ 80%]
........................................................................ [ 93%]
...............                                                          [ 96%]
tests/unit/test_summary_model.py ................                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name            Stmts   Miss Branch BrPart  Cover   Missing
-----------------------------------------------------------
app/config.py      72      1     20      1    98%   58
-----------------------------------------------------------
TOTAL             751      1    176      1    99%

16 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 99.78%
===================== 515 passed, 41 deselected in 25.31s ======================
(exit 0)
```

After `test_api_keys_can_be_passed_directly` was added:

```
$ make check 2>&1 | grep -E 'All checks passed|already formatted|Success|error|Cover|TOTAL|app/|coverage|passed|failed'
All checks passed!
52 files already formatted
Success: no issues found in 52 source files
tests/component/test_errors.py ........................                  [  8%]
tests/unit/test_errors.py .............                                  [ 57%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________
Name    Stmts   Miss Branch BrPart  Cover   Missing
TOTAL     751      0    176      0   100%
17 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 516 passed, 41 deselected in 23.40s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|error' | tail -15
================ 41 passed, 516 deselected in 87.01s (0:01:27) =================
(exit 0)
```

## Phase 3: Command checks

The same script was run before (Phase 1, no change under `app/`, the
`Makefile` or the compose files) and after (Phase 2 done).

### Before

```
(.env saved to scratchpad)
## Command 1
$ rm .env; test -f .env; echo "env present: $?"
env present: 1
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api() { for i in $(seq 90); do docker compose logs api 2>&1 | grep -qE "Startup check passed|Application startup failed" && return 0; sleep 2; done; return 1; }; wait_api; echo wait_api=$?
wait_api=0
(exit 0)

$ test -f .env && grep -cE '^API_KEYS=[0-9a-f]{64}$' .env
(exit 1)

$ test -f .env && wc -l < .env
(exit 1)

$ docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
1
(exit 0)

$ cp -p "$SAVED" .env && cmp .env "$SAVED"
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ wait_api() { ... }; wait_api; echo wait_api=$?; docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
wait_api=0
1
(exit 0)

## Command 2
$ timeout 60 docker run --rm nevis-search-api:runtime 2>&1 | tail -5
{"request_id": null, "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/_cluster/health [status:N/A request:0.015s]", "exception": "Traceback (most recent call last):\n ... ClientConnectorDNSError: Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname]", "timestamp": "2026-12-07T23:34:52.332873+00:00"}
{"request_id": null, "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/_cluster/health [status:N/A request:0.016s]", "exception": "Traceback (most recent call last):\n ... ClientConnectorDNSError: Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname]", "timestamp": "2026-12-07T23:34:52.354036+00:00"}
{"request_id": null, "level": "WARNING", "logger": "app.bootstrap.checks", "event": "OpenSearch not ready (attempt 27, ConnectionError(Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname]) caused by: ClientConnectorDNSError(Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname])); retrying in 5.0 s", "timestamp": "2026-12-07T23:34:52.359165+00:00"}
{"request_id": null, "level": "ERROR", "logger": "uvicorn.error", "event": "Traceback (most recent call last):\n ... app.bootstrap.checks.StartupCheckError: OpenSearch did not report yellow or green within 120.0 s (27 attempts, last: ConnectionError(...))\n", "timestamp": "2026-12-07T23:34:52.764135+00:00"}
{"request_id": null, "level": "ERROR", "logger": "uvicorn.error", "event": "Application startup failed. Exiting.", "timestamp": "2026-12-07T23:34:52.765783+00:00"}
(exit 124)

$ timeout 60 docker run --rm -e 'API_KEYS=marker-7f3a,' nevis-search-api:runtime 2>&1 | grep -c marker-7f3a
0
(exit 1)

$ timeout 60 docker run --rm -e 'API_KEYS=marker-7f3a,' nevis-search-api:runtime 2>&1 | grep -E 'api_keys|validation error'
(exit 1)

## Command 3
$ for p in /docs /openapi.json; do curl -s -o /dev/null -w "$p %{http_code}\n" http://127.0.0.1:8000$p; done
/docs 200
/openapi.json 200
(exit 0)

$ curl -s http://127.0.0.1:8000/openapi.json | grep -c securitySchemes
0
(exit 1)

## Command 4
$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml config tools | grep -c 'API_KEYS'
0
(exit 1)

## Command 5
$ make help | grep 'make up'
make up                Build the api image and start the stack, waiting until opensearch and ollama are healthy
(exit 0)

$ cmp .env "$SAVED" && echo '.env identical'
.env identical
(exit 0)
```

In command 2, the five JSON lines are each several kilobytes of traceback.
They are shortened here at `...`; nothing else is changed. The runtime image
didn't fail on settings: it retried OpenSearch and failed its startup check
(the 120 s in the message is the configured limit), and `timeout` exited
124.

### After

```
(.env saved to scratchpad)
## Command 1
$ rm .env; test -f .env; echo "env present: $?"
env present: 1
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ wait_api() { ... }; wait_api; echo wait_api=$?
wait_api=0
(exit 0)

$ test -f .env && grep -cE '^API_KEYS=[0-9a-f]{64}$' .env
1
(exit 0)

$ test -f .env && wc -l < .env
13
(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
1
(exit 0)

$ cp -p "$SAVED" .env && cmp .env "$SAVED"
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ wait_api() { ... }; wait_api; echo wait_api=$?; docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
wait_api=0
1
(exit 0)

## Command 2
$ timeout 60 docker run --rm nevis-search-api:runtime 2>&1 | tail -5
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
api_keys
  Field required [type=missing]
    For further information visit https://errors.pydantic.dev/2.14/v/missing
(exit 1)

$ timeout 60 docker run --rm -e 'API_KEYS=marker-7f3a,' nevis-search-api:runtime 2>&1 | grep -c marker-7f3a
0
(exit 1)

$ timeout 60 docker run --rm -e 'API_KEYS=marker-7f3a,' nevis-search-api:runtime 2>&1 | grep -E 'api_keys|validation error'
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
api_keys
(exit 1)

## Command 3
$ for p in /docs /openapi.json; do curl -s -o /dev/null -w "$p %{http_code}\n" http://127.0.0.1:8000$p; done
/docs 200
/openapi.json 200
(exit 0)

$ curl -s http://127.0.0.1:8000/openapi.json | grep -c securitySchemes
0
(exit 1)

## Command 4
$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml config tools | grep -c 'API_KEYS'
1
(exit 0)

## Command 5
$ make help | grep 'make up'
make up                Create .env if missing, build the api image and start the stack, waiting until opensearch and ollama are healthy
(exit 0)

$ cmp .env "$SAVED" && echo '.env identical'
.env identical
(exit 0)
```

- **Command 1:** `.env` is created with one 64-hex key. It has 13 lines,
  as `.env.example` does. The api passes its startup check. The user's
  `.env` was then put back (`cmp` exits 0), and the stack started with it.
- **Command 2:** the image now exits at once, with exit 1 from `docker
  run` under `pipefail`, naming `api_keys` (`Field required`). With
  `API_KEYS=marker-7f3a,` the output names `api_keys` and never shows the
  marker. The last command exits 1 because `docker run` fails; `grep`
  found its lines.
- **Command 3:** both open routes give `200` without a key, and there is
  still no `securitySchemes`, since there is no business route yet.
- **Command 4:** `0` before, `1` after.
- **Command 5:** the new `up` help line.

The user's `.env` was checked on the Windows host after each run as well
(`cmp` with the copy taken before any change: identical).

## Simplify

The two-key test tuple `("key-one-7f3a", "key-two-7f3a")` was written out
in `tests/component/test_auth.py`, `tests/unit/test_dependencies.py` and
`tests/unit/test_redaction.py`. It is now `TEST_API_KEYS` in
`tests/conftest.py`, next to `TEST_API_KEY`, and the three files import it.
No test or production code changed otherwise.

```
$ MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash check.sh   # cd to the repo; make check; echo "(exit $?)"
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
52 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 52 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 557 items / 41 deselected / 516 selected

tests/component/test_app.py ....                                         [  0%]
tests/component/test_auth.py ..................                          [  4%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_request_id.py ...........................           [ 14%]
tests/unit/test_asgi.py .......                                          [ 15%]
tests/unit/test_checks.py .............................................. [ 24%]
...............................................................          [ 36%]
tests/unit/test_config.py .............................................. [ 45%]
.........................................                                [ 53%]
tests/unit/test_dependencies.py .........                                [ 55%]
tests/unit/test_errors.py .............                                  [ 57%]
tests/unit/test_indices.py .........................                     [ 62%]
tests/unit/test_logging.py ...................                           [ 66%]
tests/unit/test_main.py .......                                          [ 67%]
tests/unit/test_middleware.py ....                                       [ 68%]
tests/unit/test_ollama.py ........                                       [ 69%]
tests/unit/test_pipelines.py .........                                   [ 71%]
tests/unit/test_redaction.py ........................................... [ 80%]
........................................................................ [ 93%]
...............                                                          [ 96%]
tests/unit/test_summary_model.py ................                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     751      0    176      0   100%

17 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 516 passed, 41 deselected in 24.57s ======================
(exit 0)
```

## Close-out

After the documentation fixes from review round 1 (README, design 5.3 and
8.4; no code changed):

```
$ make check 2>&1 | grep -vE "^ Container|Creating|Created|Starting|Started"
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
52 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 52 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 557 items / 41 deselected / 516 selected

tests/component/test_app.py ....                                         [  0%]
tests/component/test_auth.py ..................                          [  4%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_request_id.py ...........................           [ 14%]
tests/unit/test_asgi.py .......                                          [ 15%]
tests/unit/test_checks.py .............................................. [ 24%]
...............................................................          [ 36%]
tests/unit/test_config.py .............................................. [ 45%]
.........................................                                [ 53%]
tests/unit/test_dependencies.py .........                                [ 55%]
tests/unit/test_errors.py .............                                  [ 57%]
tests/unit/test_indices.py .........................                     [ 62%]
tests/unit/test_logging.py ...................                           [ 66%]
tests/unit/test_main.py .......                                          [ 67%]
tests/unit/test_middleware.py ....                                       [ 68%]
tests/unit/test_ollama.py ........                                       [ 69%]
tests/unit/test_pipelines.py .........                                   [ 71%]
tests/unit/test_redaction.py ........................................... [ 80%]
........................................................................ [ 93%]
...............                                                          [ 96%]
tests/unit/test_summary_model.py ................                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     751      0    176      0   100%

17 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 516 passed, 41 deselected in 19.41s ======================
(exit 0)
```
