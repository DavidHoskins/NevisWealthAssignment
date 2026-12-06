---
date: "2026-12-06"
type: validation
ticket: "0014"
plan: meta/plans/2026-12-06-0014-settings-and-configuration-validation.md
---

# 0014: Settings and Configuration Validation — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`. Long outputs are filtered with `grep` or `tail`, shown in
the command.

## Phase 1: Failing Tests

Run with the new tests and fixture in place, before `app/config.py` existed.

```
$ make test-unit 2>&1 | grep -E 'ModuleNotFoundError|ERROR collecting|passed|failed|error'
collected 2 items / 3 errors / 2 deselected / 0 selected
_______________________ ERROR collecting tests/component _______________________
E   ModuleNotFoundError: No module named 'app.config'
__________________ ERROR collecting tests/unit/test_config.py __________________
E   ModuleNotFoundError: No module named 'app.config'
___________________ ERROR collecting tests/unit/test_main.py ___________________
E   ModuleNotFoundError: No module named 'app.config'
ERROR tests/component - ModuleNotFoundError: No module named 'app.config'
!!!!!!!!!!!!!!!!!!! Interrupted: 3 errors during collection !!!!!!!!!!!!!!!!!!!!
======================= 2 deselected, 3 errors in 2.27s ========================
(exit 2)

$ make test-component 2>&1 | grep -E 'ModuleNotFoundError|ERROR|passed|failed|error'
collected 2 items / 3 errors / 2 deselected / 0 selected
==================================== ERRORS ====================================
_______________________ ERROR collecting tests/component _______________________
E   ModuleNotFoundError: No module named 'app.config'
__________________ ERROR collecting tests/unit/test_config.py __________________
E   ModuleNotFoundError: No module named 'app.config'
___________________ ERROR collecting tests/unit/test_main.py ___________________
E   ModuleNotFoundError: No module named 'app.config'
ERROR tests/component - ModuleNotFoundError: No module named 'app.config'
ERROR tests/unit/test_config.py
ERROR tests/unit/test_main.py
!!!!!!!!!!!!!!!!!!! Interrupted: 3 errors during collection !!!!!!!!!!!!!!!!!!!!
======================= 2 deselected, 3 errors in 1.70s ========================
(exit 2)

$ make lint 2>&1 | tail -3
[*] 3 fixable with `--fix`.

make: *** [Makefile:55: lint] Error 1
(exit 2)
```

The three lint findings are `I001` (import order) in the three test files:
with `app/config.py` missing, ruff can't see `app.config` is first-party and
sorts it with the third-party imports. No fix applied; lint is re-run after
Phase 2, when the module exists.

## Phase 3 Before: Container and `make env`

Run before any production code. The api ignores the invalid value.

```
$ cat /tmp/nevis-0014-invalid.yml
services:
  api:
    environment:
      OPENSEARCH_STARTUP_TIMEOUT_SECONDS: "0"
(exit 0)

$ docker compose -f docker-compose.yml -f /tmp/nevis-0014-invalid.yml up -d --build --no-deps api 2>&1 | tail -3
 Container nevis-api-1  Recreated
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
(exit 0)

$ sleep 10

$ docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
api running 0
(exit 0)

$ timeout 10 make logs 2>&1 | grep 'api-1' | grep -E 'validation error|opensearch_startup_timeout_seconds|greater than 0|Uvicorn running|startup complete'
api-1         | INFO:     Application startup complete.
api-1         | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 124)

$ make up 2>&1 | tail -4
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | tail -3
api-1  | INFO:     Waiting for application startup.
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)
```

`make env`, with the user's `.env` copied to `/tmp/nevis-0014-env.bak` first
(and restored on exit by a `trap`):

