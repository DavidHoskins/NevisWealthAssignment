---
date: "2026-12-06T12:00:00+00:00"
type: plan
skill: create-plan
ticket: "0008"
status: complete
---

# 0008: Integration Test Harness Implementation Plan

## Overview

Add `make test-integration`. It starts `opensearch` and `ollama` in a
separate compose project (`-p nevis-test`) with no published ports, runs
`pytest -m integration` in `tools` on that project's networks, always runs
`down -v`, and exits with the test result. The first two tests check that
OpenSearch's cluster health is `green` or `yellow` and that Ollama answers
`GET /api/tags`.

## Current State Analysis

- `docker-compose.yml` (project `nevis`) has `tools` (profile `tools`, no
  networks, so it uses `nevis_default`), `api`, `opensearch` and `ollama`.
  `opensearch` publishes `127.0.0.1:9200` and `ollama` publishes
  `127.0.0.1:11434`.
- `tests/conftest.py` marks every test with the name of its top-level
  directory, so anything in `tests/integration/` is marked `integration`.
  The marker is already declared in `pyproject.toml`.
- `tests/integration/` has only `__init__.py`.
- `make check` runs `pytest -m "unit or component"`, so it never collects
  the integration tests.
- The app reads no settings yet (`app/main.py` is a bare `FastAPI()`), so
  the tests read the service URLs from the environment themselves.
- Checked in WSL Ubuntu on 2026-12-06 (Compose v2.38.2) with a draft
  override, using `docker compose -p nevis-test -f docker-compose.yml -f
  <override> config`:
  - `ports: !reset []` removes the published ports of `opensearch` and
    `ollama`. `!reset` needs Compose 2.24 or later.
  - Networks and volumes get the project prefix: `nevis-test_search`,
    `nevis-test_llm`, `nevis-test_opensearch-data` and
    `nevis-test_ollama-models`.
  - `tools` joins `search` and `llm`, and has `OPENSEARCH_URL` and
    `OLLAMA_URL` set.
- The dev stack was running at the time (`nevis-api-1`,
  `nevis-opensearch-1`, `nevis-ollama-1`). WSL has 15 GB of memory, with
  11 GB available.

### Key Discoveries:

- **The same compose file would clash with the dev stack.** Without the
  override, the test project would bind 9200 and 11434 again and fail while
  the dev stack is running. The override removes the ports, and the tests
  reach the services by name on the project networks (ticket assumption).
- **The test override covers only what changes.** Images, health checks,
  heap size and security settings come from `docker-compose.yml`, so the
  test stack is configured like the dev stack (design 7.3).
- **`api` still publishes 8000 in the test project.** That doesn't matter
  because `api` isn't started there. The ticket that adds `api` to the test
  stack resets that port (decided with the user).
- **Ctrl-C skips the teardown.** make stops the recipe, so `nevis-test`
  containers can be left behind. The next run reuses them and removes them
  at the end. Decided with the user: accept this and document it, with no
  `trap` handling.
- **No model is downloaded yet.** Nothing pulls `qwen2.5:1.5b` or the
  embedding model until the app's startup check (a later ticket). For now a
  run only starts the two containers. The ticket's note about a shared model
  cache applies once that check exists.

## Desired End State

```
docker-compose.test.yml          new: no ports on opensearch and ollama;
                                 tools on search and llm, with the URLs
tests/integration/conftest.py    new: opensearch_url and ollama_url fixtures
tests/integration/test_stack.py  new: cluster health and /api/tags tests
Makefile                         + test-integration (and in make help)
README.md                        + test-integration row, note on Ctrl-C
```

- `make test-integration` exits 0, with 2 tests passing.
- The dev stack's containers (IDs and start times) and volumes are the same
  before and after a run.
- After a run, there are no containers, networks or volumes with the label
  `com.docker.compose.project=nevis-test`.
- With a test that fails, the target exits non-zero and still tears down.
- `make check` still passes, and still doesn't run the integration tests.

## What We're NOT Doing

- No `api` in the test project, and no reset of its port (later ticket).
- No model downloads and no shared model cache (technical note: raise it
  only if runs get slow).
- No `trap` for Ctrl-C (decided above).
- No `make test` target collecting every suite (that comes with
  `test-eval`).
- No settings module in the app: the fixtures read `os.environ` until the
  app has its own configuration (design 6.7).
- No coverage for integration tests: coverage covers unit and component
  tests only (design 7).

## Implementation Approach

