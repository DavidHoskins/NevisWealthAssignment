---
date: "2026-12-06"
type: validation
ticket: "0008"
plan: meta/plans/2026-12-06-0008-integration-test-harness.md
---

# 0008: Integration Test Harness — Validation

Commands run in WSL Ubuntu, from `/mnt/f/Nevis - Backend Home Assignment`,
with `pipefail`. Long outputs are filtered with `grep` or `tail`, shown in
the command.

## Phase 1: The Tests

Run before the harness existed.

```
$ make lint 2>&1 | tail -3
All checks passed!
docker compose run --rm tools ruff format --check
13 files already formatted
(exit 0)

$ make typecheck 2>&1 | tail -2
docker compose run --rm tools mypy
Success: no issues found in 13 source files
(exit 0)

$ make check 2>&1 | tail -3
2 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
======================= 5 passed, 2 deselected in 3.49s ========================
(exit 0)

$ docker compose run --rm tools pytest -m integration 2>&1 | grep -E 'KeyError|passed|failed|error'
E       KeyError: 'OPENSEARCH_URL'
tests/integration/conftest.py:8: KeyError
E       KeyError: 'OLLAMA_URL'
tests/integration/conftest.py:13: KeyError
======================= 5 deselected, 2 errors in 1.29s ========================
(exit 1)
```

## Phase 2: The Harness

`dev_state` and `leftovers` are the functions defined in the plan.

### Before

```
$ make test-integration
make: *** No rule to make target 'test-integration'.  Stop.
(exit 2)

$ docker ps --filter label=com.docker.compose.project=nevis --format '{{.Names}} {{.Status}}'
nevis-api-1 Up 21 minutes
nevis-ollama-1 Up 22 minutes (healthy)
nevis-opensearch-1 Up 22 minutes (healthy)
(exit 0)
```

### After

The tests weren't committed yet, so the broken assertion is restored from a
copy instead of with `git checkout`.

```
$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml --profile tools config >/dev/null
(exit 0)

$ make up 2>&1 | tail -4
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
(exit 0)

$ dev_state > /tmp/dev-before; cat /tmp/dev-before
nevis-api-1 c6cb53d553e3
nevis-ollama-1 3fd9a724b81c
nevis-opensearch-1 b8a77525d08c
nevis_ollama-models
nevis_opensearch-data
/nevis-api-1 2026-12-06T15:08:00.436512452Z
/nevis-ollama-1 2026-12-06T15:07:18.396706726Z
/nevis-opensearch-1 2026-12-06T15:07:18.400852799Z
(exit 0)

$ make test-integration
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Volume "nevis-test_ollama-models"  Creating
 Volume "nevis-test_ollama-models"  Created
 Container nevis-test-ollama-1  Creating
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 7 items / 5 deselected / 2 selected

tests/integration/test_stack.py ..                                       [100%]

======================= 2 passed, 5 deselected in 2.36s ========================
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_ollama-models  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removing
 Volume nevis-test_ollama-models  Removed
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_llm  Removed
 Network nevis-test_search  Removed
(exit 0)

$ dev_state > /tmp/dev-after; diff /tmp/dev-before /tmp/dev-after && echo unchanged
unchanged
(exit 0)

$ leftovers
containers:
networks:
volumes:
(exit 0)

$ ss -ltn | grep -E ':(9200|11434)\b'
LISTEN 0      4096        127.0.0.1:11434      0.0.0.0:*
LISTEN 0      4096        127.0.0.1:9200       0.0.0.0:*
(exit 0)

$ cp tests/integration/test_stack.py /tmp/test_stack.py.orig
(exit 0)

$ sed -i 's/{"green", "yellow"}/{"green-only"}/' tests/integration/test_stack.py
(exit 0)

$ make test-integration
(output shortened here to the Created, Healthy, Removed, pytest summary and make lines)
 Network nevis-test_llm  Created
 Network nevis-test_search  Created
 Volume "nevis-test_ollama-models"  Created
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Created
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
E       AssertionError: assert 'green' in {'green-only'}
FAILED tests/integration/test_stack.py::test_opensearch_cluster_health_is_green_or_yellow
================== 1 failed, 1 passed, 5 deselected in 1.84s ===================
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_ollama-models  Removed
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_llm  Removed
 Network nevis-test_search  Removed
make: *** [Makefile:70: test-integration] Error 1
(exit 2)

$ cp /tmp/test_stack.py.orig tests/integration/test_stack.py && git diff --no-index --stat /tmp/test_stack.py.orig tests/integration/test_stack.py && echo restored
restored
(exit 0)

$ leftovers
containers:
networks:
volumes:
(exit 0)

$ make check 2>&1 | tail -3
2 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
======================= 5 passed, 2 deselected in 2.98s ========================
(exit 0)

$ git status --porcelain
 M Makefile
?? docker-compose.test.yml
?? tests/integration/conftest.py
?? tests/integration/test_stack.py
(exit 0)
```

`git status` also lists the Phase 1 tests, which weren't committed yet.

## Phase 3: README and `make help`

```
$ make lint 2>&1 | tail -3
All checks passed!
docker compose run --rm tools ruff format --check
13 files already formatted
(exit 0)

$ diff <(make help | awk '{print $2}' | sort) <(grep -oE '^\| `make [a-z-]+' README.md | awk '{print $3}' | sort) && echo same
7d6
< help
(exit 1)
```

The only difference is `help`: its README row is `` `make` / `make help` ``,
which the `grep` reads as a bare `make`. Every other target appears in both.
