---
date: "2026-12-08"
type: validation
ticket: "0030"
plan: meta/plans/2026-12-07-0030-health-endpoint-and-api-health-check.md
---

# 0030: Health Endpoint and API Health Check — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call, with stderr
merged into stdout. `make` exits 2 whenever its recipe fails. `$ cmd` is the
command, then its output, then `(exit N)` (the exit of the whole pipeline).
`grep -c` exits 1 when it counts 0, and `grep -v` exits 1 when it prints
nothing. `wait_api` is the 0025 helper (0025 plan, Phase 3), shown inline
where it is used. The user's `.env` has no `HEALTH_CHECK_TIMEOUT_SECONDS`,
so the default `5` applies; no command reads or prints it.

## Phase 1: Failing tests

The tests (`fake_cluster` moved from `tests/unit/conftest.py`, now deleted,
to `tests/conftest.py`; `FakeOllama` and `tags` in `tests/unit/fakes.py`;
`tests/unit/test_config.py`, `test_main.py`, `test_errors.py`,
`test_middleware.py`; the new `tests/unit/test_health.py`,
`tests/component/test_health.py` and `tests/integration/test_health.py`;
`tests/component/test_app.py`) were written before any change under `app/`.

### Red run

```
$ make format 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
docker compose run --rm tools ruff format
1 file reformatted, 53 files left unchanged
(exit 0)

$ git status --porcelain app/ Makefile docker-compose.yml docker-compose.test.yml; echo '(status end)'
(status end)
(exit 0)

$ make lint 2>&1 | grep -E '^[A-Z]+[0-9]+|-->|Found|Error|would|reformat|passed'
I001 [*] Import block is un-sorted or un-formatted
  --> tests/component/test_health.py:1:1
 7 | | from opensearchpy import ConnectionError as OpenSearchConnectionError
8  | from opensearchpy import ConnectionError as OpenSearchConnectionError
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_health.py:1:1
 7 | | from opensearchpy import ConnectionError as OpenSearchConnectionError
 8 | | from opensearchpy import NotFoundError, TransportError
8  | from opensearchpy import ConnectionError as OpenSearchConnectionError
Found 2 errors.
make: *** [Makefile:58: lint] Error 1
(exit 2)

$ make typecheck 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
docker compose run --rm tools mypy
tests/unit/test_health.py:12: error: Cannot find implementation or library stub for module named "app.services.health"  [import-not-found]
tests/component/test_health.py:10: error: Cannot find implementation or library stub for module named "app.api.routes.health"  [import-not-found]
tests/component/test_health.py:10: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
tests/unit/test_config.py:67: error: "Settings" has no attribute "health_check_timeout_seconds"  [attr-defined]
Found 3 errors in 3 files (checked 54 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)

$ make test-unit 2>&1 | tail -8
E   ModuleNotFoundError: No module named 'app.services'
=========================== short test summary info ============================
ERROR tests/component/test_health.py
ERROR tests/unit/test_health.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 115 deselected, 2 errors in 5.79s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)

$ make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/component/test_health.py
ERROR tests/unit/test_health.py
FAILED tests/unit/test_config.py::test_defaults_follow_the_design - Assertion...
FAILED tests/unit/test_config.py::test_values_come_from_the_environment - Att...
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[0-HEALTH_CHECK_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[-1-HEALTH_CHECK_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[inf-HEALTH_CHECK_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[nan-HEALTH_CHECK_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default
FAILED tests/unit/test_errors.py::test_error_responses_documented_as_json_become_problem_json
FAILED tests/unit/test_main.py::test_lifespan_keeps_the_startup_context_on_the_app
FAILED tests/unit/test_middleware.py::test_a_successful_health_check_is_logged_at_debug
========== 10 failed, 443 passed, 115 deselected, 2 errors in 14.12s ===========
(exit 2)

$ make test-component TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/component/test_health.py
ERROR tests/unit/test_health.py
FAILED tests/component/test_app.py::test_the_app_has_only_the_health_route - ...
============ 1 failed, 72 passed, 495 deselected, 2 errors in 6.90s ============
(exit 2)
```

`make format` reformatted one line of `tests/component/test_health.py`
(the `StartupContext(...)` call in the `app` fixture).

`make test-integration` stops at the same collection errors, since pytest
collects every module before it filters by marker. It was run, then its
recipe was run again with `--continue-on-collection-errors` added to the
`tools` call (the Makefile has no variable for that part):

