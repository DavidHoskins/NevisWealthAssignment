---
date: "2026-12-06"
type: validation
ticket: "0015"
plan: meta/plans/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md
---

# 0015: OpenSearch Connection and Startup Check Hook — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`. Long outputs are filtered with `grep` or `tail`, shown in
the command. `make` exits 2 whenever its recipe fails.

## Phase 1: Failing Tests

Run with the new tests and fixture in place, before any change under `app/`.

```
$ git status --porcelain app/
(exit 0)

$ make test-unit 2>&1 | grep -E 'ModuleNotFoundError|ERROR collecting|Interrupted|passed|failed|error'
collected 48 items / 2 errors / 6 deselected / 42 selected
__________________ ERROR collecting tests/unit/test_checks.py __________________
E   ModuleNotFoundError: No module named 'app.bootstrap'
___________________ ERROR collecting tests/unit/test_main.py ___________________
E   ModuleNotFoundError: No module named 'app.bootstrap'
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
======================= 6 deselected, 2 errors in 2.86s ========================
(exit 2)

$ make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|ModuleNotFoundError|passed|failed'
E   ModuleNotFoundError: No module named 'app.bootstrap'
E   ModuleNotFoundError: No module named 'app.bootstrap'
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_main.py
FAILED tests/unit/test_config.py::test_rejects_an_invalid_url[http://opensearch:abc-OPENSEARCH_URL]
FAILED tests/unit/test_config.py::test_rejects_an_invalid_url[http://opensearch:abc-OLLAMA_URL]
FAILED tests/unit/test_config.py::test_rejects_an_invalid_url[http://opensearch:99999-OPENSEARCH_URL]
FAILED tests/unit/test_config.py::test_rejects_an_invalid_url[http://opensearch:99999-OLLAMA_URL]
FAILED tests/unit/test_config.py::test_rejects_an_invalid_url[http://opensearch:9200?pretty-OPENSEARCH_URL]
FAILED tests/unit/test_config.py::test_rejects_an_invalid_url[http://opensearch:9200?pretty-OLLAMA_URL]
FAILED tests/unit/test_config.py::test_rejects_an_invalid_url[http://opensearch:9200#top-OPENSEARCH_URL]
FAILED tests/unit/test_config.py::test_rejects_an_invalid_url[http://opensearch:9200#top-OLLAMA_URL]
FAILED tests/unit/test_config.py::test_whitespace_and_trailing_slashes_are_removed_from_a_url[OPENSEARCH_URL]
FAILED tests/unit/test_config.py::test_whitespace_and_trailing_slashes_are_removed_from_a_url[OLLAMA_URL]
============ 10 failed, 32 passed, 6 deselected, 2 errors in 3.15s =============
(exit 2)

$ make test-component 2>&1 | tail -1
make: *** [Makefile:68: test-component] Error 2
(exit 2)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|AssertionError|passed|failed'
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_main.py
(exit 2)

$ make lint 2>&1 | grep -E '^[A-Z]+[0-9]+|-->|Found|Would|already|fixable|Error'
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_checks.py:1:1
 6 | | from opensearchpy import ConnectionError as OpenSearchConnectionError
10 | |     StartupCheckError,
   - from opensearchpy import ConnectionError as OpenSearchConnectionError
14 + from opensearchpy import ConnectionError as OpenSearchConnectionError
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_main.py:1:1
 9 | | from app.bootstrap.checks import StartupCheckError, StartupContext
5  + from app.bootstrap.checks import StartupCheckError, StartupContext
   - from app.bootstrap.checks import StartupCheckError, StartupContext
Found 2 errors.
[*] 2 fixable with `--fix`.
make: *** [Makefile:55: lint] Error 1
(exit 2)

```

`make test-component` and `make test-integration` don't get past collection:
pytest collects all of `tests/` before `-m` selects, so the two unit modules
that import `app.bootstrap` interrupt them too. Both were re-run with
`--continue-on-collection-errors` to show the real state: the component tests
pass with no stack, and the new integration test fails its assertion. For
`make test-integration` the option goes in through a throwaway compose
override in WSL's `/tmp`, removed afterwards.

