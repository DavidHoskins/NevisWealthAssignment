---
date: "2026-12-08"
type: validation
ticket: "0036"
plan: meta/plans/2026-12-08-0036-request-body-limit-and-route-guards.md
---

# 0036: Request Body Limit and Route Guards — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call, with stderr
merged into stdout. `$ cmd` is the command, then its output, then
`(exit N)` (the exit of the whole pipeline). `make` exits 2 when its recipe
fails; `grep`, `diff` and `cmp` exit 1 on no match or a difference. `$S` is
the session scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s36`).
No command reads or prints `.env`.

**Recording.** Each command was run by a helper that writes `$ cmd`, the
merged output and `(exit N)` to its own new file, `$S/out/NN-<name>.txt`,
and refuses to overwrite one that exists (`$S/lib.sh`). Every block below
is pasted from the file named above it, unchanged unless marked *trimmed*.
Where a command's own pipe (`tail`, `grep`) shortens its output, that is
part of the command and shown in it. A rerun has a new number.

## Before (Phase 1, item 1)

Run before any file changed.

`$S/out/01-git-status.txt`

```
$ git status --porcelain; git branch --show-current
ticket/0036-request-body-limit-and-route-guards
(exit 0)
```

`$S/out/02-collect-unit.txt`, `03-collect-component.txt`,
`04-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
483/610 tests collected (127 deselected) in 5.03s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
84/610 tests collected (526 deselected) in 4.54s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/610 tests collected (567 deselected) in 4.83s
(exit 0)
```

`$S/out/05-make-check.txt`

```
$ make check 2>&1 | tail -15
tests/unit/test_redaction.py ........................................... [ 83%]
........................................................................ [ 95%]
...............                                                          [ 98%]
tests/unit/test_runner.py ........                                       [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     874      0    188      0   100%

29 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 567 passed, 43 deselected in 27.13s ======================
(exit 0)
```

### Phase 3, blocks 1 and 2, before

`$S/out/06-bodies.txt` (the test bodies, made in WSL)

```
$ head -c 262144 /dev/zero | tr "\0" x > $S/at.bin && head -c 262145 /dev/zero | tr "\0" x > $S/over.bin && wc -c $S/at.bin $S/over.bin
262144 /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s36/at.bin
262145 /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s36/over.bin
524289 total
(exit 0)
```

`$S/out/07-before-make-up.txt`, `08-before-health.txt`

```
$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)
$ curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)
```

`$S/out/09-before-over-cl.txt` (the body is also in
`10-before-over-cl-body.txt`, written by `curl -o`)

```
$ curl -s -D - -o $S/out/10-before-over-cl-body.txt -X POST --data-binary @$S/over.bin -H "Content-Type: application/json" -H "X-Request-ID: probe-0036-before-cl" http://127.0.0.1:8000/health; echo "--- body:"; cat $S/out/10-before-over-cl-body.txt; echo
HTTP/1.1 405 Method Not Allowed
date: Tue, 08 Dec 2026 04:59:09 GMT
server: uvicorn
allow: GET
content-length: 94
content-type: application/problem+json
x-request-id: probe-0036-before-cl

--- body:
{"type":"about:blank","title":"Method Not Allowed","status":405,"detail":"Method Not Allowed"}
(exit 0)
```

`$S/out/11-before-at.txt` (body also in `12-before-at-body.txt`)

```
$ curl -s -D - -o $S/out/12-before-at-body.txt -X POST --data-binary @$S/at.bin -H "Content-Type: application/json" -H "X-Request-ID: probe-0036-before-at" http://127.0.0.1:8000/health; echo "--- body:"; cat $S/out/12-before-at-body.txt; echo
HTTP/1.1 405 Method Not Allowed
date: Tue, 08 Dec 2026 04:59:09 GMT
server: uvicorn
allow: GET
content-length: 94
content-type: application/problem+json
x-request-id: probe-0036-before-at

--- body:
{"type":"about:blank","title":"Method Not Allowed","status":405,"detail":"Method Not Allowed"}
(exit 0)
```

`$S/out/13-before-over-chunked.txt` (body also in
`14-before-over-chunked-body.txt`)

```
$ curl -s -D - -o $S/out/14-before-over-chunked-body.txt -X POST --data-binary @$S/over.bin -H "Content-Type: application/json" -H "Transfer-Encoding: chunked" -H "X-Request-ID: probe-0036-before-chunked" http://127.0.0.1:8000/health; echo "--- body:"; cat $S/out/14-before-over-chunked-body.txt; echo
HTTP/1.1 405 Method Not Allowed
date: Tue, 08 Dec 2026 04:59:09 GMT
server: uvicorn
allow: GET
content-length: 94
content-type: application/problem+json
x-request-id: probe-0036-before-chunked

