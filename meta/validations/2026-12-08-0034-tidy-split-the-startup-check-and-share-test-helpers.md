---
date: "2026-12-08"
type: validation
ticket: "0034"
plan: meta/plans/2026-12-08-0034-tidy-split-the-startup-check-and-share-test-helpers.md
---

# 0034: Tidy: Split the Startup Check and Share Test Helpers — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`, each block as one script in one `wsl` call, with stderr
merged into stdout. `$ cmd` is the command, then its output, then
`(exit N)` (the exit of the whole pipeline). `make` exits 2 when its recipe
fails; `grep` exits 1 when it finds nothing; `test -e` exits 1 when the file
is missing. `$S` is the session scratchpad
(`/mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/s34`),
mounted read-only into the `tools` container for the mypy check.
`$S/no_ollama.py` builds a `StartupContext` from settings and an OpenSearch
client alone; its import line is shown with each run. No command reads or
prints `.env`.

## Before (Phase 1, item 1)

Run before any file changed. `no_ollama.py` imports `StartupContext` from
`app.bootstrap.checks`.

```
$ git status --porcelain; git branch --show-current
ticket/0034-tidy-split-the-startup-check-and-share-test-helpers
(exit 0)

$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
474/600 tests collected (126 deselected) in 4.23s
(exit 0)

$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
84/600 tests collected (516 deselected) in 3.72s
(exit 0)

$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
42/600 tests collected (558 deselected) in 5.38s
(exit 0)

$ docker compose run --rm -T -v "$S:/scratch:ro" tools mypy /scratch/no_ollama.py
Success: no issues found in 1 source file
(exit 0)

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

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ make ps 2>&1 | grep -E 'NAME|nevis-'
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          57 seconds ago   Up 14 seconds (healthy)   127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       9 hours ago      Up 56 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   9 hours ago      Up 56 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
1
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Startup check passed'
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.checks", "event": "Startup check passed", "timestamp": "2026-12-08T02:43:18.579452+00:00"}
(exit 0)

$ make check 2>&1 | grep -E 'passed|failed|TOTAL|Required test coverage|Success|error|Found|All checks' 
All checks passed!
Success: no issues found in 58 source files
tests/component/test_errors.py ........................                  [  8%]
tests/unit/test_errors.py ..............                                 [ 56%]
TOTAL     830      0    192      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 558 passed, 42 deselected in 24.02s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
================ 42 passed, 558 deselected in 79.92s (0:01:19) =================
(exit 0)
```

## Phase 1: shared test helpers and the test tidies

Only files under `tests/` changed. `make format` (run before the checks)
reformatted two of the edited test files.

```
$ git status --porcelain app/; echo '(status end)'
(status end)
(exit 0)

$ grep -rn 'tests.unit.fakes\|from tests.integration.test_' tests
grep: tests/unit/__pycache__/conftest.cpython-312-pytest-9.2.0.pyc: binary file matches
grep: tests/unit/__pycache__/fakes.cpython-312.pyc: binary file matches
(exit 0)

$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
475/601 tests collected (126 deselected) in 4.33s
(exit 0)

$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
84/601 tests collected (517 deselected) in 4.64s
(exit 0)

$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
42/601 tests collected (559 deselected) in 4.68s
(exit 0)

$ make check 2>&1 | grep -E 'passed|failed|TOTAL|Required test coverage|Success|error|Found|All checks|already formatted'
All checks passed!
60 files already formatted
Success: no issues found in 60 source files
tests/component/test_errors.py ........................                  [  8%]
tests/unit/test_errors.py ..............                                 [ 56%]
TOTAL     830      0    192      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 559 passed, 42 deselected in 26.09s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
================ 42 passed, 559 deselected in 79.80s (0:01:19) =================
(exit 0)
```

The grep matched only stale bytecode (`__pycache__` of the moved
`tests/unit/fakes.py` and of an older `tests/unit/conftest.py`), so it was
run again on the sources alone:

```
$ grep -rn --include=*.py 'tests.unit.fakes\|from tests.integration.test_' tests
(exit 1)
```

Counts: unit 475 (474 plus the stepped-clock test), component 84,
integration 42.

## Phase 2: split `checks.py`

`make format` reformatted one test file; `ruff check` then flagged the
import order in `tests/unit/test_main.py` and `app/bootstrap/runner.py`,
both fixed by reordering the import lines before these checks. The
`checks` grep runs with `--include=*.py`, so stale bytecode doesn't match
(see Phase 1).

