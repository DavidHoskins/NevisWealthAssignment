---
date: "2026-12-08T13:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0030"
pr_title: "Health Endpoint and API Health Check"
status: complete
---

# 0030: Health Endpoint and API Health Check

**Stacked branch.** `ticket/0030-health-endpoint-and-api-health-check` is
based on `base/after-0028`, not `master`, and merges into
`base/after-0028`. Tickets 0026 and 0028 are unmerged pending the user (see
`meta/notes/unattended-run-log.md`). This is the last ticket of epic 0024
(step 2).

## Summary

- **`GET /health`, no key.** It checks OpenSearch (cluster `yellow` or
  `green`, embedding model `DEPLOYED`) and Ollama (`SUMMARY_MODEL` listed)
  at the same time, each within `HEALTH_CHECK_TIMEOUT_SECONDS` (default 5).
  All up gives `200` `{"status": "up", "dependencies": {...}}`; any down
  gives `503` problem+json with the same `dependencies` member. The body
  only ever says `up` or `down`; the reason goes to a `Dependency down`
  WARNING.
- **The lifespan keeps the startup context.** After the startup check
  passes, it is stored as `app.state.startup`, and `get_startup` gives it
  to handlers. The clients are still closed on shutdown.
- **The api has a compose health check** that calls `/health` with the
  image's own Python, so `make up`'s `--wait` now waits for the startup
  check and both dependencies.
- **Quiet probes.** A `200` from `/health` logs its request line at DEBUG;
  every other status, and every other path, at INFO.
- **Every documented error response is `application/problem+json`** in
  OpenAPI, the `503` of `/health` included.
- **No deviations from the plan.**

## Changes

### 1. The setting

`app/config.py`, `.env.example`

- **What:** `health_check_timeout_seconds: Timeout = 5`.
- **Why:** a hung dependency must read as down, not hang the probe
  (ticket, design 6.7). It reuses the existing `Timeout` type, so it is
  validated like the startup timeouts.
- **Effect:** listed in `.env.example` and the README. It must stay under
  the compose check's 30 s timeout; only the README says so.

### 2. The startup context for request handlers

`app/main.py`, `app/api/dependencies.py`

- **What:** the lifespan builds the `StartupContext`, runs the startup
  check, then sets `app.state.startup`. `get_startup(request)` returns it.
- **Why:** `/health` is the first request-time user of the OpenSearch and
  Ollama clients (0015 review, finding 22). It lives on `app.state`, not in
  yielded lifespan state, because yielded state doesn't reach in-process
  tests. It is set only after a passing check, so no request can see a
  half-built context (uvicorn binds only after lifespan startup).
- **Effect:** step 3's repositories and services get the clients through
  `get_startup`.

### 3. The checks

`app/services/health.py` (new)

