---
date: "2026-12-07"
type: validation
ticket: "0021"
plan: meta/plans/2026-12-07-0021-radial-search-integration-test.md
---

# 0021: Radial Search Integration Test — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call. `make` exits 2
whenever its recipe fails. Long outputs were saved to a scratch file (`$S`,
the session scratchpad's `s21` folder) and filtered with `grep`, shown in
the command. `$TC` is the Makefile's `TEST_COMPOSE`
(`docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml`).
Scratch files, as in the plan: `$S/red/nevis_0021_no_steps.py` (sets
`app.bootstrap.checks.STEPS = ()` in `pytest_configure`), `$S/red.yml`
(mounts `$S/red` at `/red`, sets `PYTHONPATH: /red` and
`PYTEST_ADDOPTS: -p nevis_0021_no_steps tests/integration/test_radial_search.py`)
and `$S/mutant.yml` (shown below).

The dev stack was stopped with `make down` (which keeps its data) before
any `nevis-test` run, so the two stacks never ran together: in 0020, running
both tripped OpenSearch's memory circuit breaker. It was already down when
this ticket started, and was brought back with `make up` at the end.

## Phase 1: The test, written first

`tests/integration/test_radial_search.py` was written before any run. The
red run empties the startup check's steps, so the fresh `nevis-test`
cluster has no `documents` alias.

```
$ docker compose ps --format "{{.Service}} {{.Status}}"
(exit 0)

$ docker compose -p nevis-test ps -a --format "{{.Service}} {{.Status}}"; echo "(ps end)"
(ps end)
(exit 0)

$ make down 2>&1 | tail -4
 Network nevis_llm  Removing
 Network nevis_search  Removing
 Network nevis_search  Removed
 Network nevis_llm  Removed
(exit 0)

$ docker compose ps --format "{{.Service}} {{.Status}}"; echo "(ps end)"
(ps end)
(exit 0)

$ git status --porcelain app/ Makefile docker-compose.yml docker-compose.test.yml; echo "(status end)"
(status end)
(exit 0)

$ make test-integration TEST_COMPOSE="$TC -f $S/red.yml" > $S/red.out 2>&1; s=$?; grep -E "collected|PASSED|FAILED|passed|failed|Error|error|NotFound|404|test_radial|^E |^>|create\(|get_alias|Startup check" $S/red.out | grep -v "^ Container\|^ Network\|^ Volume"; (exit $s)
collected 1 item
tests/integration/test_radial_search.py F                                [100%]
_ test_radial_search_inside_hybrid_returns_only_documents_above_the_threshold __
    async def test_radial_search_inside_hybrid_returns_only_documents_above_the_threshold(
>       assert sorted(await opensearch.indices.get_alias(name="documents")) == ["documents-v1"]
tests/integration/test_radial_search.py:91: 
/opt/venv/lib/python3.12/site-packages/opensearchpy/_async/client/indices.py:996: in get_alias
    self._raise_error(
self = <AIOHttpConnection: http://opensearch:9200>, status_code = 404
raw_data = '{"error":"alias [documents] missing","status":404}'
    def _raise_error(
        error_message = raw_data
                error_message = additional_info.get("error", error_message)
                if isinstance(error_message, dict) and "type" in error_message:
                    error_message = error_message["type"]
        except (ValueError, TypeError) as err:
            logger.warning("Undecodable raw error response from server: %s", err)
>       raise HTTP_EXCEPTIONS.get(status_code, TransportError)(
            status_code, error_message, additional_info
E       opensearchpy.exceptions.NotFoundError: NotFoundError(404, 'alias [documents] missing', 'alias [documents] missing')
/opt/venv/lib/python3.12/site-packages/opensearchpy/connection/base.py:315: NotFoundError
WARNING  opensearch:base.py:280 DELETE http://opensearch:9200/client-emails-v1 [status:404 request:0.031s]
WARNING  opensearch:base.py:280 DELETE http://opensearch:9200/clients-v1 [status:404 request:0.005s]
WARNING  opensearch:base.py:280 DELETE http://opensearch:9200/documents-v1 [status:404 request:0.004s]
WARNING  opensearch:base.py:280 GET http://opensearch:9200/_alias/documents [status:404 request:0.012s]
FAILED tests/integration/test_radial_search.py::test_radial_search_inside_hybrid_returns_only_documents_above_the_threshold
============================== 1 failed in 1.03s ===============================
make: *** [Makefile:75: test-integration] Error 1
(exit 2)

$ make lint 2>&1 | tail -3
All checks passed!
docker compose run --rm tools ruff format --check
37 files already formatted
(exit 0)

$ make typecheck 2>&1 | tail -2
docker compose run --rm tools mypy
Success: no issues found in 37 source files
(exit 0)

```

Result: as planned. The dev stack was down before and after `make down`;
no `nevis-test` stack existed. `app/`, `Makefile` and the compose files are
unchanged. The red run collected one test, which failed at the alias guard
(line 91) with `NotFoundError(404, 'alias [documents] missing')`; `make`
exited 2. The only requests to OpenSearch before the failure were the
fixture's three index deletes (404, none existed) and the alias lookup:
the failure is before `create`, so nothing was written (the client logs
only failed requests, so the `grep` count of 0, run at the start of the
Phase 2 script and recorded there, is supporting, not proof;
the traceback's line is the proof). `make lint` and `make typecheck` pass.

## Phase 2: Green run

The first command checks the red run's output for writes (see Phase 1).

```
$ grep -cE "_create|PUT |POST " $S/red.out
0
(exit 1)

$ docker compose ps --format "{{.Service}} {{.Status}}"; echo "(ps end)"
(ps end)
(exit 0)

$ make test-integration > $S/green.out 2>&1; s=$?; grep -E "collected|test_radial_search|passed|failed" $S/green.out; (exit $s)
collected 265 items / 224 deselected / 41 selected
tests/integration/test_radial_search.py .                                [ 85%]
================ 41 passed, 224 deselected in 80.74s (0:01:20) =================
(exit 0)

$ make check > $S/check.out 2>&1; s=$?; grep -E "All checks passed|already formatted|Success:|passed|failed|TOTAL|Required test coverage" $S/check.out; (exit $s)
All checks passed!
37 files already formatted
Success: no issues found in 37 source files
TOTAL     422      0     96      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 224 passed, 41 deselected in 14.35s ======================
(exit 0)

```

Result: with the dev stack still down, `make test-integration` passed 41
tests (40 before this ticket), `test_radial_search.py` among them, exit 0.
`make check` passes: lint, typecheck, 224 unit and component tests,
coverage 100%.

## Phase 3: Threshold checks

The repo's test file isn't edited: a copy with `MIN_SIMILARITY` changed is
mounted over it.

```
$ sha256sum tests/integration/test_radial_search.py
cc2d2cd64e0812c44e87c00f1222458f91e2e87142ef14825d1291f628329315  tests/integration/test_radial_search.py
(exit 0)

$ sed "s/^MIN_SIMILARITY = 0.35$/MIN_SIMILARITY = 0.9/" tests/integration/test_radial_search.py > $S/mutant/test_radial_search.py
(exit 0)

$ grep -n "^MIN_SIMILARITY" $S/mutant/test_radial_search.py
12:MIN_SIMILARITY = 0.9
(exit 0)

$ diff tests/integration/test_radial_search.py $S/mutant/test_radial_search.py
12c12
< MIN_SIMILARITY = 0.35
---
> MIN_SIMILARITY = 0.9
(exit 1)

$ printf "services:\n  tools:\n    volumes:\n      - %s/mutant/test_radial_search.py:/app/tests/integration/test_radial_search.py:ro\n    environment:\n      PYTEST_ADDOPTS: tests/integration/test_radial_search.py\n" "$S" > $S/mutant.yml; cat $S/mutant.yml
services:
  tools:
    volumes:
      - /mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s21/mutant/test_radial_search.py:/app/tests/integration/test_radial_search.py:ro
    environment:
      PYTEST_ADDOPTS: tests/integration/test_radial_search.py
(exit 0)

$ make test-integration TEST_COMPOSE="$TC -f $S/mutant.yml" > $S/mutant0.9.out 2>&1; s=$?; grep -E "collected|test_radial_search.py|^E |^>|passed|failed" $S/mutant0.9.out; (exit $s)
collected 1 item
tests/integration/test_radial_search.py F                                [100%]
>       assert await found(opensearch, hybrid(QUERY, MIN_SIMILARITY)) == [bill["id"]]
E       AssertionError: assert [] == ['1db9bccd-36...55fa8067a8ba']
E         
E         Right contains one more item: '1db9bccd-3673-44ba-9a63-55fa8067a8ba'
E         Use -v to get more diff
tests/integration/test_radial_search.py:100: AssertionError
FAILED tests/integration/test_radial_search.py::test_radial_search_inside_hybrid_returns_only_documents_above_the_threshold
============================== 1 failed in 45.70s ==============================
(exit 2)

$ sed "s/^MIN_SIMILARITY = 0.35$/MIN_SIMILARITY = -0.5/" tests/integration/test_radial_search.py > $S/mutant/test_radial_search.py
(exit 0)

$ grep -n "^MIN_SIMILARITY" $S/mutant/test_radial_search.py
12:MIN_SIMILARITY = -0.5
(exit 0)

$ diff tests/integration/test_radial_search.py $S/mutant/test_radial_search.py
12c12
< MIN_SIMILARITY = 0.35
---
> MIN_SIMILARITY = -0.5
(exit 1)

$ printf "services:\n  tools:\n    volumes:\n      - %s/mutant/test_radial_search.py:/app/tests/integration/test_radial_search.py:ro\n    environment:\n      PYTEST_ADDOPTS: tests/integration/test_radial_search.py\n" "$S" > $S/mutant.yml; cat $S/mutant.yml
services:
  tools:
    volumes:
      - /mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s21/mutant/test_radial_search.py:/app/tests/integration/test_radial_search.py:ro
    environment:
      PYTEST_ADDOPTS: tests/integration/test_radial_search.py
(exit 0)

$ make test-integration TEST_COMPOSE="$TC -f $S/mutant.yml" > $S/mutant-0.5.out 2>&1; s=$?; grep -E "collected|test_radial_search.py|^E |^>|passed|failed" $S/mutant-0.5.out; (exit $s)
collected 1 item
tests/integration/test_radial_search.py F                                [100%]
>       assert await found(opensearch, hybrid(QUERY, MIN_SIMILARITY)) == [bill["id"]]
E       AssertionError: assert ['12718854-8b...69693fe3e404'] == ['12718854-8b...51483bceb418']
E         
E         Left contains one more item: 'f33a77da-8b4e-4781-b566-69693fe3e404'
E         Use -v to get more diff
tests/integration/test_radial_search.py:100: AssertionError
FAILED tests/integration/test_radial_search.py::test_radial_search_inside_hybrid_returns_only_documents_above_the_threshold
============================== 1 failed in 45.73s ==============================
(exit 2)

$ sha256sum tests/integration/test_radial_search.py
cc2d2cd64e0812c44e87c00f1222458f91e2e87142ef14825d1291f628329315  tests/integration/test_radial_search.py
(exit 0)

```

Result: as planned. At `0.9` (Lucene 0.95, far above the bill's cosine
0.579) the second check fails with `[] == [<bill id>]`; at `-0.5` (Lucene
0.25, far below the garden notes' 0.0072) it fails with both documents
against the bill alone. Both exit 2. The repo's test file has the same
SHA-256 before and after.

## End state

```
$ git status --porcelain; echo "(status end)"
 M meta/research/2026-12-01-search-api-architecture.md
?? tests/integration/test_radial_search.py
(status end)
(exit 0)

$ git status --porcelain app/ Makefile docker-compose.yml docker-compose.test.yml; echo "(status end)"
(status end)
(exit 0)

$ docker compose -p nevis-test ps -a --format "{{.Service}}"; echo "(ps end)"
(ps end)
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ docker compose ps --format "{{.Service}} {{.Status}}"
api Up 3 seconds
ollama Up 30 seconds (healthy)
opensearch Up 30 seconds (healthy)
(exit 0)

```

Result: only the test file and the design are changed at this point (the
plan's ticks and this file came after); nothing under `app/`, `Makefile` or
the compose files. No `nevis-test` container is left. The dev stack is back
up and healthy.

## Round 1 fixes

Review 1 found that the test never showed the garden notes could be found,
so "the bill alone" at 0.35 would pass even if they were never searchable.
A fourth check was added: the same `hybrid` query at
`BELOW_THE_GARDEN_NOTES = -0.5` (Lucene 0.25, far below the garden notes'
0.0072) returns both documents. The line numbers (91, 100) and the
SHA-256 (`cc2d2cd6…`) in Phases 1 to 3 are for the file before this fix
(commit `f620b4c`); the alias guard is now line 92 and the second check
line 101. The dev stack was stopped before the `nevis-test` runs.

```
$ docker compose ps --format "{{.Service}} {{.Status}}"; echo "(ps end)"
(ps end)
(exit 0)

$ make down 2>&1 | tail -4
 Network nevis_search  Removing
 Network nevis_llm  Removing
 Network nevis_search  Removed
 Network nevis_llm  Removed
(exit 0)

$ docker compose ps --format "{{.Service}} {{.Status}}"; echo "(ps end)"
(ps end)
(exit 0)

$ git diff --stat tests/integration/test_radial_search.py
 tests/integration/test_radial_search.py | 4 ++++
 1 file changed, 4 insertions(+)
(exit 0)

$ make test-integration > $S/r1-green.out 2>&1; s=$?; grep -E "collected|test_radial_search|passed|failed" $S/r1-green.out; (exit $s)
collected 265 items / 224 deselected / 41 selected
tests/integration/test_radial_search.py .                                [ 85%]
================ 41 passed, 224 deselected in 86.58s (0:01:26) =================
(exit 0)

$ sha256sum tests/integration/test_radial_search.py
c491c6022d0c79f1248d27ef5b1519d845e9f68e62ad80645ece73296c1e99be  tests/integration/test_radial_search.py
(exit 0)

$ sed "s/^    for body in (bill, garden):$/    for body in (bill,):/" tests/integration/test_radial_search.py > $S/mutant/test_radial_search.py
(exit 0)

$ diff tests/integration/test_radial_search.py $S/mutant/test_radial_search.py
95c95
<     for body in (bill, garden):
---
>     for body in (bill,):
(exit 1)

$ printf "services:\n  tools:\n    volumes:\n      - %s/mutant/test_radial_search.py:/app/tests/integration/test_radial_search.py:ro\n    environment:\n      PYTEST_ADDOPTS: tests/integration/test_radial_search.py\n" "$S" > $S/mutant.yml; cat $S/mutant.yml
services:
  tools:
    volumes:
      - /mnt/c/Users/David/AppData/Local/Temp/claude/s/869521755405/scratchpad/s21/mutant/test_radial_search.py:/app/tests/integration/test_radial_search.py:ro
    environment:
      PYTEST_ADDOPTS: tests/integration/test_radial_search.py
(exit 0)

$ make test-integration TEST_COMPOSE="$TC -f $S/mutant.yml" > $S/r1-no-garden.out 2>&1; s=$?; grep -E "collected|test_radial_search.py|^E |^>|passed|failed" $S/r1-no-garden.out; (exit $s)
collected 1 item
tests/integration/test_radial_search.py F                                [100%]
>       assert sorted(await found(opensearch, hybrid(QUERY, BELOW_THE_GARDEN_NOTES))) == sorted(
E       AssertionError: assert ['f1196732-bd...4057e0559206'] == ['48c7652c-8d...4057e0559206']
E         
E         At index 0 diff: 'f1196732-bdc6-4e57-ab75-4057e0559206' != '48c7652c-8dd7-4f04-8e39-7cbad77df221'
E         Right contains one more item: 'f1196732-bdc6-4e57-ab75-4057e0559206'
E         Use -v to get more diff
tests/integration/test_radial_search.py:103: AssertionError
FAILED tests/integration/test_radial_search.py::test_radial_search_inside_hybrid_returns_only_documents_above_the_threshold
============================== 1 failed in 44.98s ==============================
(exit 2)

$ sha256sum tests/integration/test_radial_search.py
c491c6022d0c79f1248d27ef5b1519d845e9f68e62ad80645ece73296c1e99be  tests/integration/test_radial_search.py
(exit 0)

$ make check > $S/r1-check.out 2>&1; s=$?; grep -E "All checks passed|already formatted|Success:|passed|failed|TOTAL|Required test coverage|Would reformat|error" $S/r1-check.out; (exit $s)
All checks passed!
37 files already formatted
Success: no issues found in 37 source files
TOTAL     422      0     96      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 224 passed, 41 deselected in 13.59s ======================
(exit 0)

```

Result: with the dev stack down, `make test-integration` passed 41 tests,
`test_radial_search.py` among them, with the new check, exit 0. A scratch
copy that saves only the bill (the only change, line 95), mounted over the
test file, passes the first three checks and fails on the new one (line
103): one document against two, exit 2. The repo's test file has the same
SHA-256 before and after. `make check` passes: lint, format, typecheck, 224
tests, coverage 100%.

```
$ git status --porcelain; echo "(status end)"
 M meta/plans/2026-12-07-0021-radial-search-integration-test.md
 M meta/research/2026-12-01-search-api-architecture.md
 M meta/tickets/0021-radial-search-integration-test.md
 M meta/validations/2026-12-07-0021-radial-search-integration-test.md
 M tests/integration/test_radial_search.py
(status end)
(exit 0)

$ git status --porcelain app/ Makefile docker-compose.yml docker-compose.test.yml; echo "(status end)"
(status end)
(exit 0)

$ docker compose -p nevis-test ps -a --format "{{.Service}}"; echo "(ps end)"
(ps end)
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

$ docker compose ps --format "{{.Service}} {{.Status}}"
api Up 3 seconds
ollama Up 45 seconds (healthy)
opensearch Up 45 seconds (healthy)
(exit 0)

```

Result: only the test file and the four documents are changed; nothing
under `app/`, `Makefile` or the compose files. No `nevis-test` container is
left. The dev stack is back up and healthy.