```
$ test -e app/bootstrap/checks.py
(exit 1)

$ grep -rn --include=*.py 'bootstrap.checks\|bootstrap import checks' app tests
tests/unit/test_redaction.py:457:        '  File "/app/app/bootstrap/checks.py", line 474, in check_ollama\n'
tests/unit/test_redaction.py:458:        "app.bootstrap.checks.StartupCheckError: Ollama at "
(exit 0)

$ grep -rnE 'app\.bootstrap\.steps\.[a-z_]+' app --include=*.py | grep -v '^app/bootstrap/'
(exit 1)

$ grep -rn 'app.bootstrap' app --include=*.py | grep -v '^app/bootstrap/'
app/api/dependencies.py:7:from app.bootstrap.context import StartupContext
app/api/routes/health.py:8:from app.bootstrap.context import StartupContext
app/main.py:14:from app.bootstrap.context import StartupContext
app/main.py:15:from app.bootstrap.runner import Step, run_startup_check
app/main.py:16:from app.bootstrap.steps import STEPS
app/services/health.py:6:from app.bootstrap.context import StartupContext
app/services/health.py:7:from app.bootstrap.ollama import TAGS_PATH, is_listed, listed_names
app/services/health.py:8:from app.bootstrap.opensearch import READY_STATUSES
app/services/health.py:9:from app.bootstrap.runner import NotReady
(exit 0)

$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
475/601 tests collected (126 deselected) in 4.35s
(exit 0)

$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
84/601 tests collected (517 deselected) in 3.99s
(exit 0)

$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
42/601 tests collected (559 deselected) in 4.90s
(exit 0)

$ make check 2>&1 | grep -E 'passed|failed|TOTAL|Required test coverage|Success|error|Found|All checks|already formatted'
All checks passed!
76 files already formatted
Success: no issues found in 76 source files
tests/component/test_errors.py ........................                  [  8%]
tests/unit/test_errors.py ..............                                 [ 57%]
TOTAL     872      0    192      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 559 passed, 42 deselected in 27.08s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
================ 42 passed, 559 deselected in 81.39s (0:01:21) =================
(exit 0)
```

AC1: no `app.bootstrap.steps.<module>` import outside `app/bootstrap`; the
only `steps` import there is `app/main.py:16`, `from app.bootstrap.steps
import STEPS`. Counts unchanged from Phase 1.

## Phase 3: the required Ollama client and the reworded message

### Red run

The tests were changed first: `tests/unit/test_context.py` (new
`test_the_context_needs_an_ollama_client`, the model-ID test renamed),
`tests/unit/steps/test_pipelines.py` (matches `which the embedding model
step sets`), and the removal of
`steps/test_summary_model.py::test_the_step_needs_the_ollama_client` and of
`test_health.py::test_ollama_is_down_when[no-client]` with
`no_ollama_client`. The checksums of every file under `app/` were taken
just before the red run.

```
$ find app -type f -not -path '*/__pycache__/*' | sort | xargs sha256sum > $S/sha-before.txt; wc -l < $S/sha-before.txt
34
(exit 0)

$ make format 2>&1 | grep -v "$NOISE"
docker compose run --rm tools ruff format
1 file reformatted, 75 files left unchanged
(exit 0)

$ make lint 2>&1 | grep -v "$NOISE"
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
76 files already formatted
(exit 0)

$ make typecheck 2>&1 | grep -v "$NOISE"
docker compose run --rm tools mypy
Success: no issues found in 76 source files
(exit 0)

$ make test-unit 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
FAILED tests/unit/steps/test_pipelines.py::test_a_pipeline_step_without_the_model_id_stops_startup[ingest]
FAILED tests/unit/steps/test_pipelines.py::test_a_pipeline_step_without_the_model_id_stops_startup[search]
FAILED tests/unit/test_context.py::test_the_context_needs_an_ollama_client - ...
================ 3 failed, 471 passed, 126 deselected in 16.25s ================
(exit 2)

$ make test-component 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
====================== 84 passed, 516 deselected in 6.93s ======================
(exit 0)
```

`$NOISE` filters compose's container progress lines. `make format`
reformatted `tests/unit/steps/test_summary_model.py` (a blank line left by
the removed test). Exactly the three planned tests fail.