```
$ rm .env
(exit 0)

$ make env 2>&1 | tail -3
key=$(docker compose run --rm -T tools python -c 'import secrets; print(secrets.token_hex(32))') && \
	sed "s/^API_KEYS=.*/API_KEYS=$key/" .env.example > .env
(exit 0)

$ grep -Ex 'API_KEYS=[0-9a-f]{64}' .env | wc -l
1
(exit 0)

$ wc -l < .env
1
(exit 0)

$ diff <(sed 's/^API_KEYS=.*/API_KEYS=KEY/' .env) <(sed 's/^API_KEYS=.*/API_KEYS=KEY/' .env.example) && echo same-apart-from-key
same-apart-from-key
(exit 0)

$ make env
make: Nothing to be done for 'env'.
(exit 0)

$ cp /tmp/nevis-0014-env.bak .env && cmp .env /tmp/nevis-0014-env.bak && echo restored
restored
(exit 0)

$ git status --porcelain
 M tests/component/conftest.py
 M tests/unit/test_main.py
?? tests/unit/test_config.py
(exit 0)
```

## Phase 2: Settings and `create_app`

Run after `app/config.py`, `app/main.py`, `.env.example`, the integration
fixtures, the README and the 6.7 fix.

```
$ make test-unit 2>&1 | tail -3
tests/unit/test_main.py ...                                              [100%]

======================= 27 passed, 5 deselected in 2.36s =======================
(exit 0)

$ make test-component 2>&1 | tail -2

======================= 3 passed, 29 deselected in 1.88s =======================
(exit 0)

$ make check 2>&1 | grep -E 'All checks|formatted|Success|Found|error|app/|TOTAL|Required|passed|failed'
All checks passed!
15 files already formatted
Success: no issues found in 15 source files
TOTAL      27      0      2      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
======================= 30 passed, 2 deselected in 3.43s =======================
(exit 0)

$ make test-integration 2>&1 | grep -E 'passed|failed|error|Error'
======================= 2 passed, 30 deselected in 1.65s =======================
(exit 0)
```

The Phase 1 `I001` lint findings are gone with `app/config.py` in place
(`All checks passed!`, no `ruff format` changes needed). Coverage is 100%, so
`app/config.py` is fully covered.

## Phase 3 After: Container and `make env`

The same commands as the "before" run. The api stops on the invalid value.

```
$ cat /tmp/nevis-0014-invalid.yml
services:
  api:
    environment:
      OPENSEARCH_STARTUP_TIMEOUT_SECONDS: "0"
(exit 0)

$ docker compose -f docker-compose.yml -f /tmp/nevis-0014-invalid.yml up -d --build --no-deps api 2>&1 | tail -3
 Container nevis-api-1  Recreated
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
(exit 0)

$ sleep 10

$ docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
api exited 1
(exit 0)

$ timeout 10 make logs 2>&1 | grep 'api-1' | grep -E 'validation error|opensearch_startup_timeout_seconds|greater than 0|Uvicorn running|startup complete'
api-1         | pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
api-1         | opensearch_startup_timeout_seconds
api-1         |   Input should be greater than 0 [type=greater_than, input_value='0', input_type=str]
(exit 124)

$ make up 2>&1 | tail -4
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | tail -3
api-1  | INFO:     Waiting for application startup.
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)
```

`make env`, with the user's `.env` copied aside and restored as before:

```
$ rm .env
(exit 0)

$ make env 2>&1 | tail -3
key=$(docker compose run --rm -T tools python -c 'import secrets; print(secrets.token_hex(32))') && \
	sed "s/^API_KEYS=.*/API_KEYS=$key/" .env.example > .env
(exit 0)

$ grep -Ex 'API_KEYS=[0-9a-f]{64}' .env | wc -l
1
(exit 0)

$ wc -l < .env
9
(exit 0)

$ diff <(sed 's/^API_KEYS=.*/API_KEYS=KEY/' .env) <(sed 's/^API_KEYS=.*/API_KEYS=KEY/' .env.example) && echo same-apart-from-key
same-apart-from-key
(exit 0)

$ make env
make: Nothing to be done for 'env'.
(exit 0)

$ cp /tmp/nevis-0014-env.bak .env && cmp .env /tmp/nevis-0014-env.bak && echo restored
restored
(exit 0)

$ git status --porcelain
 M .env.example
 M README.md
 M app/main.py
 M meta/research/2026-12-01-search-api-architecture.md
 M tests/component/conftest.py
 M tests/integration/conftest.py
 M tests/unit/test_main.py
?? app/config.py
?? meta/validations/2026-12-06-0014-settings-and-configuration-validation.md
?? tests/unit/test_config.py
(exit 0)
```

