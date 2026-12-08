---
date: "2026-12-08"
type: validation
ticket: "0035"
plan: meta/plans/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md
---

# 0035: OpenSearch Request Timeout and Retry Policy — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call, with stderr
merged into stdout. `$ cmd` is the command, then its output, then
`(exit N)` (the exit of the whole pipeline). `make` exits 2 when its recipe
fails; `grep` exits 1 when it finds nothing. `$S` is the session scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s35`).
No command reads or prints `.env`.

`$S/tries.py`, run inside the api container with OpenSearch stopped,
builds the client (`default`: `AsyncOpenSearch(hosts=[Settings().opensearch_url])`,
as `main.py` built it before; `factory`: `build_opensearch(Settings())`),
calls `cluster.health()` once, and prints every `opensearch` log record
(name, level, message, without the traceback) and the exception raised.

Where a line is marked *trimmed*, the `exception` field (the traceback,
identical on every line of the block) is shown as `"…"`; nothing else is
changed.

## Before (Phase 1, item 1)

Run before any file changed.

```
$ git status --porcelain; git branch --show-current
ticket/0035-opensearch-request-timeout-and-retry-policy
(exit 0)

$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
474/600 tests collected (126 deselected) in 5.60s
(exit 0)

$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
84/600 tests collected (516 deselected) in 5.08s
(exit 0)

$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
42/600 tests collected (558 deselected) in 4.94s
(exit 0)