```
$ git status --porcelain app/ Makefile docker-compose.yml docker-compose.test.yml; echo '(status end)'
(status end)
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|assert' | tail -15
ERROR tests/component/test_health.py
ERROR tests/unit/test_health.py
(exit 2)

$ make test-integration 2>&1 | tail -6
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
make: *** [Makefile:75: test-integration] Error 2
(exit 2)

$ TC='docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml'; docker volume create nevis-test-ollama-models >/dev/null; $TC up -d --wait opensearch ollama >/dev/null 2>&1 && $TC run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools pytest -m integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|^E  ' | tail -15; status=$?; $TC down -v >/dev/null 2>&1; exit $status
E   ModuleNotFoundError: No module named 'app.api.routes'
E   ModuleNotFoundError: No module named 'app.services'
E       assert 404 == 200
E        +  where 404 = <Response [404 Not Found]>.status_code
ERROR tests/component/test_health.py
ERROR tests/unit/test_health.py
FAILED tests/integration/test_health.py::test_health_reports_both_up_after_the_startup_check
====== 1 failed, 41 passed, 526 deselected, 2 errors in 83.21s (0:01:23) =======
(exit 1)
```

### Against the plan

- **Lint:** as planned, `I001` on the two new `test_health.py` modules only.
- **Typecheck:** the missing modules and
  `Settings.health_check_timeout_seconds`. `get_startup` isn't listed: no
  test imports it (the component tests set `app.state.startup` and go
  through the route).
- **`make test-unit`:** stops at collection, exit 2, as planned. Both new
  `test_health.py` modules are listed, since pytest collects every module
  before it filters by marker.
- **Unit tests with `--continue-on-collection-errors`:** as planned, with
  two tests that pass on red because they check that something stays as it
  is:
  - `test_main.py::test_a_failed_check_keeps_no_startup_context`: the old
    lifespan never sets `app.state.startup`, so it passes; it guards the
    order (store only after a passing check).
  - `test_middleware.py::test_other_requests_are_logged_at_info` (both
    cases): the old middleware logs everything at `INFO`.
  Every other unit test passes, so the `fake_cluster` move kept them
  working.