The api is left running with the normal configuration, and the user's
`.env` is restored byte for byte.

## Review Round 1 Fixes

Fixes for review 1 (`meta/reviews/prs/0014-settings-and-configuration-validation-review-1.md`):
major 1 (`app.main` read the environment on import; the uvicorn app moves to
`app/asgi.py`), minor 3 (timeouts accepted `inf`) and suggestion 9 (README
wording).

### Failing Tests

Run with the new and changed tests in place, before the fixes:
`tests/unit/test_asgi.py` (new), a test that reloads `app.main` with an
invalid value in the environment, `"inf"` and `"nan"` in the timeout
rejection test, and a shared `settings` fixture in `tests/conftest.py`.

```
$ make test-unit 2>&1 | grep -E '^(FAILED|ERROR)|^E  |passed|failed|error' | sort -u
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================== 5 deselected, 1 error in 2.19s ========================
E   ImportError: cannot import name 'asgi' from 'app' (/app/app/__init__.py)
ERROR tests/unit/test_asgi.py
collected 38 items / 1 error / 5 deselected / 33 selected
(exit 2)

$ make test-component 2>&1 | grep -E '^(FAILED|ERROR)|^E  |passed|failed|error' | sort -u
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================= 35 deselected, 1 error in 2.44s ========================
E   ImportError: cannot import name 'asgi' from 'app' (/app/app/__init__.py)
ERROR tests/unit/test_asgi.py
collected 38 items / 1 error / 35 deselected / 3 selected
(exit 2)
```

The collection error hides the other failures, so the same tests were run
past it in the `tools` container:

```
$ docker compose run --rm tools pytest -m 'unit or component' --continue-on-collection-errors 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed' | sort -u
============= 4 failed, 32 passed, 2 deselected, 1 error in 2.38s ==============
ERROR tests/unit/test_asgi.py
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[inf-EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[inf-OPENSEARCH_STARTUP_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[inf-SUMMARY_MODEL_PULL_TIMEOUT_SECONDS]
FAILED tests/unit/test_main.py::test_importing_the_module_does_not_read_the_environment
(exit 1)
```

The `nan` cases already passed: `gt=0` rejects NaN. They stay as a guard.

### After the Fixes

Run after `app/asgi.py`, `app/main.py`, `app/config.py`, the `Dockerfile`
`CMD`, the README and the 6.1 layout.

```
$ make test-unit 2>&1 | tail -2

======================= 34 passed, 5 deselected in 1.75s =======================
(exit 0)

$ make test-component 2>&1 | tail -2

======================= 3 passed, 36 deselected in 1.65s =======================
(exit 0)

$ make check 2>&1 | grep -E 'All checks|formatted|Success|Found|error|app/|TOTAL|Required|passed|failed'
All checks passed!
17 files already formatted
Success: no issues found in 17 source files
TOTAL      30      0      2      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
======================= 37 passed, 2 deselected in 3.85s =======================
(exit 0)

$ make test-integration 2>&1 | grep -E 'passed|failed|error|Error'
======================= 2 passed, 37 deselected in 1.50s =======================
(exit 0)
```

### Container Check Again

The entrypoint changed, so the Phase 3 "after" check is repeated; `--build`
rebuilds the api image with the new `CMD`.

```
$ cat /tmp/nevis-0014-invalid.yml
services:
  api:
    environment:
      OPENSEARCH_STARTUP_TIMEOUT_SECONDS: "0"
(exit 0)

$ docker compose -f docker-compose.yml -f /tmp/nevis-0014-invalid.yml up -d --build --no-deps api 2>&1 | tail -3
 Container nevis-api-1  Recreated
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
(exit 0)

$ sleep 10

$ docker compose ps -a api --format '{{.Service}} {{.State}} {{.ExitCode}}'
api exited 1
(exit 0)

$ timeout 10 make logs 2>&1 | grep 'api-1' | grep -E 'validation error|opensearch_startup_timeout_seconds|greater than 0|Uvicorn running|startup complete'
api-1         | pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
api-1         | opensearch_startup_timeout_seconds
api-1         |   Input should be greater than 0 [type=greater_than, input_value='0', input_type=str]
(exit 124)

$ make up 2>&1 | tail -4
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose ps api --format '{{.Service}} {{.State}}'
api running
(exit 0)

$ docker compose logs api 2>&1 | tail -3
api-1  | INFO:     Waiting for application startup.
api-1  | INFO:     Application startup complete.
api-1  | INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
(exit 0)

$ docker compose exec api cat /proc/1/cmdline | tr '\0' ' '
/opt/venv/bin/python /opt/venv/bin/uvicorn app.asgi:app --host 0.0.0.0 --port 8000 
(exit 0)
```