$ make check 2>&1 | tail -12
tests/unit/test_runner.py ........                                       [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     868      0    188      0   100%

29 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 558 passed, 42 deselected in 27.73s ======================
(exit 0)
```

`make test-integration` on the untouched tree was not run separately: the
guard run below (Phase 1) is today's code plus the one new test, and
passed 43 of 43.

### Phase 3, blocks 1 and 2, before

```
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Startup check passed'
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Startup check passed", "timestamp": "2026-12-08T03:47:58.734457+00:00"}
(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)

$ grep -n "AsyncOpenSearch" app/main.py
7:from opensearchpy import AsyncOpenSearch
40:            AsyncOpenSearch(hosts=[settings.opensearch_url]) as opensearch,
(exit 0)

$ docker compose exec -T api python -c 'from opensearchpy import AsyncOpenSearch; from app.config import Settings; t = AsyncOpenSearch(hosts=[Settings().opensearch_url]).transport; print(t.max_retries, t.retry_on_timeout, t.kwargs, t.hosts)'
3 False {} [{'host': 'opensearch', 'port': 9200}]
(exit 0)
```

As expected: 3 retries, no `timeout` in `kwargs` (the 10 s default).

### Phase 3, block 3, before: first run

OpenSearch is restored by a `trap` on exit.

**Raw output not kept.** The second run below wrote to the same file and
replaced it, so no record of this run's output exists. The block first
shown here can't be checked, and its `docker compose ps` lines were a copy
of the second run's (see "Record corrections"); it has been removed. The
commands were the first six of the second run (`make up`, the stop, the
`/health` call with `X-Request-ID: probe-0035-before`, the two `grep`s on
its `opensearch` lines and the `grep` on its `Dependency down` line), then
the restore (`make up`, `/health`, `docker compose ps`). As first
recorded, the count was 0 and the reason `no answer within 5.0 s`. This
was a "before" check on the client as it was before the change, so it
can't be run again on today's code. The same hang on the first call after
the stop is in the "after" run, whose raw output is kept.

**Not 4.** The `/health` call made just after the stop got no answer
within the 5 s health timeout, so no try failed and opensearch-py logged
nothing. A diagnostic run (below) showed the name `opensearch` fails to
resolve at once in a fresh process. The likely cause is the running api's
aiohttp session: its DNS cache (10 s by default) still held the stopped
container's address, and a connection to an address that no longer exists
hangs instead of being refused. The same happened on the first call after
the stop in the "after" run. So the block was extended with the
in-container `tries.py` probe and a second `/health` call 15 s later,
after the cache entry expires, and run again.

Diagnostic (OpenSearch stopped, restored by a `trap`); the tracebacks
opensearch-py logs are cut to their last line (*trimmed*, marked `…`):

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose stop opensearch
 Container nevis-opensearch-1  Stopping
 Container nevis-opensearch-1  Stopped
(exit 0)

$ docker compose exec -T api python - < $S/diag.py
getaddrinfo gaierror [Errno -5] No address associated with hostname 0.02
opensearch WARNING GET http://opensearch:9200/_cluster/health [status:N/A request:0.017s]
… aiohttp.client_exceptions.ClientConnectorDNSError: Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname]
opensearch WARNING GET http://opensearch:9200/_cluster/health [status:N/A request:0.013s]
… ClientConnectorDNSError …
opensearch WARNING GET http://opensearch:9200/_cluster/health [status:N/A request:0.011s]
… ClientConnectorDNSError …
ConnectionError ConnectionError(Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname]) caused by: ClientConnectorDNSError(Cannot connect to host opensearch:9200 ssl:default [No addr 0.07
opensearch WARNING GET http://opensearch:9200/_cluster/health [status:N/A request:0.012s]
… ClientConnectorDNSError …
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ docker compose ps --format '{{.Name}} {{.Status}}'
nevis-api-1 Up 20 seconds (healthy)
nevis-ollama-1 Up About a minute (healthy)
nevis-opensearch-1 Up 46 seconds (healthy)
(exit 0)
```

### Phase 3, block 3, before: second run (extended)

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose stop opensearch
 Container nevis-opensearch-1  Stopping
 Container nevis-opensearch-1  Stopped
(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -H "X-Request-ID: probe-0035-before" http://127.0.0.1:8000/health
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is down","dependencies":{"opensearch":"down","ollama":"up"}}
HTTP 503
(exit 0)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-before"' | grep -c '"logger": "opensearch"'
4
(exit 0)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-before"' | grep '"logger": "opensearch"'
{"request_id": "probe-0035-before", "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/_cluster/health [status:N/A request:0.016s]", "exception": "…", "timestamp": "2026-12-08T03:53:15.268162+00:00"}
{"request_id": "probe-0035-before", "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/_cluster/health [status:N/A request:0.013s]", "exception": "…", "timestamp": "2026-12-08T03:53:15.291862+00:00"}
{"request_id": "probe-0035-before", "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/_cluster/health [status:N/A request:0.013s]", "exception": "…", "timestamp": "2026-12-08T03:53:15.309330+00:00"}
{"request_id": "probe-0035-before", "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/_cluster/health [status:N/A request:0.017s]", "exception": "…", "timestamp": "2026-12-08T03:53:15.330917+00:00"}
(exit 0)
```

(trimmed; each traceback ends in `ClientConnectorDNSError: Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname]`)

```
$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-before"' | grep 'Dependency down'
{"request_id": "probe-0035-before", "level": "WARNING", "logger": "app.services.health", "event": "Dependency down", "dependency": "opensearch", "reason": "ConnectionError: ConnectionError(Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname]) caused by: ClientConnectorDNSError(Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname])", "timestamp": "2026-12-08T03:53:15.335529+00:00"}
(exit 0)

$ docker compose exec -T api python - default < $S/tries.py
opensearch WARNING GET http://opensearch:9200/_cluster/health [status:N/A request:0.016s]
opensearch WARNING GET http://opensearch:9200/_cluster/health [status:N/A request:0.013s]
opensearch WARNING GET http://opensearch:9200/_cluster/health [status:N/A request:0.011s]
opensearch WARNING GET http://opensearch:9200/_cluster/health [status:N/A request:0.009s]
raised ConnectionError after 0.05 s
(exit 0)

$ docker compose exec -T api python - default < $S/tries.py | grep -c '^opensearch WARNING'
4
(exit 0)

$ sleep 15; curl -s -o /dev/null -w "HTTP %{http_code}\n" -H "X-Request-ID: probe-0035-before-2" http://127.0.0.1:8000/health
HTTP 503
(exit 0)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-before-2"' | grep -c '"logger": "opensearch"'
4
(exit 0)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-before-2"' | grep 'Dependency down'
{"request_id": "probe-0035-before-2", "level": "WARNING", "logger": "app.services.health", "event": "Dependency down", "dependency": "opensearch", "reason": "ConnectionError: ConnectionError(Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname]) caused by: ClientConnectorDNSError(Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname])", "timestamp": "2026-12-08T03:53:35.739539+00:00"}
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)

