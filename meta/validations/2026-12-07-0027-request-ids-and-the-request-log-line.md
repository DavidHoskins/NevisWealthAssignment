---
date: "2026-12-07"
type: validation
ticket: "0027"
plan: meta/plans/2026-12-07-0027-request-ids-and-the-request-log-line.md
---

# 0027: Request IDs and the Request Log Line — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call. `make` exits 2
whenever its recipe fails. `$ cmd` is the command, then its output, then
`(exit N)` (the exit of the whole pipeline). `grep -c` exits 1 when it
counts 0. `wait_api` and `json_check` are the 0025 helpers (0025 plan,
Phase 3). `null_before_first_request` parses the api's lines in the `tools`
container and checks that every line before the first request line
(`uvicorn.access` or `app.api.middleware`) has `request_id` `null`:

```
null_before_first_request() { docker compose run --rm -T tools python -c '
import json, sys
lines = [json.loads(l) for l in sys.stdin.read().splitlines()]
before = []
for line in lines:
    if line["logger"] in ("uvicorn.access", "app.api.middleware"):
        break
    before.append(line)
ids = {line["request_id"] for line in before}
print(f"{len(before)} lines before the first request, request_id values: {ids}")
sys.exit(0 if ids == {None} else 1)'; }
```

## Phase 1: Failing tests

The tests (`tests/component/test_request_id.py`, `tests/unit/test_middleware.py`,
the changes to `tests/unit/test_logging.py`, and the fixtures moved to
`tests/conftest.py` and added to `tests/component/conftest.py`) were
written before any change under `app/`.

### First red run

```
$ git status --porcelain app/; echo "(status end)"
(status end)
(exit 0)

$ make lint 2>&1 | grep -E "^[A-Z]+[0-9]+|-->|Found|Error|would|reformat|passed"
I001 [*] Import block is un-sorted or un-formatted
 --> tests/unit/test_middleware.py:1:1
Found 1 error.
make: *** [Makefile:58: lint] Error 1
(exit 2)

$ make typecheck 2>&1 | grep -v "^ Container\|Creating\|Created\|Starting\|Started"
docker compose run --rm tools mypy
tests/unit/test_middleware.py:6: error: Cannot find implementation or library stub for module named "app.api.middleware"  [import-not-found]
tests/unit/test_middleware.py:6: note: See https://mypy.readthedocs.io/en/stable/running_mypy.html#missing-imports
tests/unit/test_middleware.py:7: error: Module "app.logging.setup" has no attribute "REQUEST_ID"  [attr-defined]
tests/unit/test_logging.py:15: error: Module "app.logging.setup" has no attribute "REQUEST_ID"  [attr-defined]
tests/unit/test_logging.py:15: error: Module "app.logging.setup" has no attribute "add_request_id"  [attr-defined]
Found 4 errors in 2 files (checked 44 source files)

make: *** [Makefile:65: typecheck] Error 1
(exit 2)

$ make test-unit 2>&1 | tail -8
E   ModuleNotFoundError: No module named 'app.api'
=========================== short test summary info ============================
ERROR tests/unit/test_logging.py
ERROR tests/unit/test_middleware.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
======================= 71 deselected, 2 errors in 4.49s =======================

make: *** [Makefile:68: test-unit] Error 2
(exit 2)

$ make test-unit TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/unit/test_logging.py
ERROR tests/unit/test_middleware.py
================= 384 passed, 71 deselected, 2 errors in 9.22s =================
(exit 2)

$ make test-component 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|^E  .*Error'
E   ImportError: cannot import name 'REQUEST_ID' from 'app.logging.setup' (/app/app/logging/setup.py)
E   ModuleNotFoundError: No module named 'app.api'
ERROR tests/unit/test_logging.py
ERROR tests/unit/test_middleware.py
(exit 2)

$ make test-component TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/unit/test_logging.py
ERROR tests/unit/test_middleware.py
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[async-3f2b8a9e-6c1d-4e5f-9a7b-1c2d3e4f5a6b]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[async-abc_DEF-123]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[async-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[sync-3f2b8a9e-6c1d-4e5f-9a7b-1c2d3e4f5a6b]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[sync-abc_DEF-123]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[sync-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-None]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-has space]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-jane.doe@neviswealth.com]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-a/b]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-a;b]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-None]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-has space]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-jane.doe@neviswealth.com]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-a/b]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-a;b]
FAILED tests/component/test_request_id.py::test_each_request_gets_its_own_id
FAILED tests/component/test_request_id.py::test_the_first_of_several_headers_is_used
FAILED tests/component/test_request_id.py::test_the_request_line_has_method_path_status_and_duration_but_no_query
FAILED tests/component/test_request_id.py::test_error_responses_carry_the_id[GET-/no-such-path-404]
FAILED tests/component/test_request_id.py::test_error_responses_carry_the_id[POST-/openapi.json-405]
FAILED tests/component/test_request_id.py::test_an_unhandled_error_still_gets_the_id_and_a_request_line
FAILED tests/component/test_request_id.py::test_the_path_goes_through_the_redaction_patterns
============ 27 failed, 3 passed, 425 deselected, 2 errors in 6.00s ============
(exit 2)

$ make test-component TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^E  ' | sort | uniq -c
      1 E         
      1 E         Right contains one more item: 'first'
      1 E         Use -v to get more diff
      1 E       AssertionError: assert [] == ['first']
     22 E       KeyError: 'X-Request-ID'
      4 E       ValueError: not enough values to unpack (expected 1, got 0)
      1 E   ImportError: cannot import name 'REQUEST_ID' from 'app.logging.setup' (/app/app/logging/setup.py)
      1 E   ModuleNotFoundError: No module named 'app.api'
(exit 2)

```

