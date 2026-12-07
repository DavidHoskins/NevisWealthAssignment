---
date: "2026-12-07"
type: validation
ticket: "0028"
plan: meta/plans/2026-12-07-0028-problem-details-errors.md
---

# 0028: Problem Details Errors — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call, with stderr
merged into stdout. `make` exits 2 whenever its recipe fails. `$ cmd` is the
command, then its output, then `(exit N)` (the exit of the whole pipeline).
`grep -c` exits 1 when it counts 0. `wait_api` and `json_check` are the 0025
helpers (0025 plan, Phase 3):

```
wait_api() { for i in $(seq 90); do docker compose logs api 2>&1 | grep -qE 'Startup check passed|Application startup failed' && return 0; sleep 2; done; return 1; }
json_check() { docker compose run --rm -T tools python -c '
import json, sys
bad = 0
lines = sys.stdin.read().splitlines()
for line in lines:
    try:
        json.loads(line)
    except ValueError:
        bad += 1
        print("NOT JSON:", line[:120])
print(f"{len(lines)} lines, {bad} not JSON")
sys.exit(1 if bad or not lines else 0)'; }
```

## Phase 1: Failing tests

The tests (`tests/component/test_errors.py`, `tests/unit/test_errors.py`, the
changes to `tests/component/test_app.py` and `tests/unit/test_middleware.py`,
and the `output`/`logs` fixtures and `Lines` moved from
`tests/component/test_request_id.py` to `tests/component/conftest.py`) were
written before any change under `app/`. `make format` was run once on them
first (`1 file reformatted`; only test files were changed).

### Red run

```
$ git status --porcelain app/; echo '(status end)'
(status end)
(exit 0)

$ make lint 2>&1 | grep -E '^[A-Z]+[0-9]+|-->|Found|Error|would|reformat|passed'
I001 [*] Import block is un-sorted or un-formatted
 --> tests/unit/test_errors.py:1:1
Found 1 error.
make: *** [Makefile:58: lint] Error 1
(exit 2)

$ make typecheck 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started'
docker compose run --rm tools mypy
tests/unit/test_errors.py:5: error: Cannot find implementation or library stub for module named "app.api.errors"  [import-not-found]
tests/unit/test_errors.py:5: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
Found 1 error in 1 file (checked 48 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)

$ make test-unit 2>&1 | tail -8
    from app.api.errors import PROBLEM_JSON, is_json, problem_response
E   ModuleNotFoundError: No module named 'app.api.errors'
=========================== short test summary info ============================
ERROR tests/unit/test_errors.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================= 95 deselected, 1 error in 4.34s ========================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)

$ make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/unit/test_errors.py
FAILED tests/unit/test_middleware.py::test_an_error_after_the_response_started_is_logged_and_not_raised
============ 1 failed, 406 passed, 95 deselected, 1 error in 11.23s ============
(exit 2)

$ make test-component TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/unit/test_errors.py
FAILED tests/component/test_app.py::test_unknown_path_returns_404 - Assertion...
FAILED tests/component/test_errors.py::test_malformed_json_returns_400[{"email": ]
FAILED tests/component/test_errors.py::test_malformed_json_returns_400[not json]
FAILED tests/component/test_errors.py::test_malformed_json_returns_400[\xff\xfe]
FAILED tests/component/test_errors.py::test_a_body_that_is_not_json_returns_415[{"email": "jane.doe@neviswealth.com", "name": "Jane Roe"}-text/plain]
FAILED tests/component/test_errors.py::test_a_body_that_is_not_json_returns_415[{"email": "jane.doe@neviswealth.com", "name": "Jane Roe"}-application/x-www-form-urlencoded]
FAILED tests/component/test_errors.py::test_a_body_that_is_not_json_returns_415[{"email": "jane.doe@neviswealth.com", "name": "Jane Roe"}-application/xml]
FAILED tests/component/test_errors.py::test_a_body_that_is_not_json_returns_415[{"email": "jane.doe@neviswealth.com", "name": "Jane Roe"}-None]
FAILED tests/component/test_errors.py::test_a_body_that_is_not_json_returns_415[-None]
FAILED tests/component/test_errors.py::test_a_body_that_is_not_json_returns_415[{"email": "jane.doe@-text/plain]
FAILED tests/component/test_errors.py::test_a_validation_failure_returns_422_with_loc_and_msg_only
FAILED tests/component/test_errors.py::test_an_empty_json_body_returns_422 - ...
FAILED tests/component/test_errors.py::test_a_422_never_echoes_submitted_values[payload0]
FAILED tests/component/test_errors.py::test_a_422_never_echoes_submitted_values[payload1]
FAILED tests/component/test_errors.py::test_a_422_never_echoes_submitted_values[payload2]
FAILED tests/component/test_errors.py::test_a_query_validation_failure_returns_422
FAILED tests/component/test_errors.py::test_an_unknown_path_returns_404 - Ass...
FAILED tests/component/test_errors.py::test_a_wrong_method_returns_405_with_allow
FAILED tests/component/test_errors.py::test_an_http_exception_keeps_its_status_detail_and_headers
FAILED tests/component/test_errors.py::test_an_unhandled_error_returns_a_generic_500
FAILED tests/component/test_errors.py::test_an_unhandled_error_is_logged_once_with_the_request_id
FAILED tests/component/test_errors.py::test_the_openapi_schema_documents_the_problem_responses
============ 22 failed, 32 passed, 448 deselected, 1 error in 7.80s ============
(exit 2)
```