Tests first (rule 3): write the two tests and their fixtures and review them
with the user. The user runs them before any harness code exists, and they
fail because the URLs aren't set. Then add the override and the target, and
prove the acceptance criteria with commands recorded in
`meta/validations/2026-12-06-0008-integration-test-harness.md`. The agent
runs all commands in WSL Ubuntu from `/mnt/f/Nevis - Backend Home
Assignment`, through a script file (`wsl -d Ubuntu -- bash <script>`).

**Plan commit** (on `ticket/0008-integration-test-harness`, before any
implementation): this plan only. No document needs updating for the
decisions above.

## Phase 1: The Tests

### Overview

Two reachability tests and the fixtures that give them the service URLs.

### Changes Required:

#### 1. Fixtures

**File**: `tests/integration/conftest.py` (new)

```python
import os

import pytest


@pytest.fixture
def opensearch_url() -> str:
    return os.environ["OPENSEARCH_URL"]


@pytest.fixture
def ollama_url() -> str:
    return os.environ["OLLAMA_URL"]
```

#### 2. Tests

**File**: `tests/integration/test_stack.py` (new)

```python
import httpx


def test_opensearch_cluster_health_is_green_or_yellow(opensearch_url: str) -> None:
    response = httpx.get(f"{opensearch_url}/_cluster/health")

    assert response.status_code == 200
    assert response.json()["status"] in {"green", "yellow"}


def test_ollama_lists_its_models(ollama_url: str) -> None:
    response = httpx.get(f"{ollama_url}/api/tags")

    assert response.status_code == 200
    assert "models" in response.json()
```

Notes:

- **A missing variable raises `KeyError`, so the test errors instead of
  skipping.** A harness that forgets a URL can't produce a green run
  (ADR-0008).
- **No marker is needed:** `tests/conftest.py` adds `integration` from the
  directory name.
- **Plain synchronous `httpx`:** these tests only check that the services
  answer. httpx's default 5 s timeout applies. Later tests that use the
  app's async clients can be async (`asyncio_mode = "auto"`).
- **Health is checked once, with no wait:** `up --wait` has already waited
  for the health checks, and the OpenSearch health check only passes at
  `yellow` or better.

### Success Criteria:

#### Automated Verification:

- [x] `make lint` and `make typecheck` pass.
- [x] `make check` passes and still reports only the unit and component
      tests (5 passed).

#### Manual Verification:

- [x] The user reviews the tests and agrees they cover the two acceptance
      criteria.
- [ ] The user runs them before the harness exists:
      `wsl -d Ubuntu -- bash -c "cd '/mnt/f/Nevis - Backend Home Assignment' && docker compose run --rm tools pytest -m integration"`.
      Both tests error with `KeyError: 'OPENSEARCH_URL'` and
      `KeyError: 'OLLAMA_URL'`.
- [x] The agent commits after the user's OK.

---

## Phase 2: The Harness

### Overview

The test override and the `test-integration` target, then the acceptance
checks.

### Changes Required:

#### 1. Test override

**File**: `docker-compose.test.yml` (new)

```yaml
services:
  tools:
    networks: [search, llm]
    environment:
      OPENSEARCH_URL: http://opensearch:9200
      OLLAMA_URL: http://ollama:11434

  opensearch:
    ports: !reset []

  ollama:
    ports: !reset []
```

Notes (for the user; the file has no comments, rule 1):

- It's only ever loaded with `-f docker-compose.yml -f
  docker-compose.test.yml`. Compose doesn't pick up this filename by
  itself, so `make up` and the other targets don't use it.
- `!reset []` replaces the list from the base file. A plain `ports: []`
  would be merged with the base list and keep the ports.
- In the test project, `tools` is on the two networks instead of
  `default`, so it can reach both services by name.

#### 2. Makefile

**File**: `Makefile` (`test-integration` added to `.PHONY`)

```make
TEST_COMPOSE := docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml
```

```make
test-integration:
	$(TEST_COMPOSE) up -d --wait opensearch ollama && \
		$(TEST_COMPOSE) run --rm tools pytest -m integration; \
		status=$$?; $(TEST_COMPOSE) down -v; exit $$status