As expected: lint fails only on I001 in `test_middleware.py` (the import of
the missing `app.api.middleware`); mypy fails only on `REQUEST_ID`,
`add_request_id` and `app.api.middleware`; `make test-unit` stops at
collection on the two files (exit 2); with `--continue-on-collection-errors`
the other 384 unit tests pass; every test in `test_request_id.py` fails and
the three in `test_app.py` pass.

### Second red run, after a test fix

The first green run (below) showed that the component tests' `logs`
fixture read `capsys`, but `configure_logging` ran in the fixture, during
setup, when `sys.stdout` is still pytest's global capture, not `capsys`'s
stream (pytest 9.2). The handler wrote to a stream the test never read, so
those tests could not have passed. The fixture was changed to point the
handler at its own `io.StringIO` (fixture `output`); AC3's test checks that
stream plus `capsys`' stdout and stderr. The red run was repeated with the
production changes set aside (`git stash push -u -- app/`, then
`git stash pop`, on the host; nothing committed):

```
$ git status --porcelain app/; echo "(status end)"
(status end)
(exit 0)

$ make test-component TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
ERROR tests/unit/test_logging.py
ERROR tests/unit/test_middleware.py
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[async-3f2b8a9e-6c1d-4e5f-9a7b-1c2d3e4f5a6b]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[async-abc_DEF-123]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[async-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[sync-3f2b8a9e-6c1d-4e5f-9a7b-1c2d3e4f5a6b]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[sync-abc_DEF-123]
FAILED tests/component/test_request_id.py::test_a_valid_request_id_is_returned_and_logged[sync-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-None]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-has space]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-jane.doe@neviswealth.com]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-a/b]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[async-a;b]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-None]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-has space]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-jane.doe@neviswealth.com]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-a/b]
FAILED tests/component/test_request_id.py::test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid[sync-a;b]
FAILED tests/component/test_request_id.py::test_each_request_gets_its_own_id
FAILED tests/component/test_request_id.py::test_the_first_of_several_headers_is_used
FAILED tests/component/test_request_id.py::test_the_request_line_has_method_path_status_and_duration_but_no_query
FAILED tests/component/test_request_id.py::test_error_responses_carry_the_id[GET-/no-such-path-404]
FAILED tests/component/test_request_id.py::test_error_responses_carry_the_id[POST-/openapi.json-405]
FAILED tests/component/test_request_id.py::test_an_unhandled_error_still_gets_the_id_and_a_request_line
FAILED tests/component/test_request_id.py::test_the_path_goes_through_the_redaction_patterns
============ 27 failed, 3 passed, 425 deselected, 2 errors in 9.43s ============
(exit 2)

$ make test-component TOOLS='docker compose run --rm -e PYTEST_ADDOPTS=--continue-on-collection-errors tools' 2>&1 | grep -E '^E  ' | sort | uniq -c
      1 E         
      1 E         Right contains one more item: 'first'
      1 E         Use -v to get more diff
      1 E       AssertionError: assert [] == ['first']
     22 E       KeyError: 'X-Request-ID'
      4 E       ValueError: not enough values to unpack (expected 1, got 0)
      1 E   ImportError: cannot import name 'REQUEST_ID' from 'app.logging.setup' (/app/app/logging/setup.py)
      1 E   ModuleNotFoundError: No module named 'app.api.middleware'
(exit 2)

```