As planned. The 32 component passes are the three
`test_json_media_types_are_accepted` cases, the 27 tests of
`test_request_id.py` (so the fixture move kept them working), and
`test_app.py`'s other two tests. No other test passed unexpectedly.

## Phase 2: Implementation

### Runs while writing the code

The first `make check` failed in mypy on the new unit test:
`json.loads(response.body)` is typed `bytes | memoryview[int]`. The test now
reads `json.loads(bytes(response.body))`.

```
$ make check 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started' | tail -40
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
49 files already formatted
docker compose run --rm tools mypy
tests/unit/test_errors.py:13: error: Argument 1 to "loads" has incompatible type "bytes | memoryview[int]"; expected "str | bytes | bytearray"  [arg-type]
tests/unit/test_errors.py:27: error: Argument 1 to "loads" has incompatible type "bytes | memoryview[int]"; expected "str | bytes | bytearray"  [arg-type]
tests/unit/test_errors.py:33: error: Argument 1 to "loads" has incompatible type "bytes | memoryview[int]"; expected "str | bytes | bytearray"  [arg-type]
Found 3 errors in 1 file (checked 49 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)
```

The second failed one existing test (deviation from the plan, which said
`test_request_id.py` would be unchanged apart from the import):

```
FAILED tests/component/test_request_id.py::test_an_unhandled_error_still_gets_the_id_and_a_request_line
================ 1 failed, 473 passed, 41 deselected in 20.93s =================
(exit 2)

$ docker compose run --rm tools pytest tests/component/test_request_id.py::test_an_unhandled_error_still_gets_the_id_and_a_request_line 2>&1 | grep -E '^E |Error|assert' | head -30
        assert response.status_code == 500
E       ValueError: too many values to unpack (expected 1)
tests/component/test_request_id.py:161: ValueError
    raise RuntimeError("boom")
RuntimeError: boom
(exit 1)
```

Its helper `request_lines` kept every line from logger `app.api.middleware`.
That logger now also writes the `Unhandled error` line, so the helper
found two lines. `request_lines` now also requires `event` `Request
handled`. The test's assertions are unchanged.

### Final runs

```
$ make check 2>&1 | grep -E 'All checks|formatted|Success|Found|TOTAL|Required|passed|failed|Error'
All checks passed!
49 files already formatted
Success: no issues found in 49 source files
TOTAL     719      0    166      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 474 passed, 41 deselected in 21.54s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|error' | tail -15
================ 41 passed, 474 deselected in 81.32s (0:01:21) =================
(exit 0)
```

## Phase 3: Command checks

### Commands 1 and 2: the dev stack

The script, run before (Phase 1, no change under `app/`) and after (Phase 2
done; `make up` rebuilds the image):

```
run "make up 2>&1 | tail -2"
run "wait_api"
run "curl -s -D - 'http://127.0.0.1:8000/no-such-path?q=john.doe@neviswealth.com'"
run "docker compose logs --no-log-prefix api | grep -c john"
run "docker compose logs --no-log-prefix api | grep '\"path\": \"/no-such-path\"'"
run "curl -s -D - -X POST http://127.0.0.1:8000/openapi.json"
run "docker compose logs --no-log-prefix api | grep '\"path\": \"/openapi.json\"'"
run "docker compose logs --no-log-prefix api | json_check"
```