Deviation: the plan lists removing `test_main.py`'s two `assert
context.ollama is not None` lines under the red tests. While `ollama` is
still optional, removing them makes `make typecheck` fail (`context.ollama`
is used after them), which the red run's criteria forbid. They were
removed with the code change instead.

### Green

The code change: `context.py` (`ollama` required), `steps/summary_model.py`
and `services/health.py` (no `None` check), `steps/pipelines.py` (the
reworded message); and `test_main.py`'s two asserts. `no_ollama_context.py`
is the same check as `no_ollama.py`, importing from `app.bootstrap.context`.

```
$ find app -type f -not -path '*/__pycache__/*' | sort | xargs sha256sum > $S/sha-after.txt; diff $S/sha-before.txt $S/sha-after.txt | grep '^[<>]' | awk '{print $1, $3}'
< app/bootstrap/context.py
> app/bootstrap/context.py
< app/bootstrap/steps/pipelines.py
< app/bootstrap/steps/summary_model.py
> app/bootstrap/steps/pipelines.py
> app/bootstrap/steps/summary_model.py
< app/services/health.py
> app/services/health.py
(exit 1)

$ cat $S/no_ollama_context.py | grep import
from opensearchpy import AsyncOpenSearch
from app.bootstrap.context import StartupContext
from app.config import Settings
(exit 0)

$ docker compose run --rm -T -v "$S:/scratch:ro" tools mypy /scratch/no_ollama_context.py
/scratch/no_ollama_context.py:6: error: Missing positional argument "ollama" in call to "StartupContext"  [call-arg]
Found 1 error in 1 file (checked 1 source file)

(exit 1)

$ grep -rn 'is None' app/bootstrap/steps/summary_model.py app/services/health.py
app/services/health.py:17:    if context.embedding_model_id is None:
(exit 0)

$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
474/600 tests collected (126 deselected) in 5.32s
(exit 0)

$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
84/600 tests collected (516 deselected) in 5.46s
(exit 0)

$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
42/600 tests collected (558 deselected) in 5.01s
(exit 0)

$ make check 2>&1 | grep -E 'passed|failed|TOTAL|Required test coverage|Success|error|Found|All checks|already formatted'
All checks passed!
76 files already formatted
Success: no issues found in 76 source files
tests/component/test_errors.py ........................                  [  8%]
tests/unit/test_errors.py ..............                                 [ 57%]
TOTAL     868      0    188      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 558 passed, 42 deselected in 24.78s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
================ 42 passed, 558 deselected in 78.19s (0:01:18) =================
(exit 0)
```

Only the four Phase 3 files under `app/` changed between the red run and
green. AC2: mypy rejects a context without an Ollama client ("before",
with `app.bootstrap.checks`, it gave `Success`, exit 0). The only `is None`
left is the embedding model ID check. Counts: unit 474 (475 − 2 + 1),
component 84, integration 42 (AC4).

## Phase 4: `start_period` (after)

Run after `docker-compose.yml` (`start_period: 40m`), design 8.3 and the
README's "Health" section changed. The "before" runs of these commands are
in [Before](#before-phase-1-item-1). The last block repeats AC3's grep and
the final checks (AC4, AC6).

```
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
      start_period: 40m0s
    image: nevis-search-api:runtime
(exit 0)

$ make up 2>&1 | tail -3
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ make ps 2>&1 | grep -E 'NAME|nevis-'
NAME                 IMAGE                                                                                                         COMMAND                  SERVICE      CREATED          STATUS                    PORTS
nevis-api-1          nevis-search-api:runtime                                                                                      "uvicorn app.asgi:ap…"   api          35 seconds ago   Up 8 seconds (healthy)    127.0.0.1:8000->8000/tcp
nevis-ollama-1       ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4                 "/bin/ollama serve"      ollama       9 hours ago      Up 35 seconds (healthy)   127.0.0.1:11434->11434/tcp
nevis-opensearch-1   opensearchproject/opensearch:3.10.1@sha256:02358b2be62b268a404a54581184d027ac0dfa8f875be15fe4c4fa3f8884f464   "./opensearch-docker…"   opensearch   9 hours ago      Up 35 seconds (healthy)   9300/tcp, 9600/tcp, 127.0.0.1:9200->9200/tcp, 9650/tcp
(exit 0)

$ docker compose logs --no-log-prefix api | grep -c 'Startup check passed'
1
(exit 0)