Every test in `test_request_id.py` still fails (no header: `KeyError`; no
request line), and the three in `test_app.py` pass. (`app/api/__pycache__`,
ignored by git, stayed behind, hence `No module named 'app.api.middleware'`
rather than `'app.api'`.)

### Phase 3 commands, before

On the dev stack before any change under `app/` (same `git status` check as
above, run just before).

```
$ source /tmp/helpers27.sh; make up 2>&1 | tail -3 && wait_api
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ source /tmp/helpers27.sh; docker compose logs --no-log-prefix api | json_check
16 lines, 0 not JSON
(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
1
(exit 0)

$ source /tmp/helpers27.sh; docker compose logs --no-log-prefix api | null_before_first_request
16 lines before the first request, request_id values: {None}
(exit 0)

$ curl -s -D - -o /dev/null 'http://127.0.0.1:8000/no-such-path?q=john.doe@neviswealth.com&name=Jane+Roe'
HTTP/1.1 404 Not Found
date: Mon, 07 Dec 2026 22:08:58 GMT
server: uvicorn
content-length: 22
content-type: application/json

(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Roe\|q=\|john'
1
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Roe\|q=\|john'
{"request_id": null, "level": "INFO", "logger": "uvicorn.access", "event": "172.20.0.1:43444 - \"GET /no-such-path?q=j***@neviswealth.com&name=Jane+Roe HTTP/1.1\" 404", "timestamp": "2026-12-07T22:08:58.754573+00:00"}
(exit 0)

$ docker compose logs --no-log-prefix api | grep -c uvicorn.access
1
(exit 0)

$ docker compose logs --no-log-prefix api | grep '"Request handled"'
(exit 1)

$ curl -s -D - -o /dev/null -H 'X-Request-ID: probe-0027' http://127.0.0.1:8000/docs
HTTP/1.1 200 OK
date: Mon, 07 Dec 2026 22:09:02 GMT
server: uvicorn
content-length: 1006
content-type: text/html; charset=utf-8

(exit 0)

$ docker compose logs --no-log-prefix api | grep -c '"request_id": "probe-0027"'
0
(exit 1)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0027"'
(exit 1)

$ curl -s -D - -o /dev/null -H 'X-Request-ID: bad id!' http://127.0.0.1:8000/docs
HTTP/1.1 200 OK
date: Mon, 07 Dec 2026 22:09:03 GMT
server: uvicorn
content-length: 1006
content-type: text/html; charset=utf-8

(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'bad id'
0
(exit 1)

$ source /tmp/helpers27.sh; docker compose logs --no-log-prefix api | json_check
19 lines, 0 not JSON
(exit 0)

$ docker compose logs --no-log-prefix --tail 4 api
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)", "timestamp": "2026-12-07T22:08:54.014669+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.access", "event": "172.20.0.1:43444 - \"GET /no-such-path?q=j***@neviswealth.com&name=Jane+Roe HTTP/1.1\" 404", "timestamp": "2026-12-07T22:08:58.754573+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.access", "event": "172.20.0.1:43456 - \"GET /docs HTTP/1.1\" 200", "timestamp": "2026-12-07T22:09:02.311212+00:00"}
{"request_id": null, "level": "INFO", "logger": "uvicorn.access", "event": "172.20.0.1:43472 - \"GET /docs HTTP/1.1\" 200", "timestamp": "2026-12-07T22:09:04.033796+00:00"}
(exit 0)

```