--- body:
{"type":"about:blank","title":"Method Not Allowed","status":405,"detail":"Method Not Allowed"}
(exit 0)
```

`$S/out/15-before-logs.txt`

```
$ docker compose logs --no-log-prefix api | grep probe-0036-before
{"request_id": "probe-0036-before-cl", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/health", "status": 405, "duration_ms": 1.06, "timestamp": "2026-12-08T04:59:10.178903+00:00"}
{"request_id": "probe-0036-before-at", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/health", "status": 405, "duration_ms": 0.61, "timestamp": "2026-12-08T04:59:10.279969+00:00"}
{"request_id": "probe-0036-before-chunked", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/health", "status": 405, "duration_ms": 0.36, "timestamp": "2026-12-08T04:59:10.345213+00:00"}
(exit 0)
```

As expected: `405`, `405`, `405`, each logged once with its ID.

`$S/out/16-before-settings-zero.txt`, `17-before-settings-default.txt`,
`18-before-env-example.txt`

```
$ docker compose run --rm --no-deps -T -e API_KEYS=probe-key-0036 -e REQUEST_BODY_MAX_BYTES=0 api python -c "from app.config import Settings; print(Settings().model_dump().get('request_body_max_bytes'))"
None
(exit 0)
$ docker compose run --rm --no-deps -T -e API_KEYS=probe-key-0036 api python -c "from app.config import Settings; print(Settings().model_dump().get('request_body_max_bytes'))"
None
(exit 0)
$ grep -n REQUEST_BODY_MAX_BYTES .env.example
(exit 1)
```

As expected: the variable is ignored, and `.env.example` doesn't have it.

## Phase 1: the red run

### First run (files 19 to 25)

The first red run (`$S/out/19` to `24`) showed two problems in the new
allowlist test itself, not in the plan's expected failures: ruff's
`SIM300` (Yoda condition) and `E501` on it, and mypy's `Need type
annotation for "expected"` (`24-red-typecheck.txt`). The full lint output:

`$S/out/25-red-lint-full.txt`

```
$ make lint 2>&1
docker compose run --rm tools ruff check
SIM300 [*] Yoda condition detected
  --> tests/component/test_app.py:47:12
   |
45 |     }
46 |
47 |     assert OPEN_OPERATIONS <= set(operations)
   |            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
48 |     for key, operation in operations.items():
49 |         expected: list[dict[str, list[str]]] | None = None if key in OPEN_OPERATIONS else [{"ApiKey": []}]
   |
help: Rewrite as `set(operations) >= OPEN_OPERATIONS`
   |
46 |
   -     assert OPEN_OPERATIONS <= set(operations)
47 +     assert set(operations) >= OPEN_OPERATIONS
48 |     for key, operation in operations.items():
   |

E501 Line too long (106 > 100)
  --> tests/component/test_app.py:49:101
   |
47 |     assert OPEN_OPERATIONS <= set(operations)
48 |     for key, operation in operations.items():
49 |         expected: list[dict[str, list[str]]] | None = None if key in OPEN_OPERATIONS else [{"ApiKey": []}]
   |                                                                                                     ^^^^^^
50 |         assert operation.get("security") == expected, key
   |

Found 2 errors.
[*] 1 fixable with `--fix`.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

(Line 49 shows a first attempt at the mypy fix, made between files 24 and
25.) The test now reads `set(operations) >= OPEN_OPERATIONS` and uses a
typed module constant `KEYED`; its meaning is unchanged. Everything was then
run again.

### Second run (files 26 to 33)

`$S/out/26-red-app-status.txt`

```
$ git status --porcelain app/ .env.example; echo "---"; git status --porcelain
---
 M tests/component/test_app.py
 M tests/unit/test_config.py
 M tests/unit/test_errors.py
 M tests/unit/test_middleware.py
?? tests/component/test_body_limit.py
(exit 0)
```

Nothing under `app/` or in `.env.example` changed.

`$S/out/27-red-test-unit.txt`

```
$ make test-unit 2>&1 | tail -8
    from app.api.middleware import ContentLengthLimitMiddleware, RequestIdMiddleware
E   ImportError: cannot import name 'ContentLengthLimitMiddleware' from 'app.api.middleware' (/app/app/api/middleware.py)
=========================== short test summary info ============================
ERROR tests/unit/test_middleware.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================= 145 deselected, 1 error in 5.85s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)
```

`$S/out/28-red-unit-continue.txt`. The `grep` pattern `passed` also
matches the five `test_api_keys_passed_directly_…` failure headers and
their `def` lines (the first ten lines); they are part of the file.

```
$ docker compose run --rm -T tools pytest -m unit --continue-on-collection-errors -q 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed"
___ test_api_keys_passed_directly_are_checked_like_the_environment[no-keys] ____
    def test_api_keys_passed_directly_are_checked_like_the_environment(
____ test_api_keys_passed_directly_are_checked_like_the_environment[empty] _____
    def test_api_keys_passed_directly_are_checked_like_the_environment(
____ test_api_keys_passed_directly_are_checked_like_the_environment[space] _____
    def test_api_keys_passed_directly_are_checked_like_the_environment(
__ test_api_keys_passed_directly_are_checked_like_the_environment[non-ascii] ___
    def test_api_keys_passed_directly_are_checked_like_the_environment(
_ test_api_keys_passed_directly_are_checked_like_the_environment[good-and-empty] _
    def test_api_keys_passed_directly_are_checked_like_the_environment(
ERROR tests/unit/test_middleware.py
FAILED tests/unit/test_config.py::test_defaults_follow_the_design - Assertion...
FAILED tests/unit/test_config.py::test_values_come_from_the_environment - Att...
FAILED tests/unit/test_config.py::test_rejects_a_body_limit_that_is_not_a_positive_integer[0]
FAILED tests/unit/test_config.py::test_rejects_a_body_limit_that_is_not_a_positive_integer[-1]
FAILED tests/unit/test_config.py::test_rejects_a_body_limit_that_is_not_a_positive_integer[1.5]
FAILED tests/unit/test_config.py::test_rejects_a_body_limit_that_is_not_a_positive_integer[abc]
FAILED tests/unit/test_config.py::test_rejects_a_body_limit_that_is_not_a_positive_integer[]
FAILED tests/unit/test_config.py::test_api_keys_passed_directly_are_checked_like_the_environment[no-keys]
FAILED tests/unit/test_config.py::test_api_keys_passed_directly_are_checked_like_the_environment[empty]
FAILED tests/unit/test_config.py::test_api_keys_passed_directly_are_checked_like_the_environment[space]
FAILED tests/unit/test_config.py::test_api_keys_passed_directly_are_checked_like_the_environment[non-ascii]
FAILED tests/unit/test_config.py::test_api_keys_passed_directly_are_checked_like_the_environment[good-and-empty]
FAILED tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default
FAILED tests/unit/test_errors.py::test_the_413_title_follows_rfc_9110 - Asser...
14 failed, 473 passed, 145 deselected, 1 error in 17.19s
(exit 1)
```

As planned: exactly the expected 14, plus `test_middleware.py` at
collection; every other unit test passes.

`$S/out/29-red-test-component.txt`

```
$ make test-component 2>&1 | tail -8
    from app.api.middleware import ContentLengthLimitMiddleware, RequestIdMiddleware
E   ImportError: cannot import name 'ContentLengthLimitMiddleware' from 'app.api.middleware' (/app/app/api/middleware.py)
=========================== short test summary info ============================
ERROR tests/unit/test_middleware.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================= 530 deselected, 1 error in 5.99s =======================

make: *** [Makefile:71: test-component] Error 2
(exit 2)
```

Not in the plan: pytest collects every test file before it deselects by
marker, so the unit file's import error stops `make test-component` too.
The component suite is shown with `--continue-on-collection-errors`:

`$S/out/30-red-component-continue.txt`

```
$ docker compose run --rm -T tools pytest -m component --continue-on-collection-errors -q 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed"
ERROR tests/unit/test_middleware.py
FAILED tests/component/test_body_limit.py::test_a_body_over_the_limit_returns_413_and_the_route_never_runs[no-key-content-length]
FAILED tests/component/test_body_limit.py::test_a_body_over_the_limit_returns_413_and_the_route_never_runs[no-key-chunked]
FAILED tests/component/test_body_limit.py::test_a_body_over_the_limit_returns_413_and_the_route_never_runs[key-content-length]
FAILED tests/component/test_body_limit.py::test_a_body_over_the_limit_returns_413_and_the_route_never_runs[key-chunked]
FAILED tests/component/test_body_limit.py::test_the_413_comes_before_415_and_400[text-plain-content-length]
FAILED tests/component/test_body_limit.py::test_the_413_comes_before_415_and_400[text-plain-chunked]
FAILED tests/component/test_body_limit.py::test_the_413_comes_before_415_and_400[malformed-json-content-length]
FAILED tests/component/test_body_limit.py::test_the_413_comes_before_415_and_400[malformed-json-chunked]
FAILED tests/component/test_body_limit.py::test_a_declared_length_over_the_limit_is_refused_before_routing[route-without-a-body]
FAILED tests/component/test_body_limit.py::test_a_declared_length_over_the_limit_is_refused_before_routing[unknown-path]
FAILED tests/component/test_body_limit.py::test_the_413_is_on_the_request_line[content-length]
FAILED tests/component/test_body_limit.py::test_the_413_is_on_the_request_line[chunked]
FAILED tests/component/test_body_limit.py::test_the_openapi_schema_documents_the_413_on_operations_with_a_body
13 failed, 89 passed, 530 deselected, 1 error in 11.17s
(exit 1)
```

As planned: 13 failures, all in `test_body_limit.py`. The 89 passing are
the 84 existing tests, the four at-limit tests and the allowlist guard.

`$S/out/31-red-guard.txt` (the guard on today's code)

```
$ docker compose run --rm -T tools pytest --continue-on-collection-errors -q "tests/component/test_app.py::test_every_operation_but_the_open_ones_needs_the_api_key" 2>&1 | tail -3
.                                                                        [100%]
1 passed in 0.34s
(exit 0)
```

`$S/out/32-red-lint.txt`

```
$ make lint 2>&1
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
78 files already formatted
(exit 0)
```

`$S/out/33-red-typecheck.txt`

```
$ make typecheck 2>&1
docker compose run --rm tools mypy
tests/unit/test_middleware.py:6: error: Module "app.api.middleware" has no attribute "ContentLengthLimitMiddleware"  [attr-defined]
tests/unit/test_config.py:73: error: "Settings" has no attribute "request_body_max_bytes"  [attr-defined]
Found 2 errors in 2 files (checked 78 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

As planned: only the two names that don't exist yet.

## Phase 2: green

`$S/out/34-green-make-check.txt`

```
$ make check 2>&1 | grep -vE "^tests/|^\.+ +\[" | tail -40
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
78 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 78 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 645 items / 43 deselected / 602 selected


================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     893      0    190      0   100%

29 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 602 passed, 43 deselected in 34.03s ======================
(exit 0)
```

`$S/out/35-green-test-integration.txt`. Its `tail -6` kept only the
teardown lines, so it shows the exit but not the count; the run is
repeated with a filter as file 58 (below).

```
$ make test-integration 2>&1 | tail -6
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
(exit 0)
```

`$S/out/36-green-collect-unit.txt`, `37-green-collect-component.txt`,
`38-green-collect-integration.txt`

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
500/645 tests collected (145 deselected) in 3.77s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
102/645 tests collected (543 deselected) in 4.13s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/645 tests collected (602 deselected) in 5.04s
(exit 0)
```

Unit 500, component 102, integration 43, as planned.

`$S/out/39-grep-docs.txt`

```
$ grep -n REQUEST_BODY_MAX_BYTES .env.example README.md meta/research/2026-12-01-search-api-architecture.md
.env.example:2:REQUEST_BODY_MAX_BYTES=262144
README.md:182:A body over `REQUEST_BODY_MAX_BYTES` gets `413` before anything else (see
README.md:214:| The body is larger than `REQUEST_BODY_MAX_BYTES` (default 262144 bytes, 256 KiB), with or without `Content-Length` | `413` |
meta/research/2026-12-01-search-api-architecture.md:811:`REQUEST_BODY_MAX_BYTES` gets `413` (5.3).
meta/research/2026-12-01-search-api-architecture.md:863:| Body larger than `REQUEST_BODY_MAX_BYTES` (declared or streamed) | — (no limit) | **`413 Content Too Large`** |
meta/research/2026-12-01-search-api-architecture.md:880:A body over `REQUEST_BODY_MAX_BYTES` gets `413` in two ways. A declared
meta/research/2026-12-01-search-api-architecture.md:1315:| `REQUEST_BODY_MAX_BYTES` | `262144` | Largest request body in bytes; over it, `413` before the body is parsed or the key checked (5.3). Must stay above the largest valid body: 200 title and 20,000 content characters, each a JSON `\uXXXX` surrogate pair, is about 243 KB (0042 checks it) |
meta/research/2026-12-01-search-api-architecture.md:1592:  A body over `REQUEST_BODY_MAX_BYTES` gets `413` before the key is
(exit 0)
```

`.env.example`; README "Authentication" (182) and "Errors" (214); design
5.1 (811), 5.3 (863, 880), 6.7 (1315) and 8.4 (1592).

`$S/out/40-grep-entity.txt`

```
$ grep -rn "Request Entity Too Large" app tests
(exit 1)
```

## Phase 3, after

### Blocks 1 and 2

`$S/out/41-after-make-up.txt`, `42-after-health.txt`

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)
$ curl -s -w "\nHTTP %{http_code}\n" http://127.0.0.1:8000/health
{"status":"up","dependencies":{"opensearch":"up","ollama":"up"}}
HTTP 200
(exit 0)
```

`$S/out/43-after-over-cl.txt` (body also in `44-after-over-cl-body.txt`)

```
$ curl -s -D - -o $S/out/44-after-over-cl-body.txt -X POST --data-binary @$S/over.bin -H "Content-Type: application/json" -H "X-Request-ID: probe-0036-after-cl" http://127.0.0.1:8000/health; echo "--- body:"; cat $S/out/44-after-over-cl-body.txt; echo
HTTP/1.1 413 Request Entity Too Large
date: Tue, 08 Dec 2026 05:08:37 GMT
server: uvicorn
content-length: 92
content-type: application/problem+json
x-request-id: probe-0036-after-cl

--- body:
{"type":"about:blank","title":"Content Too Large","status":413,"detail":"Content Too Large"}
(exit 0)
```

The status line is uvicorn's (Python's phrase); the body's `title` is RFC
9110's.

`$S/out/45-after-at.txt` (body also in `46-after-at-body.txt`)

```
$ curl -s -D - -o $S/out/46-after-at-body.txt -X POST --data-binary @$S/at.bin -H "Content-Type: application/json" -H "X-Request-ID: probe-0036-after-at" http://127.0.0.1:8000/health; echo "--- body:"; cat $S/out/46-after-at-body.txt; echo
HTTP/1.1 405 Method Not Allowed
date: Tue, 08 Dec 2026 05:08:37 GMT
server: uvicorn
allow: GET
content-length: 94
content-type: application/problem+json
x-request-id: probe-0036-after-at

--- body:
{"type":"about:blank","title":"Method Not Allowed","status":405,"detail":"Method Not Allowed"}
(exit 0)
```

`$S/out/47-after-over-chunked.txt` (body also in
`48-after-over-chunked-body.txt`)

```
$ curl -s -D - -o $S/out/48-after-over-chunked-body.txt -X POST --data-binary @$S/over.bin -H "Content-Type: application/json" -H "Transfer-Encoding: chunked" -H "X-Request-ID: probe-0036-after-chunked" http://127.0.0.1:8000/health; echo "--- body:"; cat $S/out/48-after-over-chunked-body.txt; echo
HTTP/1.1 405 Method Not Allowed
date: Tue, 08 Dec 2026 05:08:37 GMT
server: uvicorn
allow: GET
content-length: 94
content-type: application/problem+json
x-request-id: probe-0036-after-chunked

--- body:
{"type":"about:blank","title":"Method Not Allowed","status":405,"detail":"Method Not Allowed"}
(exit 0)
```

As stated in the plan: `/health` never reads a body, so a streamed body is
not counted there.

`$S/out/49-after-logs.txt`

```
$ docker compose logs --no-log-prefix api | grep probe-0036-after
{"request_id": "probe-0036-after-cl", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/health", "status": 413, "duration_ms": 0.64, "timestamp": "2026-12-08T05:08:37.340600+00:00"}
{"request_id": "probe-0036-after-at", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/health", "status": 405, "duration_ms": 1.08, "timestamp": "2026-12-08T05:08:37.476744+00:00"}
{"request_id": "probe-0036-after-chunked", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/health", "status": 405, "duration_ms": 0.97, "timestamp": "2026-12-08T05:08:37.615121+00:00"}
(exit 0)
```

As expected: `413`, `405`, `405`.

`$S/out/50-after-settings-zero.txt`, `51-after-settings-default.txt`,
`52-after-env-example.txt`

```
$ docker compose run --rm --no-deps -T -e API_KEYS=probe-key-0036 -e REQUEST_BODY_MAX_BYTES=0 api python -c "from app.config import Settings; print(Settings().model_dump().get('request_body_max_bytes'))"
Traceback (most recent call last):
  File "<string>", line 1, in <module>
  File "/opt/venv/lib/python3.12/site-packages/pydantic_settings/main.py", line 292, in __init__
    super().__init__(**__pydantic_self__.__class__._settings_build_values(sources, init_kwargs))
  File "/opt/venv/lib/python3.12/site-packages/pydantic/main.py", line 280, in __init__
    validated_self = self.__pydantic_validator__.validate_python(data, self_instance=self)
                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
request_body_max_bytes
  Input should be greater than 0 [type=greater_than]
    For further information visit https://errors.pydantic.dev/2.14/v/greater_than

(exit 1)
$ docker compose run --rm --no-deps -T -e API_KEYS=probe-key-0036 api python -c "from app.config import Settings; print(Settings().model_dump().get('request_body_max_bytes'))"
262144
(exit 0)
$ grep -n REQUEST_BODY_MAX_BYTES .env.example
2:REQUEST_BODY_MAX_BYTES=262144
(exit 0)
```

### Block 3: the allowlist test fails on a public router

`$S/out/53-save-main.txt`

```
$ cp app/main.py $S/main.py.saved && cmp $S/main.py.saved app/main.py
(exit 0)
```

Then the three lines were added before `return app` with the Edit tool.

`$S/out/54-leak-diff.txt`

```
$ diff $S/main.py.saved app/main.py
65a66,68
>     leak = APIRouter()
>     leak.add_api_route("/test/leak", lambda: {}, methods=["GET"])
>     app.include_router(leak)
(exit 1)
```

`$S/out/55-leak-pytest.txt`

```
$ docker compose run --rm -T tools pytest tests/component/test_app.py -q 2>&1
...FF                                                                    [100%]
=================================== FAILURES ===================================
____________________ test_the_app_has_only_the_health_route ____________________

client = <httpx.AsyncClient object at 0x75b50edbdf40>

    async def test_the_app_has_only_the_health_route(client: httpx.AsyncClient) -> None:
        document = (await client.get("/openapi.json")).json()
    
>       assert list(document["paths"]) == ["/health"]
E       AssertionError: assert ['/health', '/test/leak'] == ['/health']
E         
E         Left contains one more item: '/test/leak'
E         Use -v to get more diff

tests/component/test_app.py:34: AssertionError
___________ test_every_operation_but_the_open_ones_needs_the_api_key ___________

client = <httpx.AsyncClient object at 0x75b50edc2ed0>

    async def test_every_operation_but_the_open_ones_needs_the_api_key(
        client: httpx.AsyncClient,
    ) -> None:
        document = (await client.get("/openapi.json")).json()
        operations = {
            (path, method): operation
            for path, item in document["paths"].items()
            for method, operation in item.items()
        }
    
        assert set(operations) >= OPEN_OPERATIONS
        for key, operation in operations.items():
            expected = None if key in OPEN_OPERATIONS else KEYED
>           assert operation.get("security") == expected, key
E           AssertionError: ('/test/leak', 'get')
E           assert None == [{'ApiKey': []}]
E            +  where None = <built-in method get of dict object at 0x75b50edb6d80>('security')
E            +    where <built-in method get of dict object at 0x75b50edb6d80> = {'summary': '<Lambda>', 'operationId': '_lambda__test_leak_get', 'responses': {'200': {'description': 'Successful Response', 'content': {'application/json': {'schema': {}}}}}}.get

tests/component/test_app.py:51: AssertionError
=========================== short test summary info ============================
FAILED tests/component/test_app.py::test_the_app_has_only_the_health_route - ...
FAILED tests/component/test_app.py::test_every_operation_but_the_open_ones_needs_the_api_key
2 failed, 3 passed in 1.13s

(exit 1)
```

`$S/out/56-restore-main.txt`, `57-restored-pytest.txt`

```
$ cp $S/main.py.saved app/main.py && cmp $S/main.py.saved app/main.py
(exit 0)
$ docker compose run --rm -T tools pytest tests/component/test_app.py -q 2>&1
.....                                                                    [100%]
5 passed in 0.67s
(exit 0)
```

### Final checks

`$S/out/58-green-test-integration.txt`

```
$ make test-integration 2>&1 | grep -E "passed|failed|error" 
================ 43 passed, 602 deselected in 82.31s (0:01:22) =================
(exit 0)
```

`$S/out/59-final-make-check.txt` (after the restore)

```
$ make check 2>&1 | grep -vE "^tests/|^\.+ +\[" | tail -14
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 645 items / 43 deselected / 602 selected


================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     893      0    190      0   100%

29 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 602 passed, 43 deselected in 31.10s ======================
(exit 0)
```

`$S/out/60-final-make-up.txt`, `61-final-make-ps.txt`

```
$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)
$ make ps 2>&1
docker compose ps
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                   PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          10 seconds ago   Up 8 seconds (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       11 hours ago     Up 4 minutes (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   11 hours ago     Up 4 minutes (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)
```

`$S/out/62-final-git-status.txt` (taken before this validation file was
written)

```
$ git status --porcelain
 M .env.example
 M README.md
 M app/api/errors.py
 M app/api/middleware.py
 M app/config.py
 M app/main.py
 M meta/plans/2026-12-08-0036-request-body-limit-and-route-guards.md
 M meta/research/2026-12-01-search-api-architecture.md
 M tests/component/test_app.py
 M tests/unit/test_config.py
 M tests/unit/test_errors.py
 M tests/unit/test_middleware.py
?? tests/component/test_body_limit.py
(exit 0)
```

Only the ticket's files, plus this validation file once written.

## Simplify

The `simplify` pass on `git diff base/after-0028...HEAD` changed:

- `app/api/middleware.py`: the `TOO_LARGE` constant is gone. The middleware
  sends `TITLES[413]` from `app/api/errors.py` as the detail, so the 413 text
  is kept in one place in `app/`.
- `app/config.py`: the single-use `API_KEYS_RULE` constant is inlined back
  into `_check_api_keys`.
- `tests/unit/test_errors.py`: the 413 and 422 title tests are one
  parametrized test.

The response bodies stay the same. Skipped: moving the shared test app and
`assert_problem` into `tests/component/conftest.py` (outside the diff),
merging the two pass-through middleware tests (their assertions differ), and
prebuilding the 413 response (only the reject path, and a second way to
build problem responses).

`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/simplify-check.out`
(the scratchpad's root, not `$S`), written by `simplify-check.sh` outside
the numbered helper. The file has no command line: the `$ make check` line
below was added by hand; the script ran exactly `make check`. The
integration tests and the collect counts were not re-run after simplify;
see [Review round 1 fixes](#review-round-1-fixes).

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
78 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 78 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 645 items / 43 deselected / 602 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  3%]
tests/component/test_body_limit.py .................                     [  6%]
tests/component/test_errors.py ........................                  [ 10%]
tests/component/test_health.py ...........                               [ 12%]
tests/component/test_request_id.py ...........................           [ 16%]
tests/unit/steps/test_cluster.py ....................................    [ 22%]
tests/unit/steps/test_embedding_model.py ........................        [ 26%]
tests/unit/steps/test_indices.py ......................                  [ 30%]
tests/unit/steps/test_order.py .                                         [ 30%]
tests/unit/steps/test_pipelines.py .................                     [ 33%]
tests/unit/steps/test_summary_model.py ................                  [ 36%]
tests/unit/test_asgi.py .......                                          [ 37%]
tests/unit/test_config.py .............................................. [ 45%]
...........................................................              [ 54%]
tests/unit/test_context.py ..                                            [ 55%]
tests/unit/test_dependencies.py .........                                [ 56%]
tests/unit/test_errors.py ...............                                [ 59%]
tests/unit/test_health.py ....................                           [ 62%]
tests/unit/test_indices.py .........................                     [ 66%]
tests/unit/test_logging.py ...................                           [ 69%]
tests/unit/test_main.py ..........                                       [ 71%]
tests/unit/test_middleware.py .............                              [ 73%]
tests/unit/test_ollama.py ........                                       [ 74%]
tests/unit/test_opensearch.py ....                                       [ 75%]
tests/unit/test_pipelines.py .........                                   [ 77%]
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
===================== 602 passed, 43 deselected in 32.55s ======================
(exit 0)
```

## Review round 1 fixes

Fixes for `meta/reviews/prs/0036-request-body-limit-and-route-guards-review-1.md`,
recorded with the same helper (`$S/lib.sh`), numbering on from 62.

- Finding 1: design 5.3 now says "the table's `400` and `415` rows".
- Finding 2: design 8.4 and the README say the allowlist test checks
  operations in the OpenAPI document, and that routes left out of OpenAPI
  (`include_in_schema=False`, `app.add_route`, `app.mount`, websockets)
  aren't checked.
- Finding 3: design 8.4 bounds what the app buffers and parses; a streamed
  body that no route reads is discarded, not counted.
- Finding 4: the README's "before anything else" is limited to a declared
  `Content-Length`.
- Finding 5: `ContentLengthLimitMiddleware` strips leading zeros, then
  treats a digit string with more digits than the limit as over it without
  calling `int()`. Two unit tests, written first.
- Finding 8: the Simplify block's path and hand-written command line are
  corrected above; integration and the counts are re-run below.
- Finding 9: the plan's red-run box has an "As run" note.
- Finding 10: design 5.4 says the status line carries Python's phrase and
  the body's `title` RFC 9110's.
- Finding 11: design 6.7 gives about 242 KB for a compact body and drops
  "the largest valid body".

### Red run

`$S/out/63-r1-red-test-unit.txt`

```
$ make test-unit 2>&1 | tail -25
        scope = {**http_scope(), "method": "POST", "headers": [(b"content-length", b"1" * 5000)]}
    
>       await ContentLengthLimitMiddleware(inner, 10)(scope, receive, send)

tests/unit/test_middleware.py:190: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <app.api.middleware.ContentLengthLimitMiddleware object at 0x7d855dd9d1c0>
scope = {'type': 'http', 'method': 'POST', 'path': '/x', 'headers': [(b'content-length', b'11111111111111111111111111111111111...1111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111')]}
receive = <function receive at 0x7d855e0ed260>
send = <function test_a_content_length_too_long_to_convert_is_over_the_limit.<locals>.send at 0x7d855dd87f60>

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            length = Headers(scope=scope).get("content-length", "")
>           if length.isascii() and length.isdigit() and int(length) > self.max_bytes:
                                                         ^^^^^^^^^^^
E           ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit

app/api/middleware.py:31: ValueError
=========================== short test summary info ============================
FAILED tests/unit/test_middleware.py::test_a_content_length_too_long_to_convert_is_over_the_limit
================ 1 failed, 500 passed, 145 deselected in 16.20s ================

make: *** [Makefile:68: test-unit] Error 1
(exit 2)
```

Then a second test, `test_leading_zeros_do_not_count_toward_the_limit`
(5000 zeros then `10`, limit 10, passes through), was added so that the
digit count ignores leading zeros. Still before any production change:

`$S/out/64-r1-red-test-unit-leading-zeros.txt`

```
$ make test-unit 2>&1 | grep -E "^(FAILED|E  |=+ .*(passed|failed))"
E           ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5000 digits; use sys.set_int_max_str_digits() to increase the limit
E           ValueError: Exceeds the limit (4300 digits) for integer string conversion: value has 5002 digits; use sys.set_int_max_str_digits() to increase the limit
FAILED tests/unit/test_middleware.py::test_a_content_length_too_long_to_convert_is_over_the_limit
FAILED tests/unit/test_middleware.py::test_leading_zeros_do_not_count_toward_the_limit
================ 2 failed, 500 passed, 145 deselected in 19.56s ================
(exit 2)
```

### Green

After the middleware change:

`$S/out/65-r1-green-test-unit-middleware.txt`

```
$ docker compose run --rm -T tools pytest -m unit tests/unit/test_middleware.py -q 2>&1 | tail -2
...............                                                          [100%]
15 passed in 1.11s
(exit 0)
```

`$S/out/66-r1-collect-unit.txt`, `67-r1-collect-component.txt`,
`68-r1-collect-integration.txt` (after simplify and these fixes; unit is
500 plus the two new tests)

```
$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
502/647 tests collected (145 deselected) in 5.71s
(exit 0)
$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
102/647 tests collected (545 deselected) in 5.59s
(exit 0)
$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
43/647 tests collected (604 deselected) in 5.17s
(exit 0)
```

`$S/out/69-r1-make-check.txt`: ruff's line length on the new test.

```
$ make check 2>&1 | tail -15
docker compose run --rm tools ruff check
E501 Line too long (101 > 100)
   --> tests/unit/test_middleware.py:206:101
    |
204 |         await send({"type": "http.response.body", "body": b""})
205 |
206 |     scope = {**http_scope(), "method": "POST", "headers": [(b"content-length", b"0" * 5000 + b"10")]}
    |                                                                                                     ^
207 |
208 |     await ContentLengthLimitMiddleware(inner, 10)(scope, receive, send)
    |

Found 1 error.

make: *** [Makefile:58: lint] Error 1
(exit 2)
```

`$S/out/70-r1-make-test-integration.txt`, run in the same script: it
failed, and its `tail -4` hid which test. Nothing under `tests/integration`
or the stack changed in this round; the two reruns below pass.

```
$ make test-integration 2>&1 | tail -4
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
make: *** [Makefile:75: test-integration] Error 1
(exit 2)
```

After moving the test's header value into a `length` variable:

`$S/out/72-r1-make-check.txt`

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
===================== 604 passed, 43 deselected in 35.85s ======================
(exit 0)
```

`$S/out/73-r1-make-test-integration.txt`

```
$ make test-integration 2>&1 | grep -vE "^ (Container|Volume|Network) "
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 647 items / 604 deselected / 43 selected

tests/integration/test_client_mapping.py ...................             [ 44%]
tests/integration/test_embedding_model.py ..                             [ 48%]
tests/integration/test_health.py .                                       [ 51%]
tests/integration/test_indices.py ..........                             [ 74%]
tests/integration/test_pipelines.py ...                                  [ 81%]
tests/integration/test_radial_search.py .                                [ 83%]
tests/integration/test_stack.py ..                                       [ 88%]
tests/integration/test_startup_check.py ..                               [ 93%]
tests/integration/test_summary_model.py ...                              [100%]

================ 43 passed, 604 deselected in 84.05s (0:01:24) =================
(exit 0)
```

`$S/out/74-r1-make-test-integration-again.txt` (*trimmed* to the command
and the last two lines)

```
$ make test-integration 2>&1 | grep -vE "^ (Container|Volume|Network) "
================ 43 passed, 604 deselected in 82.98s (0:01:22) =================
(exit 0)
```

`$S/out/75-r1-git-status.txt` (before this section was written)

```
$ git status --porcelain
 M README.md
 M app/api/middleware.py
 M meta/plans/2026-12-08-0036-request-body-limit-and-route-guards.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/validations/2026-12-08-0036-request-body-limit-and-route-guards.md
 M tests/unit/test_middleware.py
(exit 0)
```

`$S/out/71-r1-git-status.txt` is an earlier status check, identical to
file 75, and isn't pasted.

## Close-out

After round 2's documentation fixes (no code or test change), recorded
with the same helper:

`$S/out/76-close-make-check.txt`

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
===================== 604 passed, 43 deselected in 32.03s ======================
(exit 0)
```