#### Before

```
$ make up 2>&1 | tail -2
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ curl -s -D - 'http://127.0.0.1:8000/no-such-path?q=john.doe@neviswealth.com'
HTTP/1.1 404 Not Found
date: Mon, 07 Dec 2026 22:45:00 GMT
server: uvicorn
content-length: 22
content-type: application/json
x-request-id: 97c77aea-5f44-4d42-b869-495ca07bc65e

{"detail":"Not Found"}(exit 0)

$ docker compose logs --no-log-prefix api | grep -c john
0
(exit 1)

$ docker compose logs --no-log-prefix api | grep '"path": "/no-such-path"'
{"request_id": "97c77aea-5f44-4d42-b869-495ca07bc65e", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/no-such-path", "status": 404, "duration_ms": 0.67, "timestamp": "2026-12-07T22:45:00.496931+00:00"}
(exit 0)

$ curl -s -D - -X POST http://127.0.0.1:8000/openapi.json
HTTP/1.1 405 Method Not Allowed
date: Mon, 07 Dec 2026 22:45:01 GMT
server: uvicorn
allow: GET, HEAD
content-length: 31
content-type: application/json
x-request-id: 10eb6327-2e8e-4804-bb50-a67317e69496

{"detail":"Method Not Allowed"}(exit 0)

$ docker compose logs --no-log-prefix api | grep '"path": "/openapi.json"'
{"request_id": "10eb6327-2e8e-4804-bb50-a67317e69496", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/openapi.json", "status": 405, "duration_ms": 0.67, "timestamp": "2026-12-07T22:45:02.125686+00:00"}
(exit 0)

$ docker compose logs --no-log-prefix api | json_check
18 lines, 0 not JSON
(exit 0)
```

#### After

```
$ make up 2>&1 | tail -2
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ wait_api
(exit 0)

$ curl -s -D - 'http://127.0.0.1:8000/no-such-path?q=john.doe@neviswealth.com'
HTTP/1.1 404 Not Found
date: Mon, 07 Dec 2026 22:50:39 GMT
server: uvicorn
content-length: 76
content-type: application/problem+json
x-request-id: 0c52514f-d961-43fa-9bb9-c7e8f06f526a

{"type":"about:blank","title":"Not Found","status":404,"detail":"Not Found"}(exit 0)

$ docker compose logs --no-log-prefix api | grep -c john
0
(exit 1)

$ docker compose logs --no-log-prefix api | grep '"path": "/no-such-path"'
{"request_id": "0c52514f-d961-43fa-9bb9-c7e8f06f526a", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/no-such-path", "status": 404, "duration_ms": 0.41, "timestamp": "2026-12-07T22:50:40.370083+00:00"}
(exit 0)

$ curl -s -D - -X POST http://127.0.0.1:8000/openapi.json
HTTP/1.1 405 Method Not Allowed
date: Mon, 07 Dec 2026 22:50:40 GMT
server: uvicorn
allow: HEAD, GET
content-length: 94
content-type: application/problem+json
x-request-id: c02444cb-2a0d-4d93-b7d6-74a664016c32

{"type":"about:blank","title":"Method Not Allowed","status":405,"detail":"Method Not Allowed"}(exit 0)

$ docker compose logs --no-log-prefix api | grep '"path": "/openapi.json"'
{"request_id": "c02444cb-2a0d-4d93-b7d6-74a664016c32", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/openapi.json", "status": 405, "duration_ms": 0.7, "timestamp": "2026-12-07T22:50:41.626252+00:00"}
(exit 0)

$ docker compose logs --no-log-prefix api | json_check
18 lines, 0 not JSON
(exit 0)
```

As planned. Starlette builds `Allow` from a set, so its order varies between
processes (`GET, HEAD` before, `HEAD, GET` after); both hold `GET`.

### Command 3: an unhandled exception under real uvicorn

The script, run before and after. The response goes to stderr, the JSON
lines on stdout to `/tmp/t28-uvicorn.out` (in WSL), which is then checked:

```
docker compose run --rm -T -e PYTHONPATH=/app tools python - > /tmp/t28-uvicorn.out <<'PY'
import sys
import threading
import time

import httpx
import uvicorn

from app.config import DEFAULT_REDACT_FIELDS, Settings
from app.logging.redaction import RedactionFilter
from app.logging.setup import configure_logging
from app.main import create_app

app = create_app(Settings())


async def fail() -> None:
    raise RuntimeError("boom jane.doe@neviswealth.com")


app.add_api_route("/test/raise", fail)
config = uvicorn.Config(app, host="127.0.0.1", port=8765, lifespan="off")
configure_logging("INFO", RedactionFilter(DEFAULT_REDACT_FIELDS, None))
server = uvicorn.Server(config)
thread = threading.Thread(target=server.run)
thread.start()
while not server.started:
    time.sleep(0.05)
response = httpx.get("http://127.0.0.1:8765/test/raise")
print(response.status_code, file=sys.stderr)
for name, value in response.headers.items():
    print(f"{name}: {value}", file=sys.stderr)
print(response.text, file=sys.stderr)
server.should_exit = True
thread.join()
PY
echo "(exit $?)"
run "cat /tmp/t28-uvicorn.out"
run "grep -c 'Exception in ASGI application' /tmp/t28-uvicorn.out"
run "grep 'Exception in ASGI application' /tmp/t28-uvicorn.out | grep -o '\"request_id\": [^,]*'"
run "grep -c '\"event\": \"Unhandled error\"' /tmp/t28-uvicorn.out"
run "grep '\"event\": \"Unhandled error\"' /tmp/t28-uvicorn.out | grep -o '\"request_id\": [^,]*'"
run "grep -o 'RuntimeError: boom [^\"]*' /tmp/t28-uvicorn.out"
run "grep -c jane.doe /tmp/t28-uvicorn.out"
run "json_check < /tmp/t28-uvicorn.out"
```

The first "before" run wrote stderr and stdout to the record out of order,
because stderr wasn't merged in the script. Its results were the same. It
was run again with `exec 2>&1` at the top of the script; that run is the one
below.

#### Before

```
$ docker compose run --rm -T -e PYTHONPATH=/app tools python - > /tmp/t28-uvicorn.out <<PY (script above)
500
date: Mon, 07 Dec 2026 22:45:21 GMT
server: uvicorn
content-length: 21
content-type: text/plain; charset=utf-8
x-request-id: 0adecd82-3cf9-4f3d-bd2a-4674c78d4049
Internal Server Error
(exit 0)

$ cat /tmp/t28-uvicorn.out
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Started server process [1]", "timestamp": "2026-12-07T22:45:21.808457+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Uvicorn running on http://127.0.0.1:8765 (Press CTRL+C to quit)", "timestamp": "2026-12-07T22:45:21.810814+00:00"}
{"request_id": "0adecd82-3cf9-4f3d-bd2a-4674c78d4049", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/test/raise", "status": 500, "duration_ms": 3.14, "timestamp": "2026-12-07T22:45:21.941887+00:00"}
{"request_id": null, "level": "ERROR", "logger": "uvicorn.error", "event": "Exception in ASGI application\n", "exception": "Traceback (most recent call last):\n  File \"/opt/venv/lib/python3.12/site-packages/uvicorn/protocols/http/httptools_impl.py\", line 420, in run_asgi\n    result = await app(  # type: ignore[func-returns-value]\n             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"/opt/venv/lib/python3.12/site-packages/uvicorn/middleware/proxy_headers.py\", line 63, in __call__\n    return await self.app(scope, receive, send)\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/applications.py\", line 1224, in __call__\n    await super().__call__(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/applications.py\", line 96, in __call__\n    await self.middleware_stack(scope, receive, send)\n  File \"/app/app/api/middleware.py\", line 42, in __call__\n    await self.app(scope, receive, send_with_id)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py\", line 186, in __call__\n    raise exc\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py\", line 164, in __call__\n    await self.app(scope, receive, _send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py\", line 151, in __call__\n    await self.app(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py\", line 80, in __call__\n    await self.app(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py\", line 63, in __call__\n    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py\", line 53, in wrapped_app\n    raise exc\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py\", line 42, in wrapped_app\n    await app(scope, receive, sender)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py\", line 18, in __call__\n    await self.app(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/routing.py\", line 683, in __call__\n    await self.middleware_stack(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 2929, in app\n    await route.handle(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 1375, in handle\n    await super().handle(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/routing.py\", line 289, in handle\n    await self.app(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 175, in app\n    await wrap_app_handling_exceptions(app, request)(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py\", line 53, in wrapped_app\n    raise exc\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py\", line 42, in wrapped_app\n    await app(scope, receive, sender)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 161, in app\n    response = await f(request)\n               ^^^^^^^^^^^^^^^^\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 762, in app\n    raw_response = await run_endpoint_function(\n                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 381, in run_endpoint_function\n    return await dependant.call(**values)\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<stdin>\", line 17, in fail\nRuntimeError: boom j***@neviswealth.com", "timestamp": "2026-12-07T22:45:21.942714+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Shutting down", "timestamp": "2026-12-07T22:45:22.012658+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Finished server process [1]", "timestamp": "2026-12-07T22:45:22.113772+00:00"}
(exit 0)

$ grep -c 'Exception in ASGI application' /tmp/t28-uvicorn.out
1
(exit 0)

$ grep 'Exception in ASGI application' /tmp/t28-uvicorn.out | grep -o '"request_id": [^,]*'
"request_id": null
(exit 0)

$ grep -c '"event": "Unhandled error"' /tmp/t28-uvicorn.out
0
(exit 1)

$ grep '"event": "Unhandled error"' /tmp/t28-uvicorn.out | grep -o '"request_id": [^,]*'
(exit 1)

$ grep -o 'RuntimeError: boom [^"]*' /tmp/t28-uvicorn.out
RuntimeError: boom j***@neviswealth.com
(exit 0)

$ grep -c jane.doe /tmp/t28-uvicorn.out
0
(exit 1)

$ json_check < /tmp/t28-uvicorn.out
6 lines, 0 not JSON
(exit 0)
```