As expected before the change: no `x-request-id` header; the access line
holds `name=Jane+Roe` (the email masked by 0026), so both counts are 1; no
`Request handled` line; `probe-0027` in no line. Every line is JSON, the
startup line is there once, and every line before the first request has
`request_id` `null`.

## Phase 2: Implementation

### First runs of `make check`

Two runs failed on `ruff format --check` only (a signature that fits on
one line, and a trailing blank line, both in `test_request_id.py`); fixed
by hand:

```
$ make check 2>&1 | grep -vE "^ Container|Creating|Created|Starting|Started" | grep -E "^[A-Z]+[0-9]+ |-->|Found|error|Success|^(FAILED|ERROR)|passed|failed|TOTAL|Required|would|^E  " 
All checks passed!
unformatted: File would be reformatted
   --> tests/component/test_request_id.py:116:53
1 file would be reformatted, 45 files already formatted
(exit 2)

$ make check 2>&1 | grep -vE "^ Container|Creating|Created|Starting|Started" | grep -E "^[A-Z]+[0-9]+ |-->|Found|error|Success|^(FAILED|ERROR)|passed|failed|TOTAL|Required|would|^E  " 
All checks passed!
unformatted: File would be reformatted
   --> tests/component/test_request_id.py:190:1
1 file would be reformatted, 45 files already formatted
(exit 2)

```

The next run (lint and mypy clean) failed 29 tests. 27 were the component
tests, from the `capsys` fixture bug written up above. The other two were
0026 tests in `test_redaction.py` that logged through `uvicorn.access`,
which no longer writes (the plan missed them):

```
$ make check 2>&1 | grep -vE "^ Container|Creating|Created|Starting|Started" | grep -E "^[A-Z]+[0-9]+ |-->|Found|error|Success|^(FAILED|ERROR)|passed|failed|TOTAL|Required|would|^E  " 
All checks passed!
Success: no issues found in 46 source files
E       AssertionError: assert [] == ['fe9f12e2-cd...d53ea153a1b5']
E         Right contains 2 more items, first extra item: 'fe9f12e2-cda1-490a-954f-55f8f7c09b83'
E         Use -v to get more diff
___________ test_error_responses_carry_the_id[GET-/no-such-path-404] ___________
    async def test_error_responses_carry_the_id(
__________ test_error_responses_carry_the_id[POST-/openapi.json-405] ___________
    async def test_error_responses_carry_the_id(
_________ test_an_unhandled_error_still_gets_the_id_and_a_request_line _________
    async def test_an_unhandled_error_still_gets_the_id_and_a_request_line(
            ("uvicorn.error", logging.INFO),
TOTAL     652      0    150      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
FAILED tests/component/test_request_id.py::test_each_request_gets_its_own_id
FAILED tests/component/test_request_id.py::test_the_first_of_several_headers_is_used
FAILED tests/component/test_request_id.py::test_the_request_line_has_method_path_status_and_duration_but_no_query
FAILED tests/component/test_request_id.py::test_error_responses_carry_the_id[GET-/no-such-path-404]
FAILED tests/component/test_request_id.py::test_error_responses_carry_the_id[POST-/openapi.json-405]
FAILED tests/component/test_request_id.py::test_an_unhandled_error_still_gets_the_id_and_a_request_line
FAILED tests/component/test_request_id.py::test_the_path_goes_through_the_redaction_patterns
FAILED tests/unit/test_redaction.py::test_a_third_party_record_is_redacted[uvicorn.access-20]
FAILED tests/unit/test_redaction.py::test_an_encoded_email_on_the_access_line_is_masked
================ 29 failed, 407 passed, 41 deselected in 25.50s ================
(exit 2)

```