- **What:** `check_opensearch` and `check_ollama` raise `NotReady` (or the
  client's error) when a dependency isn't ready; `CHECKS` maps names to
  checks. `dependency_status` runs one check under `asyncio.timeout`, turns
  any exception or timeout into `down` and logs the reason;
  `check_dependencies` runs them all with `asyncio.gather`.
- **Why:** checks in a service, not the route (design 6.2). They reuse the
  startup helpers (`READY_STATUSES`, `TAGS_PATH`, `listed_names`,
  `is_listed`) rather than copying them. Running them concurrently means
  two hung dependencies cost one timeout.
- **Effect:** the first module in `app/services/`. It imports from
  `app.bootstrap`; the step 3 tidy ticket may move the shared pieces.

### 4. The route

`app/api/routes/health.py` (new), `app/main.py`

- **What:** `Health`, `Dependencies` and `HealthProblem` models and
  `GET /health` tagged `operations`, included on the app itself, not the
  business router, so it needs no key.
- **Why:** design 5.1 and 8.4; the `503` keeps 5.4's problem+json, with
  `dependencies` as an RFC 9457 extension member.
- **Effect:** the first route in the app. `/docs` shows it with its `503`.

### 5. Logging and OpenAPI

`app/api/middleware.py`, `app/api/errors.py`

- **What:** `QUIET_PATHS = {"/health"}`; the request line for a `200` on a
  quiet path is logged at DEBUG. `document_problems` moves every numeric
  error response of 400 or more from `application/json` to
  `application/problem+json`.
- **Why:** the compose check calls `/health` every 5 s; at INFO it would
  bury the logs. A failing check still logs at INFO. The OpenAPI change
  makes the `503`'s declared type match what is sent; it is idempotent and
  leaves the existing 400/401/415/422 entries as they were.
- **Effect:** `make logs` shows only failing probes. Step 3's routes get
  problem+json error documentation for any status they declare.

### 6. Compose and Make

`docker-compose.yml`, `Makefile`

- **What:** the `api` service's health check, `python -c` with
  `urllib.request.urlopen('http://127.0.0.1:8000/health')`; interval 5s,
  timeout 30s, retries 3, start_period 20m. The `make up` help line says it
  waits for the api.
- **Why:** the image has no curl; `urlopen` raises on a `503` or a refused
  connection. The start period covers a typical first start, which pulls
  the summary model.
- **Effect:** `make up` returns only when the api is healthy, which removes
  the README's warning about re-running it during a first start. The
  `nevis-test` project never starts the api, so it is unaffected.

### 7. Tests

`tests/unit/test_health.py` (new, 21 tests), `tests/component/test_health.py`
(new, 11 tests), `tests/integration/test_health.py` (new),
`tests/conftest.py`, `tests/unit/fakes.py`, `tests/unit/conftest.py`
(deleted), `tests/unit/test_config.py`, `test_errors.py`, `test_main.py`,
`test_middleware.py`, `tests/component/test_app.py`

- **What:** the checks for each up and down case, timeouts, concurrency and
  the logged reason; the route for each combination, the body leaking no
  host or error, the problem+json contract, no key needed and the OpenAPI
  entry; the lifespan storing the context only after a passing check; the
  DEBUG/INFO rule; `document_problems`' new rule; the setting. The
  integration test runs the lifespan against `nevis-test` and expects both
  up. `fake_cluster` moved to the root `conftest.py` and `FakeOllama` to
  `tests/unit/fakes.py`, so component tests can share them.
- **Why:** test first (CLAUDE.md rule 3).
- **Effect:** 558 unit and component tests and 42 integration tests,
  coverage 100%. Component tests now import from `tests.unit.fakes`.

### 8. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:** a README "Health" section, `HEALTH_CHECK_TIMEOUT_SECONDS`, and
  `make up`'s new behaviour; design 1.2, 5.1, 5.4, 6.5, 6.6, 8.3 and 8.7
  match the code.
- **Why:** the docs match the code.
- **Effect:** none on code.

### 9. Closing documentation fixes (review round 1)

- **README `make up` row:** the api is healthy once its startup check has
  passed *and both dependencies are up*.
- **README "Health" and design 8.7:** just after an OpenSearch restart,
  `make up` can return healthy while the model is still redeploying, and
  `/health` then answers `503` (`NotReady: embedding model DEPLOYING`) for
  a few seconds.
- **README "Errors":** the list of what `/docs` shows includes `/health`'s
  `503`.
- **Design build-order table:** step 2 reads "(0024, built; 0026 and 0028
  awaiting the user's review)".
- **Validation:** a "Close-out" section with `make check`.
- **Ticket and plan:** `done`, every criterion ticked; `complete`. Epic
  0024: `review`, every criterion but "Tickets 0025–0030 are done" ticked.

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`;
`meta/validations/2026-12-07-0030-health-endpoint-and-api-health-check.md`
records each with its exit code.

**Red runs (Phase 1).** With no change under `app/`: `make lint` failed
only on ruff's `I001` in the two new `test_health.py` modules;
`make typecheck` on the missing modules and the setting; `make test-unit`
stopped at collection, exit 2. With collection errors allowed, the new unit
tests failed except two that check something stays as it is
(`test_a_failed_check_keeps_no_startup_context`,
`test_other_requests_are_logged_at_info`); the component `test_health.py`
stopped at collection and `test_the_app_has_only_the_health_route` failed;
the integration test failed on `404` while the other 41 passed.

**Green runs.**

| When | Result |
|---|---|
| Phase 2 | `make check`: 558 passed, 100%, exit 0; `make test-integration`: 42 passed, exit 0 |
| Close-out | `make check`: 558 passed, 100%, exit 0 |

**Command checks (Phase 3),** before and after, with a trap that restarts
Ollama whatever happens:

1. The api's health check in `docker compose config api`: none before
   (only its dependencies' checks); after, interval 5s, timeout 30s,
   retries 3, start period 20m.
2. `make up` and `make ps`: after, the api is `(healthy)`. (AC4, epic)
3. Keyless `GET /health`: `404` before; `200` with both up after. (epic)
4. `docker compose stop ollama`: `503` problem+json with `ollama` down,
   then `200` within 4 s of the start. (AC4, epic)
5. `docker compose pause ollama`: `503` in about 5.0 s with `ollama` down,
   then `200` after the unpause. (AC2 on the real stack)
6. The logs: no `Request handled` line for the `200`s (DEBUG), one INFO
   line per `503`, and a `Dependency down` WARNING naming `ollama` for each.
7. `make help` shows the new `up` line.

The first "after" run hit the 8.7 window: right after the restart,
`make up` returned with the api healthy and `/health` then answered `503`
(`embedding model DEPLOYING`) for a few seconds. The second run passed
cleanly. Ollama's own health check flapped to `unhealthy` briefly after a
pause in every run, before this change too; the api stayed `healthy`.
`.env` was neither read nor changed.

## Review

One round, over the architecture, code-quality, test-coverage,
correctness, security, standards, documentation and portability lenses.

### Round 1: COMMENT, no critical or major, 8 minor, 13 suggestions

`meta/reviews/prs/0030-health-endpoint-and-api-health-check-review-1.md`

Fixed in the closing change (documentation only):

- **The build-order row and the epic and ticket statuses** (minor): see
  Changes 9.
- **README:267-269: a `503` can follow a successful `make up` after an
  OpenSearch restart** (minor): README and design 8.7 say so.
- **README:17: healthy depends on the dependencies too** (minor): fixed.
- **README:229-231: `/docs` list leaves out `/health`'s `503`**
  (suggestion): added.

Left as comments:

- **`start_period: 20m` is shorter than the configured worst case**
  (minor): a first start with the default timeouts can take about 35
  minutes, so on a very slow first pull `make up --wait` could fail while
  the startup check is still running. A normal first start takes about 3
  minutes. Raising it is a one-line config change; left for the user (see
  the run log). The 30 s timeout rule for `HEALTH_CHECK_TIMEOUT_SECONDS`
  is only in the README.
- **The dependency set is defined twice** (minor): `CHECKS` and the
  `Dependencies` model must agree; the `200` validates the dict and the
  `503` sends it raw. A test asserting they match, or one validation on
  both paths, is a small follow-up.
- **The logged reason for an unexpected exception is barely asserted**
  (minor): a `ConnectionError` case would pin the `Type: message` format.
- **Shared fakes live in `tests/unit/`** (minor): the root conftest and
  component tests import `tests.unit.fakes`. Moving it to `tests/` fits the
  step 3 tidy ticket.
- **Unauthenticated `/health` makes three outbound calls per request**
  (minor): no cache or rate limit. Acceptable while the api is bound to
  127.0.0.1; revisit with deployment (step 6).
- **Suggestions:** move the shared startup pieces out of `app.bootstrap`
  (step 3 tidy ticket); share a `/health` path constant with the
  middleware; test `document_problems`' boundaries and range keys; share
  the test fixtures; unify the `tags` helpers; a looser concurrency timing
  bound; `Cache-Control: no-store`; a proxy-proof probe (`NO_PROXY`); a
  note that the readiness-style check suits compose, not a liveness probe;
  and one sentence in the validation on why the "before" `make up` showed
  the api `Healthy` (a running container with no check counts as healthy
  to `--wait`).

## Commits on the branch

Base: `base/after-0028`.

| Commit | Message |
|---|---|
| `46f3042` | Add approved plan for ticket 0030 |
| `051df1b` | Add /health and the api's compose health check (ticket 0030) |
| `a6b0afe` | Document /health and the api health check, tick 0030 plan |
| `18cd6e0` | Add round 1 review of ticket 0030 |

The closing commit adds this document and the run log entries, makes the
round 1 documentation fixes, records `make check` in the validation, closes
the ticket and the plan, and moves epic 0024 to `review`.