- **Component tests run the same way:** as planned. `test_health.py`
  stops at collection (it imports the route's models);
  `test_the_app_has_only_the_health_route` fails; every other component
  test passes.
- **`make test-integration`:** with collection errors allowed,
  `test_health.py` fails on `404`, and the other 41 integration tests pass.

### Phase 3 "before"

See Phase 3 below.

## Phase 2: Implementation

The code, `.env.example`, the compose health check and the `Makefile` help
line, then the README and design. `make check` passed on the first run, and
no test was changed after the red run apart from `make format`'s one line.

```
$ make format 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
docker compose run --rm tools ruff format
58 files left unchanged
(exit 0)

$ make check 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume' | grep -vE '^(platform|rootdir|configfile|testpaths|plugins|asyncio:|collected|=+ test session)' | tail -45
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
58 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 58 source files
docker compose run --rm tools pytest -m "unit or component" --cov

tests/component/test_app.py ....                                         [  0%]
tests/component/test_auth.py ..................                          [  3%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [ 10%]
tests/component/test_request_id.py ...........................           [ 15%]
tests/unit/test_asgi.py .......                                          [ 16%]
tests/unit/test_checks.py .............................................. [ 24%]
...............................................................          [ 35%]
tests/unit/test_config.py .............................................. [ 44%]
.............................................                            [ 52%]
tests/unit/test_dependencies.py .........                                [ 53%]
tests/unit/test_errors.py ..............                                 [ 56%]
tests/unit/test_health.py .....................                          [ 60%]
tests/unit/test_indices.py .........................                     [ 64%]
tests/unit/test_logging.py ...................                           [ 67%]
tests/unit/test_main.py .........                                        [ 69%]
tests/unit/test_middleware.py .......                                    [ 70%]
tests/unit/test_ollama.py ........                                       [ 72%]
tests/unit/test_pipelines.py .........                                   [ 73%]
tests/unit/test_redaction.py ........................................... [ 81%]
........................................................................ [ 94%]
...............                                                          [ 97%]
tests/unit/test_summary_model.py ................                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     830      0    192      0   100%

21 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 558 passed, 42 deselected in 29.47s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|error' | tail -15
================ 42 passed, 558 deselected in 82.36s (0:01:22) =================
(exit 0)
```

## Phase 3: Command checks

One script, run before (in Phase 1, no change under `app/`, the `Makefile`
or the compose files) and after (Phase 2 done). It installs a trap on
`EXIT`, `INT` and `TERM` that runs `docker compose unpause ollama` and
`docker compose start ollama`, so ollama is running again whatever happens.
`URL` is `http://127.0.0.1:8000/health`. The `stop`, `start`, `pause` and
`unpause` lines print only Compose's progress lines, which the `grep -v`
filters out, so they show `(exit 1)`.

### Before

```
## Command 1
$ docker compose config api | grep -A6 healthcheck
    healthcheck:
      test:
        - CMD
        - ollama
        - list
      timeout: 5s
      interval: 10s
--
    healthcheck:
      test:
        - CMD
        - curl
        - -fsS
        - http://localhost:9200/_cluster/health?wait_for_status=yellow&timeout=5s
      timeout: 10s
(exit 0)

## Command 2
$ make up 2>&1 | tail -4
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
1
(exit 0)

$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          31 seconds ago   Up 4 seconds              127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       6 hours ago      Up 30 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   6 hours ago      Up 30 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)

$ wait_api() { for i in $(seq 90); do docker compose logs api 2>&1 | grep -qE 'Startup check passed|Application startup failed' && return 0; sleep 2; done; return 1; }; wait_api; echo wait_api=$?
wait_api=0
(exit 0)

## Command 3
$ curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Not Found","status":404,"detail":"Not Found"}
404
(exit 0)

## Command 4
$ docker compose stop ollama 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
(exit 1)

$ curl -s -w '\n%{http_code} %{content_type}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Not Found","status":404,"detail":"Not Found"}
404 application/problem+json
(exit 0)

$ docker compose start ollama 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
(exit 1)

$ for i in $(seq 30); do code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/health); echo "try $i: $code"; [ "$code" = 200 ] && break; sleep 2; done
try 1: 404
try 2: 404
try 3: 404
try 4: 404
try 5: 404
try 6: 404
try 7: 404
try 8: 404
try 9: 404
try 10: 404
try 11: 404
try 12: 404
try 13: 404
try 14: 404
try 15: 404
try 16: 404
try 17: 404
try 18: 404
try 19: 404
try 20: 404
try 21: 404
try 22: 404
try 23: 404
try 24: 404
try 25: 404
try 26: 404
try 27: 404
try 28: 404
try 29: 404
try 30: 404
(exit 0)

$ curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Not Found","status":404,"detail":"Not Found"}
404
(exit 0)

## Command 5
$ docker compose pause ollama 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
(exit 1)

$ curl -s -w '\n%{http_code} %{time_total}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Not Found","status":404,"detail":"Not Found"}
404 0.002432
(exit 0)

$ docker compose unpause ollama 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
(exit 1)

$ curl -s -w '\n%{http_code} %{time_total}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Not Found","status":404,"detail":"Not Found"}
404 0.002849
(exit 0)

## Command 6
$ docker inspect -f '{{len .State.Health.Log}} {{.State.Health.Status}}' $(docker compose ps -q api)

template parsing error: template: :1:12: executing "" at <.State.Health.Log>: map has no entry for key "Health"
(exit 1)

$ docker compose logs --no-log-prefix api | grep 'Request handled' | grep '"path": "/health"' | grep -o '"status": [0-9]*' | sort | uniq -c
     35 "status": 404
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Dependency down' | grep -c '"dependency": "ollama"'
0
(exit 1)

## Command 7
$ make help | grep 'make up'
make up                Create .env if missing, build the api image and start the stack, waiting until opensearch and ollama are healthy
(exit 0)

## Final state
$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED              STATUS                          PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          About a minute ago   Up About a minute               127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       7 hours ago          Up About a minute (unhealthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   7 hours ago          Up About a minute (healthy)     9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)
```

Command 1 picked up the `ollama` and `opensearch` health checks, because
`docker compose config api` also prints the services `api` depends on. The
command was narrowed to the `api` block and run again, still before any
change, with ollama's state checked at the same time:

```
$ docker inspect -f '{{json .State.Health}}' $(docker compose ps -q ollama) | head -c 3000
{"Status":"healthy","FailingStreak":0,"Log":[{"Start":"2026-12-08T00:17:23.345340372Z","End":"2026-12-08T00:17:23.627821498Z","ExitCode":0,"Output":"NAME            ID              SIZE      MODIFIED     \nqwen2.5:1.5b    65ec06548149    986 MB    32 hours ago    \n"}, ... four more passing entries ...]}
(exit 0)

$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED              STATUS                        PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          About a minute ago   Up About a minute             127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       7 hours ago          Up About a minute (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   7 hours ago          Up About a minute (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)

$ docker compose config api | sed -n '/^  api:/,/^  [a-z]/p' | grep -A6 healthcheck
(exit 1)
```

Before, as planned: no `api` health check, `make ps` shows the api `Up`
with no health status, `/health` is `404` throughout, the inspect fails, and
every curl has one `404` request line (35: commands 3 to 5 make 35 requests).
The count in command 2 was already `1`: the startup check finished before
`make up` returned this time ("may be `0`" in the plan). The final `make ps`
shows ollama `unhealthy` after its pause; a minute later it was `healthy`
again, with no change made (see "Ollama's own health check" below).

### After, first run

Command 1 here uses the narrowed `sed` filter but still `-A6`, which cuts
off after `timeout` because the test spans six lines. The second run uses
`-A10`, and its final step polls until all three services are healthy
instead of `docker compose up -d --wait`, which failed here on ollama's own
health check (below).

```
## Command 1
$ docker compose config api | sed -n '/^  api:/,/^  [a-z]/p' | grep -A6 healthcheck
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')
      timeout: 30s
(exit 0)

## Command 2
$ make up 2>&1 | tail -4
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
1
(exit 0)

$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          36 seconds ago   Up 9 seconds (healthy)    127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       7 hours ago      Up 35 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   7 hours ago      Up 35 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)

$ wait_api() { ... }; wait_api; echo wait_api=$?
wait_api=0
(exit 0)

## Command 3
$ curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is down","dependencies":{"opensearch":"down","ollama":"up"}}
503
(exit 0)

## Command 4
$ docker compose stop ollama 2>&1 | grep -v '...'
(exit 1)

$ curl -s -w '\n%{http_code} %{content_type}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is down","dependencies":{"opensearch":"down","ollama":"down"}}
503 application/problem+json
(exit 0)

$ docker compose start ollama 2>&1 | grep -v '...'
(exit 1)

$ for i in $(seq 30); do ...; done
try 1: 503
try 2: 200
(exit 0)

$ curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
200
(exit 0)

## Command 5
$ docker compose pause ollama 2>&1 | grep -v '...'
(exit 1)

$ curl -s -w '\n%{http_code} %{time_total}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is down","dependencies":{"opensearch":"up","ollama":"down"}}
503 4.992878
(exit 0)

$ docker compose unpause ollama 2>&1 | grep -v '...'
(exit 1)

$ curl -s -w '\n%{http_code} %{time_total}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
200 0.018125
(exit 0)

## Command 6
$ docker inspect -f '{{len .State.Health.Log}} {{.State.Health.Status}}' $(docker compose ps -q api)
3 healthy
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Request handled' | grep '"path": "/health"' | grep -o '"status": [0-9]*' | sort | uniq -c
      5 "status": 503
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Dependency down' | grep -c '"dependency": "ollama"'
4
(exit 0)

## Command 7
$ make help | grep 'make up'
make up                Create .env if missing, build the api image and start the stack, waiting until opensearch, ollama and the api are healthy
(exit 0)

## Final state
$ docker compose up -d --wait 2>&1 | tail -3
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Error
dependency failed to start: container nevis-ollama-1 is unhealthy
(exit 1)

$ make ps
...
nevis-api-1          ...   Up 27 seconds (healthy)     127.0.0.1:8000->8000/tcp
nevis-ollama-1       ...   Up 14 seconds (unhealthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   ...   Up 53 seconds (healthy)     ...
(exit 0)
```

Command 3 gave `503` with OpenSearch down, though the api had just been
marked healthy. The logged reasons:

```
$ docker compose logs --no-log-prefix api | grep 'Dependency down' | cut -c1-400
{"request_id": "3af95623-...", "level": "WARNING", "logger": "app.services.health", "event": "Dependency down", "dependency": "opensearch", "reason": "NotReady: embedding model DEPLOYING", "timestamp": "2026-12-08T00:23:03.917585+00:00"}
{"request_id": "34ca9d1f-...", ..., "dependency": "opensearch", "reason": "NotReady: embedding model DEPLOYING", "timestamp": "2026-12-08T00:23:05.177140+00:00"}
{"request_id": "34ca9d1f-...", ..., "dependency": "ollama", "reason": "ConnectError: [Errno -5] No address associated with hostname", "timestamp": "2026-12-08T00:23:05.180536+00:00"}
{"request_id": "48a046e0-...", ..., "dependency": "opensearch", "reason": "NotReady: embedding model DEPLOYING", "timestamp": "2026-12-08T00:23:05.291234+00:00"}
{"request_id": "48a046e0-...", ..., "dependency": "ollama", "reason": "ConnectError: [Errno -5] No address associated with hostname", "timestamp": "2026-12-08T00:23:05.294854+00:00"}
{"request_id": "184a2e2b-...", ..., "dependency": "ollama", "reason": "ConnectError: All connection attempts failed", "timestamp": "2026-12-08T00:23:06.462908+00:00"}
{"request_id": "184a2e2b-...", ..., "dependency": "opensearch", "reason": "NotReady: embedding model DEPLOYING", "timestamp": "2026-12-08T00:23:06.472208+00:00"}
{"request_id": "51e52f93-...", ..., "dependency": "ollama", "reason": "no answer within 5.0 s", "timestamp": "2026-12-08T00:23:14.768570+00:00"}
(exit 0)

$ docker compose logs --no-log-prefix api | grep -E 'Startup check passed|Embedding model|Uvicorn running' | cut -c1-250
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.checks", "event": "Embedding model s1MdTKIBsNrceW0Dntz3 is deployed", "timestamp": "2026-12-08T00:22:56.595043+00:00"}
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.checks", "event": "Startup check passed", "timestamp": "2026-12-08T00:22:56.688938+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)", "timestamp": "2026-12-08T00:22:56.690116+00:00"}
(exit 0)
```

(Request IDs and repeated fields are shortened at `...` here.) The WSL VM
had stopped while idle between runs, so OpenSearch had restarted 35 s
before. This is the window of design 8.7: ML Commons reported the model
`DEPLOYED`, the startup check accepted it at 00:22:56, the first compose
check passed, and then ML Commons began redeploying it. `/health` read
`DEPLOYING` and reported OpenSearch down until about 00:23:10; by the
retry loop in command 4 it was up again. So `/health` behaves correctly in
that window. It is down while the model is `DEPLOYING`, and can only report
up in the earlier part, before the redeploy starts. The api stayed
`healthy` because the window was shorter than three failed checks.

Ollama's other reasons are as expected: `ConnectError` while it was
stopped and `no answer within 5.0 s` while it was paused.

Command 6 has five `503` lines here: commands 3, 4 (two) and the loop's
first try (all with OpenSearch down), and command 5. There is no `200`
line, as planned.

The run was repeated on the warm stack to get the planned results for
command 3 without the redeploy window.

### After, second run

```
## Command 1
$ docker compose config api | sed -n '/^  api:/,/^  [a-z]/p' | grep -A10 healthcheck
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')
      timeout: 30s
      interval: 5s
      retries: 3
      start_period: 20m0s
    image: nevis-search-api:runtime
(exit 0)

## Command 2
$ make up 2>&1 | tail -4
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
1
(exit 0)

$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          59 seconds ago   Up 15 seconds (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       7 hours ago      Up 58 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   7 hours ago      Up 58 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)

$ wait_api() { for i in $(seq 90); do docker compose logs api 2>&1 | grep -qE 'Startup check passed|Application startup failed' && return 0; sleep 2; done; return 1; }; wait_api; echo wait_api=$?
wait_api=0
(exit 0)

## Command 3
$ curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
200
(exit 0)

## Command 4
$ docker compose stop ollama 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
(exit 1)

$ curl -s -w '\n%{http_code} %{content_type}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is down","dependencies":{"opensearch":"up","ollama":"down"}}
503 application/problem+json
(exit 0)

$ docker compose start ollama 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
(exit 1)

$ for i in $(seq 30); do code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/health); echo "try $i: $code"; [ "$code" = 200 ] && break; sleep 2; done
try 1: 503
try 2: 200
(exit 0)

$ curl -s -w '\n%{http_code}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
200
(exit 0)

## Command 5
$ docker compose pause ollama 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
(exit 1)

$ curl -s -w '\n%{http_code} %{time_total}\n' http://127.0.0.1:8000/health
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is down","dependencies":{"opensearch":"up","ollama":"down"}}
503 4.996488
(exit 0)

$ docker compose unpause ollama 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started\|Network\|Volume'
(exit 1)

$ curl -s -w '\n%{http_code} %{time_total}\n' http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
200 0.020748
(exit 0)

## Command 6
$ docker inspect -f '{{len .State.Health.Log}} {{.State.Health.Status}}' $(docker compose ps -q api)
5 healthy
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Request handled' | grep '"path": "/health"' | grep -o '"status": [0-9]*' | sort | uniq -c
      3 "status": 503
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Dependency down' | grep -c '"dependency": "ollama"'
3
(exit 0)

## Command 7
$ make help | grep 'make up'
make up                Create .env if missing, build the api image and start the stack, waiting until opensearch, ollama and the api are healthy
(exit 0)

## Final state
$ for i in $(seq 40); do h=$(docker compose ps --format '{{.Service}}={{.Health}}' | sort | tr '\n' ' '); echo "try $i: $h"; [ "$h" = 'api=healthy ollama=healthy opensearch=healthy ' ] && break; sleep 3; done
try 1: api=healthy ollama=unhealthy opensearch=healthy 
try 2: api=healthy ollama=unhealthy opensearch=healthy 
try 3: api=healthy ollama=healthy opensearch=healthy 
(exit 0)

$ make ps
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED              STATUS                        PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          About a minute ago   Up 43 seconds (healthy)       127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       7 hours ago          Up 24 seconds (healthy)       127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   7 hours ago          Up About a minute (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)
```

- **Command 1:** the test, `interval: 5s`, `timeout: 30s`, `retries: 3`,
  `start_period: 20m0s`, as planned.
- **Command 2:** `make up` returned with the api `Healthy`, the count is
  `1`, and `make ps` shows the api `(healthy)`. (AC4)
- **Command 3:** `200` with both up. (Epic AC)
- **Command 4:** `503` problem+json with `ollama` down and `opensearch` up;
  `200` within 4 s of the start. (AC4, epic AC)
- **Command 5:** `503` in 4.996 s with `ollama` down (between 4.5 and 8),
  then `200`. (AC2 on the real stack)
- **Command 6:** the compose check ran (Docker keeps the last five results;
  status `healthy`). There is no `200` request line for `/health`, though
  each curl's `200` and every compose check ran: those are at `DEBUG`. The
  three `503`s (command 4's curl, the loop's first try, command 5) each have
  one line, and three `Dependency down` lines name `ollama`.
- **Command 7:** the new `up` help line.

### Ollama's own health check

In every run, `make ps` showed ollama `unhealthy` for a short time after
the pause and unpause, and `healthy` again within about 10 to 60 s, with
nothing done. It happened before this change as well, so it isn't caused by
it. It is ollama's own check (`ollama list`, timeout 5 s), not the api's;
the api stayed `healthy` throughout. Because of it, the first after run's
final `docker compose up -d --wait` failed, and the final step became a
poll. At the end of the second run, all three services are `healthy`.

## Close-out

After the documentation fixes from review round 1 (README, design 8.7 and
the build-order table; no code changed):

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
58 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 58 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 600 items / 42 deselected / 558 selected

tests/component/test_app.py ....                                         [  0%]
tests/component/test_auth.py ..................                          [  3%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [ 10%]
tests/component/test_request_id.py ...........................           [ 15%]
tests/unit/test_asgi.py .......                                          [ 16%]
tests/unit/test_checks.py .............................................. [ 24%]
...............................................................          [ 35%]
tests/unit/test_config.py .............................................. [ 44%]
.............................................                            [ 52%]
tests/unit/test_dependencies.py .........                                [ 53%]
tests/unit/test_errors.py ..............                                 [ 56%]
tests/unit/test_health.py .....................                          [ 60%]
tests/unit/test_indices.py .........................                     [ 64%]
tests/unit/test_logging.py ...................                           [ 67%]
tests/unit/test_main.py .........                                        [ 69%]
tests/unit/test_middleware.py .......                                    [ 70%]
tests/unit/test_ollama.py ........                                       [ 72%]
tests/unit/test_pipelines.py .........                                   [ 73%]
tests/unit/test_redaction.py ........................................... [ 81%]
........................................................................ [ 94%]
...............                                                          [ 97%]
tests/unit/test_summary_model.py ................                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     830      0    192      0   100%

21 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 558 passed, 42 deselected in 24.37s ======================
(exit 0)
```