(The 20 `FAILED ...::test_a_valid...`/`test_a_missing...` lines and their
`ValueError: not enough values to unpack` lines are left out here.)

`test_a_third_party_record_is_redacted` now uses `uvicorn` in place of
`uvicorn.access`, and `test_an_encoded_email_on_the_access_line_is_masked`
became `test_an_encoded_email_in_a_request_line_is_masked`, logging the
same line through `app.example`.

### `make check` (AC5)

```
$ make check 2>&1 | grep -vE "^ Container|Creating|Created|Starting|Started" | grep -E "^[A-Z]+[0-9]+ |-->|Found|error|Success|^(FAILED|ERROR)|passed|failed|TOTAL|Required|would|^E  " 
All checks passed!
Success: no issues found in 46 source files
TOTAL     652      0    150      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 436 passed, 41 deselected in 16.08s ======================
(exit 0)

```

### `make test-integration`

```
$ make test-integration 2>&1 | grep -E "^(FAILED|ERROR)|passed|failed|error"
================ 41 passed, 436 deselected in 82.43s (0:01:22) =================
(exit 0)

```

## Phase 3: Command checks, after

After Phase 2, `make up` rebuilt the `runtime` image (its `CMD` unchanged).

```
$ source /tmp/helpers27.sh; make up 2>&1 | tail -3 && wait_api
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ source /tmp/helpers27.sh; docker compose logs --no-log-prefix api | json_check
16 lines, 0 not JSON
(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
1
(exit 0)

$ source /tmp/helpers27.sh; docker compose logs --no-log-prefix api | null_before_first_request
16 lines before the first request, request_id values: {None}
(exit 0)

$ curl -s -D - -o /dev/null 'http://127.0.0.1:8000/no-such-path?q=john.doe@neviswealth.com&name=Jane+Roe'
HTTP/1.1 404 Not Found
date: Mon, 07 Dec 2026 22:17:29 GMT
server: uvicorn
content-length: 22
content-type: application/json
x-request-id: 4a2d1453-28a0-4abb-ac39-8629bc4a3cf9

(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Roe\|q=\|john'
0
(exit 1)

$ docker compose logs --no-log-prefix api | grep 'Roe\|q=\|john'
(exit 1)

$ docker compose logs --no-log-prefix api | grep -c uvicorn.access
0
(exit 1)

$ docker compose logs --no-log-prefix api | grep '"Request handled"'
{"request_id": "4a2d1453-28a0-4abb-ac39-8629bc4a3cf9", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/no-such-path", "status": 404, "duration_ms": 0.66, "timestamp": "2026-12-07T22:17:30.110559+00:00"}
(exit 0)

$ curl -s -D - -o /dev/null -H 'X-Request-ID: probe-0027' http://127.0.0.1:8000/docs
HTTP/1.1 200 OK
date: Mon, 07 Dec 2026 22:17:33 GMT
server: uvicorn
content-length: 1006
content-type: text/html; charset=utf-8
x-request-id: probe-0027

(exit 0)

$ docker compose logs --no-log-prefix api | grep -c '"request_id": "probe-0027"'
1
(exit 0)

$ docker compose logs --no-log-prefix api | grep '"request_id": "probe-0027"'
{"request_id": "probe-0027", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/docs", "status": 200, "duration_ms": 0.73, "timestamp": "2026-12-07T22:17:33.820128+00:00"}
(exit 0)

$ curl -s -D - -o /dev/null -H 'X-Request-ID: bad id!' http://127.0.0.1:8000/docs
HTTP/1.1 200 OK
date: Mon, 07 Dec 2026 22:17:34 GMT
server: uvicorn
content-length: 1006
content-type: text/html; charset=utf-8
x-request-id: 2ee55d94-b0a8-4511-aec4-638a6808e531

(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'bad id'
0
(exit 1)

$ source /tmp/helpers27.sh; docker compose logs --no-log-prefix api | json_check
19 lines, 0 not JSON
(exit 0)

$ docker compose logs --no-log-prefix --tail 4 api
{"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)", "timestamp": "2026-12-07T22:17:25.482444+00:00"}
{"request_id": "4a2d1453-28a0-4abb-ac39-8629bc4a3cf9", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/no-such-path", "status": 404, "duration_ms": 0.66, "timestamp": "2026-12-07T22:17:30.110559+00:00"}
{"request_id": "probe-0027", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/docs", "status": 200, "duration_ms": 0.73, "timestamp": "2026-12-07T22:17:33.820128+00:00"}
{"request_id": "2ee55d94-b0a8-4511-aec4-638a6808e531", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/docs", "status": 200, "duration_ms": 0.57, "timestamp": "2026-12-07T22:17:35.519069+00:00"}
(exit 0)

```