#### After

```
$ docker compose run --rm -T -e PYTHONPATH=/app tools python - > /tmp/t28-uvicorn.out <<PY (script above)
500
date: Mon, 07 Dec 2026 22:50:47 GMT
server: uvicorn
content-length: 107
content-type: application/problem+json
x-request-id: 15dbd4db-14b6-4ae0-ae16-8d147f501cbf
{"type":"about:blank","title":"Internal Server Error","status":500,"detail":"An unexpected error occurred"}
(exit 0)

$ cat /tmp/t28-uvicorn.out
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Started server process [1]", "timestamp": "2026-12-07T22:50:47.300898+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Uvicorn running on http://127.0.0.1:8765 (Press CTRL+C to quit)", "timestamp": "2026-12-07T22:50:47.303246+00:00"}
{"request_id": "15dbd4db-14b6-4ae0-ae16-8d147f501cbf", "level": "ERROR", "logger": "app.api.middleware", "event": "Unhandled error", "exception": "Traceback (most recent call last):\n  File \"/app/app/api/middleware.py\", line 42, in __call__\n    await self.app(scope, receive, send_with_id)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py\", line 186, in __call__\n    raise exc\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py\", line 164, in __call__\n    await self.app(scope, receive, _send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py\", line 151, in __call__\n    await self.app(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py\", line 80, in __call__\n    await self.app(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py\", line 63, in __call__\n    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py\", line 53, in wrapped_app\n    raise exc\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py\", line 42, in wrapped_app\n    await app(scope, receive, sender)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py\", line 18, in __call__\n    await self.app(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/routing.py\", line 683, in __call__\n    await self.middleware_stack(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 2929, in app\n    await route.handle(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 1375, in handle\n    await super().handle(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/routing.py\", line 289, in handle\n    await self.app(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 175, in app\n    await wrap_app_handling_exceptions(app, request)(scope, receive, send)\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py\", line 53, in wrapped_app\n    raise exc\n  File \"/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py\", line 42, in wrapped_app\n    await app(scope, receive, sender)\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 161, in app\n    response = await f(request)\n               ^^^^^^^^^^^^^^^^\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 762, in app\n    raw_response = await run_endpoint_function(\n                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"/opt/venv/lib/python3.12/site-packages/fastapi/routing.py\", line 381, in run_endpoint_function\n    return await dependant.call(**values)\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"<stdin>\", line 17, in fail\nRuntimeError: boom j***@neviswealth.com", "timestamp": "2026-12-07T22:50:47.393694+00:00"}
{"request_id": "15dbd4db-14b6-4ae0-ae16-8d147f501cbf", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/test/raise", "status": 500, "duration_ms": 21.44, "timestamp": "2026-12-07T22:50:47.412497+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Shutting down", "timestamp": "2026-12-07T22:50:47.412782+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Finished server process [1]", "timestamp": "2026-12-07T22:50:47.513267+00:00"}
(exit 0)

$ grep -c 'Exception in ASGI application' /tmp/t28-uvicorn.out
0
(exit 1)

$ grep 'Exception in ASGI application' /tmp/t28-uvicorn.out | grep -o '"request_id": [^,]*'
(exit 1)

$ grep -c '"event": "Unhandled error"' /tmp/t28-uvicorn.out
1
(exit 0)

$ grep '"event": "Unhandled error"' /tmp/t28-uvicorn.out | grep -o '"request_id": [^,]*'
"request_id": "15dbd4db-14b6-4ae0-ae16-8d147f501cbf"
(exit 0)

$ grep -o 'RuntimeError: boom [^"]*' /tmp/t28-uvicorn.out
RuntimeError: boom j***@neviswealth.com
(exit 0)

$ grep -c jane.doe /tmp/t28-uvicorn.out
0
(exit 1)

$ json_check < /tmp/t28-uvicorn.out
6 lines, 0 not JSON
(exit 0)
```