$ docker compose logs --no-log-prefix api | grep 'Startup check passed'
{"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Startup check passed", "timestamp": "2026-12-08T03:10:48.184716+00:00"}
(exit 0)

$ docker compose run --rm -T -v "$S:/scratch:ro" tools mypy /scratch/no_ollama_context.py
/scratch/no_ollama_context.py:6: error: Missing positional argument "ollama" in call to "StartupContext"  [call-arg]
Found 1 error in 1 file (checked 1 source file)

(exit 1)

$ grep -rnE --include=*.py 'from tests\.(unit|component|integration)\.test_|from tests\.unit' tests
(exit 1)

$ docker compose run --rm -T tools pytest -m unit --collect-only -q 2>&1 | tail -1
474/600 tests collected (126 deselected) in 4.69s
(exit 0)

$ docker compose run --rm -T tools pytest -m component --collect-only -q 2>&1 | tail -1
84/600 tests collected (516 deselected) in 5.56s
(exit 0)

$ docker compose run --rm -T tools pytest -m integration --collect-only -q 2>&1 | tail -1
42/600 tests collected (558 deselected) in 3.82s
(exit 0)

$ make check 2>&1 | grep -E 'passed|failed|TOTAL|Required test coverage|Success|error|Found|All checks|already formatted'
All checks passed!
76 files already formatted
Success: no issues found in 76 source files
tests/component/test_errors.py ........................                  [  8%]
tests/unit/test_errors.py ..............                                 [ 57%]
TOTAL     868      0    188      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 558 passed, 42 deselected in 30.13s ======================
(exit 0)

$ make test-integration 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed'
================ 42 passed, 558 deselected in 85.56s (0:01:25) =================
(exit 0)
```

Results against the plan:

- Command 1 (AC5): `start_period` went from `20m0s` to `40m0s`; the rest
  of the block is unchanged.
- Command 2: the api is `(healthy)` before and after, with one `Startup
  check passed` line each time; its `logger` was `app.bootstrap.checks`
  before and is `app.bootstrap.runner` after.
- Command 3 (AC2): mypy gave `Success` (exit 0) before, with
  `app.bootstrap.checks`, and `Missing positional argument "ollama"`
  (exit 1) after, with `app.bootstrap.context`.
- AC3: no test module imports another test module or `tests.unit`.
- AC4 and AC6: counts unit 474, component 84, integration 42; coverage
  100%; `make check` and `make test-integration` pass.

## Simplify

What changed (tests only; no production code):

- `tests/unit/steps/test_summary_model.py`: dropped its local `logs`
  fixture, identical to the one in `tests/unit/conftest.py`, and the
  `logging` and `BOOTSTRAP` imports it alone used.
- `tests/logs.py`: dropped the `logger` parameter of `records()` and
  `messages()`; no caller passed it, so both filter on `BOOTSTRAP`.
- `tests/integration/helpers.py`: dropped `MakeContext`, a second name
  for `ContextFactory` in `tests/fakes.py`; `tests/integration/conftest.py`
  and `tests/integration/test_summary_model.py` use `ContextFactory`.

The output of `make check`, `make test-unit` and `make test-integration`
below is filtered: only their summary lines (coverage total and the pytest
result line) are shown.

```
$ make lint typecheck 2>&1 | grep -E 'All checks|formatted|Success|error|Found'
All checks passed!
76 files already formatted
Success: no issues found in 76 source files
(exit 0)

$ make check
TOTAL     868      0    188      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 558 passed, 42 deselected in 29.61s ======================
(exit 0)

$ make test-unit
===================== 474 passed, 126 deselected in 15.57s =====================
(exit 0)

$ make test-integration
================ 42 passed, 558 deselected in 80.16s (0:01:20) =================
(exit 0)
```

Counts are unchanged: unit 474, component 84, integration 42.

## Close-out

After the round 1 documentation fixes (README, plan, this file; no code
changed).

```
$ make check 2>&1 | grep -E 'passed|failed|TOTAL|Required test coverage|Success|error|Found|All checks|already formatted'
All checks passed!
76 files already formatted
Success: no issues found in 76 source files
tests/component/test_errors.py ........................                  [  8%]
tests/unit/test_errors.py ..............                                 [ 57%]
TOTAL     868      0    188      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 558 passed, 42 deselected in 29.89s ======================
(exit 0)
```