The api is left running with the normal configuration, started from
`app.asgi:app`.

## Review Round 2 Fixes

Fixes for review 2 (`meta/reviews/prs/0014-settings-and-configuration-validation-review-2.md`):
major 1 (`tests/unit/test_asgi.py` imported `app.asgi` at collection time),
minor 2 (the plan described the design from before review 1; a "Changes
After Review" note was added) and suggestion 3 (the reload test had no
assertion and left a new `app.main` behind). `TOOLS` is overridden on the
`make` command line to pass an invalid value into the `tools` container.

### Before the Fixes

An invalid value in the environment stops the whole unit session while
`tests/unit/test_asgi.py` is collected:

```
$ make test-unit TOOLS='docker compose run --rm -e OPENSEARCH_STARTUP_TIMEOUT_SECONDS=0 tools' 2>&1 | grep -E '^(FAILED|ERROR)|^E  |passed|failed|error' | sort -u
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================== 5 deselected, 1 error in 1.81s ========================
E       For further information visit https://errors.pydantic.dev/2.14/v/greater_than
E     Input should be greater than 0 [type=greater_than, input_value='0', input_type=str]
E   opensearch_startup_timeout_seconds
E   pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
ERROR tests/unit/test_asgi.py - pydantic_core._pydantic_core.ValidationError:...
collected 38 items / 1 error / 5 deselected / 33 selected
(exit 2)
```

### Failing Test

`tests/unit/test_asgi.py` now imports `app.asgi` inside each test through a
new `import_fresh` fixture in `tests/conftest.py`, after `empty_environment`
and `monkeypatch.setenv`. `import_fresh` removes the module from
`sys.modules` and from its package, imports it again, and puts both back
when the test ends. The new test sets `OPENSEARCH_URL` and was first written
against the default URL, to show that the value set reaches
`app.state.settings`:

```
$ make test-unit 2>&1 | grep -E '^(FAILED|ERROR)|^E  |passed|failed|error' | sort -u
================== 1 failed, 34 passed, 5 deselected in 2.39s ==================
E         
E         + https://search.example:9200
E         - http://opensearch:9200
E       AssertionError: assert 'https://search.example:9200' == 'http://opensearch:9200'
FAILED tests/unit/test_asgi.py::test_module_builds_the_app_from_the_environment
(exit 2)
```

### After the Fixes

The expected value is now the one set. `test_module_stops_on_an_invalid_value`
checks that importing `app.asgi` raises `ValidationError`, and the reload test
in `tests/unit/test_main.py` asserts that a fresh `app.main` has no `app`.

```
$ make test-unit 2>&1 | tail -2

======================= 35 passed, 5 deselected in 1.77s =======================
(exit 0)

$ make test-unit TOOLS='docker compose run --rm -e OPENSEARCH_STARTUP_TIMEOUT_SECONDS=0 tools' 2>&1 | tail -2

======================= 35 passed, 5 deselected in 1.43s =======================
(exit 0)
```

A throwaway script (`iso_check.py`, deleted after the run) ran the two test
files with `pytest.main` and then checked that `sys.modules["app.main"]`
and `app.main` are the modules from before the tests, and that `app.asgi`
is gone:

```
$ make test-unit TOOLS='docker compose run --rm -T tools python iso_check.py #' 2>&1 | tail -4
5 passed in 0.66s
exit 0
app.main restored: True
app.asgi left behind: False
(exit 0)
```

```
$ make check 2>&1 | grep -E 'All checks|formatted|Success|Found|error|app/|TOTAL|Required|passed|failed'
All checks passed!
17 files already formatted
Success: no issues found in 17 source files
TOTAL      30      0      2      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
======================= 38 passed, 2 deselected in 3.59s =======================
(exit 0)
```