$ docker compose ps --format '{{.Name}} {{.Status}}'
nevis-api-1 Up 19 seconds (healthy)
nevis-ollama-1 Up 2 minutes (healthy)
nevis-opensearch-1 Up 46 seconds (healthy)
(exit 0)
```

Before: 4 `opensearch` lines per `/health` call and per call of the
default client (one try and three retries), as expected.

## Phase 1: the tests (red run)

Written: `tests/unit/test_config.py` (new default, value from the
environment, four invalid values), `tests/unit/test_opensearch.py` (new,
four tests), `tests/unit/test_main.py` (factory fixture, renamed test, new
default test), `tests/integration/test_startup_check.py` (new test).

```
$ git status --porcelain app/
(exit 0)

$ make test-unit 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed|error" 
collected 596 items / 2 errors / 127 deselected / 469 selected
ERROR tests/unit/test_main.py
ERROR tests/unit/test_opensearch.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 127 deselected, 2 errors in 6.86s =======================
(exit 2)

$ make lint 2>&1 | tail -4
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
77 files already formatted
(exit 0)

$ make typecheck 2>&1 | tail -25
docker compose run --rm tools mypy
tests/unit/test_opensearch.py:12: error: Module "app.bootstrap.opensearch" has no attribute "build_opensearch"  [attr-defined]
tests/unit/test_config.py:68: error: "Settings" has no attribute "opensearch_request_timeout_seconds"; maybe "opensearch_startup_timeout_seconds"?  [attr-defined]
tests/unit/test_main.py:14: error: Module "app.bootstrap.opensearch" has no attribute "build_opensearch"  [attr-defined]
tests/unit/test_main.py:87: error: Unexpected keyword argument "opensearch_factory" for "create_app"  [call-arg]
tests/unit/test_main.py:87: note: "create_app" defined in "app.main"
tests/unit/test_main.py:102: error: Unexpected keyword argument "opensearch_factory" for "create_app"  [call-arg]
tests/unit/test_main.py:102: note: "create_app" defined in "app.main"
tests/unit/test_main.py:117: error: Unexpected keyword argument "opensearch_factory" for "create_app"  [call-arg]
tests/unit/test_main.py:117: note: "create_app" defined in "app.main"
tests/unit/test_main.py:135: error: Unexpected keyword argument "opensearch_factory" for "create_app"  [call-arg]
tests/unit/test_main.py:135: note: "create_app" defined in "app.main"
tests/unit/test_main.py:151: error: Unexpected keyword argument "opensearch_factory" for "create_app"  [call-arg]
tests/unit/test_main.py:151: note: "create_app" defined in "app.main"
tests/unit/test_main.py:164: error: Unexpected keyword argument "opensearch_factory" for "create_app"  [call-arg]
tests/unit/test_main.py:164: note: "create_app" defined in "app.main"
Found 9 errors in 3 files (checked 77 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)

$ make test-component 2>&1 | tail -2

make: *** [Makefile:71: test-component] Error 2
(exit 2)
```

`test_main.py` and `test_opensearch.py` import `build_opensearch`, which
doesn't exist yet, so both modules fail at collection, and pytest
collects every module before it deselects by marker: the whole session
stops, `make test-component` included. A second script first ran
`make test-component` again, without the flag, to show why:

```
$ make test-component 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed|error|Interrupted"
collected 596 items / 2 errors / 512 deselected / 84 selected
ERROR tests/unit/test_main.py
ERROR tests/unit/test_opensearch.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 512 deselected, 2 errors in 6.11s =======================
(exit 2)
```

Then, in the same script, with `--continue-on-collection-errors`, to
show what fails and that the rest passes:

```
$ docker compose run --rm -T tools pytest -m unit --continue-on-collection-errors 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed|error"
collected 596 items / 2 errors / 127 deselected / 469 selected
tests/unit/test_errors.py ..............                                 [ 51%]
                    # this is the current error