As expected: the `404` carries `x-request-id` with a UUID; no line holds
`Roe`, `q=` or `john`, and none is from `uvicorn.access`; the one
`Request handled` line has `"path": "/no-such-path"`, `"status": 404` and
the header's ID (command 1, AC4). `probe-0027` is returned and is on
exactly one line, the request line (command 2). `bad id!` is replaced by a
new UUID and appears in no line (command 3). Every line is JSON, the
startup line is there once, and every line before the first request has
`request_id` `null` (command 4).

## Deviations

- `make test-component` in Phase 1 also collects the unit files, so it
  stopped on the same two collection errors before running any component
  test. It was run with `--continue-on-collection-errors` as well, like
  `make test-unit`.
- The component tests' `logs` fixture was fixed after the first green run
  (above), and the red run repeated.
- Two 0026 tests in `test_redaction.py` relied on the access log and were
  changed (above).

## Simplify

`tests/component/test_request_id.py` only; no production code changed.

- `headers_for` was used by one test. It is removed, and its expression is
  written inline in
  `test_a_missing_or_invalid_request_id_is_replaced_by_a_new_uuid`.
- The same test parsed the returned ID twice. It now parses it once into
  `parsed`.

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
46 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 46 source files
docker compose run --rm tools pytest -m "unit or component" --cov
...
TOTAL     652      0    150      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 436 passed, 41 deselected in 24.89s ======================
(exit 0)
```

## Close-out

After the documentation fixes from review round 1 (README, this file, the
plan; no code changed):

```
$ make check 2>&1 | grep -vE "^ Container|Creating|Created|Starting|Started"
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
46 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 46 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 477 items / 41 deselected / 436 selected

tests/component/test_app.py ...                                          [  0%]
tests/component/test_request_id.py ...........................           [  6%]
tests/unit/test_asgi.py ......                                           [  8%]
tests/unit/test_checks.py .............................................. [ 18%]
...............................................................          [ 33%]
tests/unit/test_config.py .............................................. [ 43%]
.............................                                            [ 50%]
tests/unit/test_indices.py .........................                     [ 56%]
tests/unit/test_logging.py ...................                           [ 60%]
tests/unit/test_main.py .......                                          [ 62%]
tests/unit/test_middleware.py ...                                        [ 62%]
tests/unit/test_ollama.py ........                                       [ 64%]
tests/unit/test_pipelines.py .........                                   [ 66%]
tests/unit/test_redaction.py ........................................... [ 76%]
........................................................................ [ 93%]
..............                                                           [ 96%]
tests/unit/test_summary_model.py ................                        [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL     652      0    150      0   100%

15 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 436 passed, 41 deselected in 21.84s ======================
(exit 0)
```
