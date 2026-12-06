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