ERROR tests/unit/test_main.py
ERROR tests/unit/test_opensearch.py
FAILED tests/unit/test_config.py::test_defaults_follow_the_design - Assertion...
FAILED tests/unit/test_config.py::test_values_come_from_the_environment - Att...
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[0-OPENSEARCH_REQUEST_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[-1-OPENSEARCH_REQUEST_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[inf-OPENSEARCH_REQUEST_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_rejects_a_timeout_that_is_not_positive_and_finite[nan-OPENSEARCH_REQUEST_TIMEOUT_SECONDS]
FAILED tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default
=========== 7 failed, 462 passed, 127 deselected, 2 errors in 17.58s ===========
(exit 1)

$ docker compose run --rm -T tools pytest -m component --continue-on-collection-errors 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed|error"
collected 596 items / 2 errors / 512 deselected / 84 selected
tests/component/test_errors.py ........................                  [ 54%]
ERROR tests/unit/test_main.py
ERROR tests/unit/test_opensearch.py
================= 84 passed, 512 deselected, 2 errors in 8.93s =================
(exit 1)
```

Red as planned: the seven `test_config.py` failures, and the two modules
whose import of `build_opensearch` fails (every test in them, 14 tests:
4 + 10). The grep's `# this is the current error` line is pytest source
in a traceback. The other 462 unit tests and the 84 component tests pass;
lint passes; mypy fails only on `build_opensearch`,
`opensearch_request_timeout_seconds` and `opensearch_factory`.

### The guard: integration on today's code

The same collection errors stop `make test-integration`, so its recipe
was run by hand with `--continue-on-collection-errors` (`$TC` is
`docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml`
in the script; shown expanded):

```
$ docker compose run --rm -T tools pytest -m integration --collect-only -q --continue-on-collection-errors 2>&1 | tail -1

(exit 1)

$ docker volume create nevis-test-ollama-models >/dev/null; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama >/dev/null 2>&1 && docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm -T tools pytest -m integration --continue-on-collection-errors 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|error|test_startup_check'; status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v >/dev/null 2>&1; exit $status
collected 596 items / 2 errors / 553 deselected / 43 selected
tests/integration/test_startup_check.py ..                               [ 93%]
ERROR tests/unit/test_main.py
ERROR tests/unit/test_opensearch.py
=========== 43 passed, 553 deselected, 2 errors in 90.14s (0:01:30) ============
(exit 1)
```

43 integration tests pass on today's code, the new one included; exit 1
comes from the two unit modules' collection errors only. The
`--collect-only` count printed an empty last line, exit 1, for the same
reason; the count is the `43 selected` above.

## Phase 2: the code and the docs

```
$ make check 2>&1 | grep -vE "^tests/|^docker compose run|^$" | tail -20
Success: no issues found in 77 source files
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 610 items / 43 deselected / 567 selected
.................................................                        [ 53%]
........................................................................ [ 95%]
...............                                                          [ 98%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________
Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     874      0    188      0   100%
29 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 567 passed, 43 deselected in 29.62s ======================
(exit 0)

$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
483/610 tests collected (127 deselected) in 4.59s
(exit 0)

$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
84/610 tests collected (526 deselected) in 5.66s
(exit 0)

$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/610 tests collected (567 deselected) in 4.64s
(exit 0)

$ grep -rn "AsyncOpenSearch(" app
app/bootstrap/opensearch.py:9:    return AsyncOpenSearch(
(exit 0)

$ grep -rn "monkeypatch.setattr(main" tests
(exit 1)

$ grep -n OPENSEARCH_REQUEST_TIMEOUT_SECONDS .env.example README.md meta/research/2026-12-01-search-api-architecture.md
.env.example:4:OPENSEARCH_REQUEST_TIMEOUT_SECONDS=15
README.md:244:OpenSearch request is also bounded by `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`;
README.md:291:   `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (default 15). The OpenSearch client
meta/research/2026-12-01-search-api-architecture.md:180:  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`. A one-shot call between the waits
meta/research/2026-12-01-search-api-architecture.md:263:- OpenSearch requests are bounded by `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`
meta/research/2026-12-01-search-api-architecture.md:1043:  and `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` as its timeout (0035). Once the
meta/research/2026-12-01-search-api-architecture.md:1290:| `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` | `15` | Timeout for each OpenSearch request, at startup and during requests. No transport retries. 0032: the slowest worst-case create took 3.93 s; × 3, rounded up to a multiple of 5 |
meta/research/2026-12-01-search-api-architecture.md:1539:    `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`) and the api's own start. `opensearch`
meta/research/2026-12-01-search-api-architecture.md:1749:- A document save that times out (`OPENSEARCH_REQUEST_TIMEOUT_SECONDS`) is
(exit 0)

$ make test-integration 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed|error|test_startup_check"
tests/integration/test_startup_check.py ..                               [ 93%]
================ 43 passed, 567 deselected in 89.14s (0:01:29) =================
(exit 0)
```

`make check` passes (lint ran first; its lines start with
`docker compose run` or are hidden by the `tail`, and `make` stops on a
lint failure). Counts 483, 84, 43. The grep lists the `.env.example`
line, the README's Health (244) and Startup check (291) sections, and the
design's 1.2 (180), 1.3 (263), 6.2 (1043), 6.7 (1290) and 8.3 (1539);
1749 (8.7) was there before this ticket.

## Phase 3: after

### Blocks 1 and 2, first run

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Startup check passed'
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Startup check passed", "timestamp": "2026-12-08T04:05:19.893093+00:00"}
(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/health
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is down","dependencies":{"opensearch":"down","ollama":"up"}}
HTTP 503
(exit 0)

$ grep -rn "AsyncOpenSearch" app/main.py app/bootstrap/opensearch.py
app/main.py:7:from opensearchpy import AsyncOpenSearch
app/main.py:37:    opensearch_factory: Callable[[Settings], AsyncOpenSearch] = build_opensearch,
app/bootstrap/opensearch.py:1:from opensearchpy import AsyncOpenSearch
app/bootstrap/opensearch.py:8:def build_opensearch(settings: Settings) -> AsyncOpenSearch:
app/bootstrap/opensearch.py:9:    return AsyncOpenSearch(
(exit 0)

$ docker compose exec -T api python -c 'from app.bootstrap.opensearch import build_opensearch; from app.config import Settings; t = build_opensearch(Settings()).transport; print(t.max_retries, t.retry_on_timeout, t.kwargs, t.hosts)'
0 False {'timeout': 15.0} [{'host': 'opensearch', 'port': 9200}]
(exit 0)
```

The `503` is the README's known limitation: OpenSearch had just been
restarted (the WSL VM had stopped while idle after the integration run),
and the model read `DEPLOYED` for `make up` before ML Commons redeployed
it. That api container's log was replaced by the next `make up`, but the
same `503` after block 3's restore below was logged as `NotReady:
embedding model DEPLOYING` (see "Settling"). Blocks 1 and 2 were run again
once the stack had settled.

### Block 3, after

```
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose stop opensearch
 Container nevis-opensearch-1  Stopping
 Container nevis-opensearch-1  Stopped
(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" -H "X-Request-ID: probe-0035-after" http://127.0.0.1:8000/health
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is down","dependencies":{"opensearch":"down","ollama":"up"}}
HTTP 503
(exit 0)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-after"' | grep -c '"logger": "opensearch"'
0
(exit 1)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-after"' | grep '"logger": "opensearch"'
(exit 1)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-after"' | grep 'Dependency down'
{"request_id": "probe-0035-after", "level": "WARNING", "logger": "app.services.health", "event": "Dependency down", "dependency": "opensearch", "reason": "no answer within 5.0 s", "timestamp": "2026-12-08T04:05:48.186498+00:00"}
(exit 0)

$ docker compose exec -T api python - factory < $S/tries.py
opensearch WARNING GET http://opensearch:9200/_cluster/health [status:N/A request:0.022s]
raised ConnectionError after 0.02 s
(exit 0)

$ docker compose exec -T api python - factory < $S/tries.py | grep -c '^opensearch WARNING'
1
(exit 0)

$ sleep 15; curl -s -o /dev/null -w "HTTP %{http_code}\n" -H "X-Request-ID: probe-0035-after-2" http://127.0.0.1:8000/health
HTTP 503
(exit 0)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-after-2"' | grep -c '"logger": "opensearch"'
1
(exit 0)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0035-after-2"' | grep 'Dependency down'
{"request_id": "probe-0035-after-2", "level": "WARNING", "logger": "app.services.health", "event": "Dependency down", "dependency": "opensearch", "reason": "ConnectionError: ConnectionError(Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname]) caused by: ClientConnectorDNSError(Cannot connect to host opensearch:9200 ssl:default [No address associated with hostname])", "timestamp": "2026-12-08T04:06:08.336261+00:00"}
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/health
{"type":"about:blank","title":"Service Unavailable","status":503,"detail":"A dependency is down","dependencies":{"opensearch":"down","ollama":"up"}}
HTTP 503
(exit 0)

$ docker compose ps --format '{{.Name}} {{.Status}}'
nevis-api-1 Up 8 seconds (healthy)
nevis-ollama-1 Up 2 minutes (healthy)
nevis-opensearch-1 Up 35 seconds (healthy)
(exit 0)
```

After: 1 `opensearch` line for the client and for the `/health` call made
once the stale address had expired (`-2`), against 4 before. The first
call after the stop hung past the 5 s health timeout, as first recorded
for the first "before" run, whose output wasn't kept (same likely cause). The `503` right after the restore is the
known limitation, below.

### Settling

```
$ docker compose logs --no-log-prefix api | grep 'Dependency down' | sed 's/"timestamp".*//' | sort | uniq -c
      1 {"request_id": "852b753f-b55c-4d75-8f01-6a67c04776f3", "level": "WARNING", "logger": "app.services.health", "event": "Dependency down", "dependency": "opensearch", "reason": "NotReady: embedding model DEPLOYING", 
      1 {"request_id": "ddbe1146-89d8-4616-a841-ad520ab57c05", "level": "WARNING", "logger": "app.services.health", "event": "Dependency down", "dependency": "opensearch", "reason": "NotReady: embedding model DEPLOYING", 
(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)

$ docker compose ps --format '{{.Name}} {{.Status}}'
nevis-api-1 Up 19 seconds (healthy)
nevis-ollama-1 Up 2 minutes (healthy)
nevis-opensearch-1 Up 46 seconds (healthy)
(exit 0)
```

### Blocks 1 and 2, second run

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Startup check passed'
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Startup check passed", "timestamp": "2026-12-08T04:07:15.346551+00:00"}
(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)

$ grep -rn "AsyncOpenSearch" app/main.py app/bootstrap/opensearch.py
app/main.py:7:from opensearchpy import AsyncOpenSearch
app/main.py:37:    opensearch_factory: Callable[[Settings], AsyncOpenSearch] = build_opensearch,
app/bootstrap/opensearch.py:1:from opensearchpy import AsyncOpenSearch
app/bootstrap/opensearch.py:8:def build_opensearch(settings: Settings) -> AsyncOpenSearch:
app/bootstrap/opensearch.py:9:    return AsyncOpenSearch(
(exit 0)

$ docker compose exec -T api python -c 'from app.bootstrap.opensearch import build_opensearch; from app.config import Settings; t = build_opensearch(Settings()).transport; print(t.max_retries, t.retry_on_timeout, t.kwargs, t.hosts)'
0 False {'timeout': 15.0} [{'host': 'opensearch', 'port': 9200}]
(exit 0)
```

As expected: the startup check passes, `/health` is `200`, and the
running api's client has `max_retries` 0, `retry_on_timeout` False and a
15 s timeout. `main.py` imports `AsyncOpenSearch` only for the type.

## End state

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ make ps 2>&1 | grep -E 'nevis-' | awk '{print $1}'; docker compose ps --format '{{.Name}} {{.Status}}'
nevis-api-1
nevis-ollama-1
nevis-opensearch-1
nevis-api-1 Up 15 seconds (healthy)
nevis-ollama-1 Up 57 seconds (healthy)
nevis-opensearch-1 Up 57 seconds (healthy)
(exit 0)

$ curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)

$ git status --porcelain
 M .env.example
 M README.md
 M app/bootstrap/opensearch.py
 M app/config.py
 M app/main.py
 M meta/research/2026-12-01-search-api-architecture.md
 M tests/integration/conftest.py
 M tests/integration/test_startup_check.py
 M tests/unit/test_config.py
 M tests/unit/test_main.py
?? meta/validations/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md
?? tests/unit/test_opensearch.py
(exit 0)
```

Every service is healthy.

## Record corrections (review round 1)

Every block above was compared with the raw output its script wrote
(`baseline`, `p3_12_before`, `p3_3_before`, `diag`, `red`, `red2`,
`guard`, `green`, `p3_12_after`, `p3_3_after`, `settle`, `p3_12_after2`
and `final`, each `.out` in `$S`).

- **Block 3, before: first run.** No raw output exists: the second run
  wrote to the same file. The `docker compose ps` lines shown were the
  second run's, copied. The block was removed and replaced by a note
  saying so. It can't be run again, since it measured the client as it
  was before the change.
- **Block 3, before: second run** and **Settling.** Both `ps` outputs
  match their raw files (`p3_3_before.out`, about 03:54, and `settle.out`,
  about 04:07). They are the same text: in both, `make up` had just
  restored OpenSearch (46 s) and recreated the api (19 s), and Ollama had
  been up 2 minutes after the WSL VM restarted. The diagnostic's `ps` at
  about 03:51 shows Ollama `Up About a minute`. Unchanged.
- **Diagnostic.** The block left out the `make up` and the stop before the
  probe and the `ps` after the restore. Added from `diag.out`.
- **Phase 1, the second `make test-component`** (review minor 6). It ran
  without `--continue-on-collection-errors`, but sat under the sentence
  about running again with it. It now has its own block and label.
- **The guard.** The block left out the `--collect-only` run, which
  printed an empty line, exit 1. Added. The script also first stopped an
  earlier integration run (`pkill`, then `down -v`, not through `run`);
  that run's output wasn't kept.
- **End state.** The block left out `git status --porcelain`. Added.

Every other block matches its raw file, apart from the declared trims.

## Review round 1 fixes

Changed: `README.md` (Health: the `start_period` sentence names the
request timeout as in design 8.3; Startup check: "failed attempts", and a
paragraph after the list saying the one-shot calls stop the start on a
single transient error and `make up` again resumes), design 8.7 (the
stale-address hang as a known limit), the plan (Phase 1's ticked items
note how they actually ran), and
`tests/integration/test_startup_check.py`: the empty-cluster test counts
only the `Set cluster setting` line for `action.auto_create_index`, which
its fixture clears, so it no longer depends on an earlier test having set
`plugins.ml_commons.only_run_on_ml_node`. The second start still expects
no line starting `Created` or `Set cluster setting`; other change lines
(`Rewrote cluster setting`, `Registering`, `Deploying`, `Pulling`) aren't
checked there.

`$S` is now `/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/r1`.
"Alone" runs the `test-integration` recipe on a fresh test stack with
`pytest -m integration <args>`.

Before the test change (`alone_before.out`):

```
$ git status --porcelain tests/
(exit 0)

$ docker volume create nevis-test-ollama-models >/dev/null; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama >/dev/null 2>&1 && docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm -T tools pytest -m integration tests/integration/test_startup_check.py -k empty_cluster 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|error|^E  .*(Set|Created)|test_startup_check'; status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v >/dev/null 2>&1; exit $status
tests/integration/test_startup_check.py F                                [100%]
_____ test_startup_check_passes_on_an_empty_cluster_and_on_a_second_start ______
    async def test_startup_check_passes_on_an_empty_cluster_and_on_a_second_start(
        assert "Startup check passed" in first
E       AssertionError: assert [['Set', 'clu...nts-v1'], ...] == [['Set', 'clu...ocuments-v1']]
E         At index 1 diff: ['Set', 'cluster', 'setting'] != ['Created', 'ingest', 'pipeline']
E         Left contains one more item: ['Created', 'index', 'documents-v1']
tests/integration/test_startup_check.py:45: AssertionError
INFO     app.bootstrap.runner:runner.py:95 Startup check passed
INFO     app.bootstrap.runner:runner.py:95 Startup check passed
FAILED tests/integration/test_startup_check.py::test_startup_check_passes_on_an_empty_cluster_and_on_a_second_start
======================= 1 failed, 1 deselected in 44.96s =======================
(exit 1)

$ docker volume create nevis-test-ollama-models >/dev/null; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama >/dev/null 2>&1 && docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm -T tools pytest -m integration tests/integration/test_startup_check.py 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|error|^E  .*(Set|Created)|test_startup_check'; status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v >/dev/null 2>&1; exit $status
tests/integration/test_startup_check.py ..                               [100%]
============================== 2 passed in 46.17s ==============================
(exit 0)
```

Alone on a fresh cluster, the empty-cluster test fails on the extra
`only_run_on_ml_node` line, as the review said. Run as the whole file, the
healthy-cluster test sets it first and both pass.

After all the changes (`after.out`):

```
$ git status --porcelain
 M README.md
 M meta/plans/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/validations/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md
 M tests/integration/test_startup_check.py
(exit 0)

$ docker volume create nevis-test-ollama-models >/dev/null; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama >/dev/null 2>&1 && docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm -T tools pytest -m integration tests/integration/test_startup_check.py -k empty_cluster 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|error|^E  .*(Set|Created)|test_startup_check'; status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v >/dev/null 2>&1; exit $status
tests/integration/test_startup_check.py .                                [100%]
======================= 1 passed, 1 deselected in 44.86s =======================
(exit 0)

$ docker volume create nevis-test-ollama-models >/dev/null; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama >/dev/null 2>&1 && docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm -T tools pytest -m integration tests/integration/test_startup_check.py 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|error|^E  .*(Set|Created)|test_startup_check'; status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v >/dev/null 2>&1; exit $status
tests/integration/test_startup_check.py ..                               [100%]
============================== 2 passed in 46.24s ==============================
(exit 0)

$ make check 2>&1 | grep -vE "^tests/|^docker compose run|^$" | tail -12
collected 610 items / 43 deselected / 567 selected
.................................................                        [ 53%]
........................................................................ [ 95%]
...............                                                          [ 98%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________
Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     874      0    188      0   100%
29 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 567 passed, 43 deselected in 31.78s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed|error|test_startup_check"
tests/integration/test_startup_check.py ..                               [ 93%]
================ 43 passed, 567 deselected in 83.07s (0:01:23) =================
(exit 0)
```

The empty-cluster test now passes alone on a fresh cluster, as the whole
file, and in the suite. `make check` exits 0, so lint and typecheck
passed before the tests (`make` stops at the first failing target).

## Close-out

After review round 2's documentation fixes (README, design 8.7 and this
record; no code or test changed). Output in `close35.out` in the
scratchpad.

```
$ make check 2>&1 | grep -vE "^tests/|^docker compose run|^$" | tail -12
collected 610 items / 43 deselected / 567 selected
.................................................                        [ 53%]
........................................................................ [ 95%]
...............                                                          [ 98%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________
Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     874      0    188      0   100%
29 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 567 passed, 43 deselected in 30.62s ======================
(exit 0)
```