```
$ make test-component 2>&1 | grep -E 'ModuleNotFoundError|Interrupted|passed|failed|error'
collected 48 items / 2 errors / 45 deselected / 3 selected
E   ModuleNotFoundError: No module named 'app.bootstrap'
E   ModuleNotFoundError: No module named 'app.bootstrap'
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
======================= 45 deselected, 2 errors in 2.33s =======================
(exit 2)

$ make test-component TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_main.py
================== 3 passed, 45 deselected, 2 errors in 2.17s ==================
(exit 2)

$ printf 'services:\n  tools:\n    environment:\n      PYTEST_ADDOPTS: --continue-on-collection-errors\n' > /tmp/nevis-0015-addopts.yml && cat /tmp/nevis-0015-addopts.yml
services:
  tools:
    environment:
      PYTEST_ADDOPTS: --continue-on-collection-errors
(exit 0)

$ make test-integration TEST_COMPOSE='docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml -f /tmp/nevis-0015-addopts.yml' 2>&1 | grep -E '^(FAILED|ERROR)|^E  .*(assert|Assertion)|passed|failed'
                "Startup check passed",
E           AssertionError: assert ('app.bootstrap.checks', 20, 'Startup check passed') in []
ERROR tests/unit/test_checks.py
ERROR tests/unit/test_main.py
FAILED tests/integration/test_startup_check.py::test_startup_check_passes_on_a_healthy_cluster
============= 1 failed, 2 passed, 45 deselected, 2 errors in 2.53s =============
(exit 2)

$ rm /tmp/nevis-0015-addopts.yml; docker compose -p nevis-test ps -a --format '{{.Service}}' | wc -l
0
(exit 0)

```

The two lint findings are `I001` (import order): with `app/bootstrap`
missing, ruff can't see `app.bootstrap` is first-party. No fix applied; lint
is re-run after Phase 2.

## Phase 3 Before: `make up` and the Unreachable Override

Run before any production code. The api logs no startup check, and ignores
the unreachable URL.

```
$ make up 2>&1 | tail -4
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ sleep 5
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'app.bootstrap|Startup check|Application startup|Uvicorn running'
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)

$ cat /tmp/nevis-0015-unreachable.yml
services:
  api:
    environment:
      OPENSEARCH_URL: http://nowhere.invalid:9200
      OPENSEARCH_STARTUP_TIMEOUT_SECONDS: "5"
(exit 0)

$ docker compose -f docker-compose.yml -f /tmp/nevis-0015-unreachable.yml up -d --build --no-deps api 2>&1 | tail -3
 Container nevis-api-1  Recreated
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
(exit 0)

$ sleep 15
(exit 0)

$ docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
api running 0
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'not ready|StartupCheckError|Application startup|Uvicorn running'
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)

$ rm /tmp/nevis-0015-unreachable.yml
(exit 0)

$ make up 2>&1 | tail -4
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | tail -4
api-1  | INFO:     Started server process [1]
api-1  | INFO:     Waiting for application startup.
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)

$ git status --porcelain
 M tests/unit/test_config.py
 M tests/unit/test_main.py
?? tests/integration/test_startup_check.py
?? tests/unit/conftest.py
?? tests/unit/test_checks.py
(exit 0)

```

## Phase 2: Implementation

The first `make test-integration` after the code was written failed: aiohttp
3.14 raises a `DeprecationWarning` when opensearch-py 3.2 creates its
connector with `enable_cleanup_closed=True` (Python 3.12.16 no longer needs
it), and `filterwarnings = ["error"]` turns it into a failure.

```
$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|^E  |passed|failed'
E           DeprecationWarning: enable_cleanup_closed ignored because https://github.com/python/cpython/pull/118960 is fixed in Python version sys.version_info(major=3, minor=12, micro=16, releaselevel='final', serial=0)
FAILED tests/integration/test_startup_check.py::test_startup_check_passes_on_a_healthy_cluster
================== 1 failed, 2 passed, 63 deselected in 2.83s ==================
(exit 2)
```

The warning is third-party and harmless, so `pyproject.toml` ignores it by
message and category in pytest's `filterwarnings`. It isn't matched by
module: aiohttp raises it from `BaseConnector.__init__` with `stacklevel=2`,
so it's attributed to `aiohttp.connector`, not opensearch-py. Outside tests
Python hides `DeprecationWarning` by default, and the api's logs below don't
show it.

Final runs, with the `nevis-test` project confirmed down for the component
run:

```
$ make test-unit 2>&1 | tail -1
======================= 60 passed, 6 deselected in 4.00s =======================
(exit 0)

$ docker compose -p nevis-test ps -a --format '{{.Service}}' | wc -l
0
(exit 0)

$ make test-component 2>&1 | tail -1
======================= 3 passed, 63 deselected in 2.13s =======================
(exit 0)

$ make check 2>&1 | grep -E 'All checks|would be|Success|TOTAL|Required test coverage|passed|failed|Error'
All checks passed!
Success: no issues found in 22 source files
TOTAL      92      0      8      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
======================= 63 passed, 3 deselected in 6.85s =======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|^E  |passed|failed'
======================= 3 passed, 63 deselected in 2.33s =======================
(exit 0)

```

## Phase 3 After: `make up` and the Unreachable Override

```
$ make up 2>&1 | tail -4
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ sleep 5
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'app.bootstrap|Startup check|Application startup|Uvicorn running'
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)

$ cat /tmp/nevis-0015-unreachable.yml
services:
  api:
    environment:
      OPENSEARCH_URL: http://nowhere.invalid:9200
      OPENSEARCH_STARTUP_TIMEOUT_SECONDS: "5"
(exit 0)

$ docker compose -f docker-compose.yml -f /tmp/nevis-0015-unreachable.yml up -d --build --no-deps api 2>&1 | tail -3
 Container nevis-api-1  Recreated
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
(exit 0)

$ sleep 15
(exit 0)

$ docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
api exited 3
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'not ready|StartupCheckError|Application startup|Uvicorn running'
api-1  | WARNING:     app.bootstrap.checks: OpenSearch not ready (attempt 1, ConnectionError: ConnectionError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known]) caused by: ClientConnectorDNSError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known])); retrying in 0.5 s
api-1  | WARNING:     app.bootstrap.checks: OpenSearch not ready (attempt 2, ConnectionError: ConnectionError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known]) caused by: ClientConnectorDNSError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known])); retrying in 1.0 s
api-1  | WARNING:     app.bootstrap.checks: OpenSearch not ready (attempt 3, ConnectionError: ConnectionError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known]) caused by: ClientConnectorDNSError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known])); retrying in 2.0 s
api-1  | WARNING:     app.bootstrap.checks: OpenSearch not ready (attempt 4, ConnectionError: ConnectionError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known]) caused by: ClientConnectorDNSError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known])); retrying in 4.0 s
api-1  |     raise StartupCheckError(
api-1  | app.bootstrap.checks.StartupCheckError: OpenSearch did not report yellow or green within 5.0 s (4 attempts, last: ConnectionError: ConnectionError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known]) caused by: ClientConnectorDNSError(Cannot connect to host nowhere.invalid:9200 ssl:default [Name or service not known]))
api-1  | ERROR:    Application startup failed. Exiting.
(exit 0)

$ rm /tmp/nevis-0015-unreachable.yml
(exit 0)

$ make up 2>&1 | tail -4
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | tail -4
api-1  | INFO:     app.bootstrap.checks: OpenSearch cluster is green (attempt 1)
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)

$ git status --porcelain
 M README.md
 M app/asgi.py
 M app/config.py
 M app/main.py
 M pyproject.toml
 M tests/unit/test_config.py
 M tests/unit/test_main.py
?? app/bootstrap/
?? meta/validations/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md
?? tests/integration/test_startup_check.py
?? tests/unit/conftest.py
?? tests/unit/test_checks.py
(exit 0)

```

The first `make up` built the new runtime image but didn't recreate the
running `api` container, so its log still shows the old startup. Docker
events confirm it: the image `25d2ee88…` was tagged at that `make up` and
the container was only created again by the override run and by the final
`make up`, whose configuration differed. This is Compose behaviour, not
this ticket's code; it's raised in the report. The final `make up` (normal
configuration) shows the check passing before `Application startup
complete`, and the running container uses the new image:

```
$ docker compose version
Docker Compose version v2.38.2
(exit 0)

$ docker inspect nevis-api-1 --format '{{.Image}} {{.State.Status}}'
sha256:25d2ee88576ff833cee1331495be0b29de40f38f09962fc2291feb8535851438 running
(exit 0)

$ docker image inspect nevis-search-api:runtime --format '{{.Id}}'
sha256:25d2ee88576ff833cee1331495be0b29de40f38f09962fc2291feb8535851438
(exit 0)

$ docker compose logs api 2>&1 | grep -E 'app.bootstrap|Startup check|Application startup|Uvicorn running'
api-1  | INFO:     app.bootstrap.checks: Waiting up to 120.0 s for OpenSearch to report yellow or green
api-1  | INFO:     app.bootstrap.checks: OpenSearch cluster is green (attempt 1)
api-1  | INFO:     app.bootstrap.checks: Startup check passed
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)

```