As planned: the `500` is problem+json with the generic detail and an
`x-request-id`; one `Unhandled error` line carries the same ID and the
redacted traceback, before the `Request handled` line; uvicorn's `null`-ID
line is gone.

## Simplify

`tests/component/test_errors.py` imports `PROBLEM_JSON` from
`app.api.errors` instead of redefining the literal. The unit test still
pins its value to `application/problem+json`. No production code changed.

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
49 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 49 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
TOTAL     719      0    166      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 474 passed, 41 deselected in 20.30s ======================
(exit 0)
```

## Review round 1 fixes

`test_an_unhandled_error_still_gets_the_id_and_a_request_line` now uses the
shared `client` fixture, without `raise_app_exceptions=False`, so an
exception that propagates again fails it. The rest are documentation fixes.

```
$ docker compose run --rm tools pytest tests/component/test_request_id.py -q -p no:cacheprovider 2>&1 | grep -E 'passed|failed|^FAILED|^E '
27 passed in 1.00s
(exit 0)

$ make check 2>&1 | grep -E 'All checks|formatted|Success|Found|TOTAL|Required|passed|failed|Error|^FAILED'
All checks passed!
49 files already formatted
Success: no issues found in 49 source files
TOTAL     719      0    166      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 474 passed, 41 deselected in 23.35s ======================
(exit 0)
```

## Review round 2 fixes

Documentation only: the plan, README, design 5.3 and 6.5. No code changed.

```
$ make check 2>&1 | grep -E 'All checks|formatted|Success|Found|TOTAL|Required|passed|failed|Error|^FAILED'
All checks passed!
49 files already formatted
Success: no issues found in 49 source files
TOTAL     719      0    166      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 474 passed, 41 deselected in 22.09s ======================
(exit 0)
```

## Close-out

Documentation only, for review round 3: the plan's Key Discoveries now
call `\xff\xfe` a BOM-only UTF-16 body (`json_invalid`), and say invalid
UTF-8 and other read errors are FastAPI's own `400` ("There was an error
parsing the body"). The plan's Current State Analysis, design 5.3's
lead-in and the README's `422` row were corrected to match. No code or
test changed.

```
$ make check 2>&1 | grep -v '^ Container\|Creating\|Created\|Starting\|Started'
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
49 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 49 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 515 items / 41 deselected / 474 selected

tests/component/test_app.py ...                                          [  0%]
tests/component/test_errors.py ........................                  [  5%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/unit/test_asgi.py ......                                           [ 12%]
tests/unit/test_checks.py .............................................. [ 22%]
...............................................................          [ 35%]
tests/unit/test_config.py .............................................. [ 45%]
.............................                                            [ 51%]
tests/unit/test_errors.py .............                                  [ 54%]
tests/unit/test_indices.py .........................                     [ 59%]
tests/unit/test_logging.py ...................                           [ 63%]
tests/unit/test_main.py .......                                          [ 64%]
tests/unit/test_middleware.py ....                                       [ 65%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_pipelines.py .........                                   [ 69%]
tests/unit/test_redaction.py ........................................... [ 78%]
........................................................................ [ 93%]
..............                                                           [ 96%]
tests/unit/test_summary_model.py ................                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     719      0    166      0   100%

16 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 474 passed, 41 deselected in 20.87s ======================
(exit 0)
```