```

Notes:

- **Exit status:** after `a && b`, `$?` is `b`'s status if `a` succeeded and
  `a`'s status otherwise. It's saved before `down -v`, so teardown always
  runs and the target exits with the status of the step that failed.
- **`up` names the services,** so `api` isn't started. `tools` is in a
  profile and only runs through `run`.
- **`down -v`** removes the project's containers (including one left by an
  interrupted `run`), its networks and its volumes. It doesn't touch
  `nevis`.
- The images (`nevis-search-api:dev` and the two pinned images) are shared
  with the dev stack. Containers only read them.

### Commands

`dev_state` prints the dev stack's container names, IDs and start times,
and its volumes:

```bash
dev_state() {
  docker ps --filter label=com.docker.compose.project=nevis \
    --format '{{.Names}} {{.ID}}'
  docker volume ls --filter label=com.docker.compose.project=nevis -q
  docker inspect -f '{{.Name}} {{.State.StartedAt}}' $(docker ps -q --filter label=com.docker.compose.project=nevis)
}
leftovers() {
  f=label=com.docker.compose.project=nevis-test
  echo containers:; docker ps -a -q --filter $f
  echo networks:; docker network ls -q --filter $f
  echo volumes:; docker volume ls -q --filter $f
}
```

```bash
# before
make test-integration; echo "exit $?"
# after
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml --profile tools config >/dev/null; echo "exit $?"
make up
dev_state > /tmp/dev-before
make test-integration; echo "exit $?"
dev_state > /tmp/dev-after
diff /tmp/dev-before /tmp/dev-after && echo unchanged
leftovers
ss -ltn | grep -E ':(9200|11434)\b'
# failing test: break one assertion, run, restore
sed -i 's/{"green", "yellow"}/{"green-only"}/' tests/integration/test_stack.py
make test-integration; echo "exit $?"
git checkout -- tests/integration/test_stack.py
leftovers
make check; echo "exit $?"
git status --porcelain
```

### Success Criteria:

#### Automated Verification (agent runs, results recorded):

- [x] Before: `make test-integration` exits 2 with
      `No rule to make target 'test-integration'`.
- [x] The merged test config validates.
- [x] `make test-integration` exits 0, with `2 passed`, while the dev
      stack is running.
- [x] `dev_state` is the same before and after (`unchanged`).
- [x] `leftovers` lists no containers, networks or volumes.
- [x] `ss -ltn` shows 9200 and 11434 once each, from the dev stack only.
- [x] With the broken assertion, the target exits non-zero (`1` from pytest,
      shown as make error 1, exit 2), the output shows `down -v` removing
      the project, and `leftovers` is empty.
- [x] `make check` passes.
- [x] `git status --porcelain` shows only `docker-compose.test.yml`,
      `Makefile` and the validation file.

#### Manual Verification:

- [x] The user runs `make test-integration` and sees it pass and tear down.
- [x] The agent commits after the user's OK.

---

## Phase 3: README and `make help`

### Overview

Document the target, then close the ticket.

### Changes Required:

#### 1. `make help`

**File**: `Makefile`, after `make test-component`:

```make
		'make test-integration  Integration tests against a separate, temporary stack' \
```

The other lines are padded to the same column (two more spaces each) so the
descriptions still line up.

#### 2. README

**File**: `README.md`: a row after `make test-component`:

```markdown
| `make test-integration` | Integration tests against a separate stack (`nevis-test`), removed afterwards; the dev stack and its data aren't touched |
```

and a paragraph after the table:

```markdown
`make test-integration` removes its stack even when tests fail. If you stop
it with Ctrl-C, the `nevis-test` containers stay until the next run, which
reuses and then removes them.
```

### Success Criteria:

#### Automated Verification:

- [x] `make lint` passes.
- [x] Every target in the README table appears in `make help`, and the
      reverse.

#### Manual Verification:

- [x] The user reads the README changes and agrees with them.
- [x] Ticket 0008 and this plan are marked complete; the agent commits
      after the user's OK.
- [x] A fresh agent runs the `simplify` skill on the change (rule 4).

---

## Testing Strategy

### Integration Tests:

- OpenSearch cluster health is `green` or `yellow`.
- Ollama answers `GET /api/tags` with a `models` list.

### Harness behaviour (commands, recorded in the validation file):

- Dev stack containers and volumes unchanged by a run.
- No `nevis-test` resources left after a passing or a failing run.
- A failing test gives a non-zero exit.
- Each negative check has a positive control: the dev stack is shown
  running before the run, and `leftovers` is only meaningful because the
  run's own output shows the project being created.

## Performance Considerations

- A run starts a second OpenSearch node with a 2 GB heap, about 3 GB in
  total. With the dev stack running too, that's about 6 GB of the 15 GB in
  WSL.
- Each run starts from empty volumes. OpenSearch takes about 30 to 60 s to
  become healthy, which dominates the run time for now.

## Migration Notes

None: new files and a new target only.

## References

- Ticket: `meta/tickets/0008-integration-test-harness.md`
- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.6, 7,
  7.3, 8.2)
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Previous plan: `meta/plans/2026-12-01-0007-full-stack-in-docker-compose.md`
