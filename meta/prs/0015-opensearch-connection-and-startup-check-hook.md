---
date: "2026-12-06T23:45:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0015"
pr_title: "OpenSearch Connection and Startup Check Hook"
status: complete
---

# 0015: OpenSearch Connection and Startup Check Hook

## Summary

The api now checks OpenSearch before it serves. `app/bootstrap/checks.py`
holds the startup check as an ordered tuple of async steps, `STEPS`, run
over a shared `StartupContext`. This ticket adds step 1,
`wait_for_cluster_health`: it polls `_cluster/health` until the cluster is
`yellow` or `green`, inside one `asyncio.timeout` of
`OPENSEARCH_STARTUP_TIMEOUT_SECONDS`, so a hanging request is bounded too.
Each failed attempt is logged at `WARNING` with its number, its reason and
the next delay, which doubles from 0.5 s up to 5 s. Only connection errors
and HTTP 5xx are retried. Any other HTTP error (400, 401, 403, 404) stops
startup at once with a `StartupCheckError` naming OpenSearch and the status,
and so does the timeout (ADR-0008).

`create_app()` gets a lifespan hook that owns the `AsyncOpenSearch` client:
it opens it from `OPENSEARCH_URL` with `async with`, runs the check, and
closes the client on shutdown and when the check fails. A failed check
leaves the lifespan, so uvicorn exits 3. `app/asgi.py` sets standard
`logging` to `INFO`, so the check's lines reach `make logs`. The URL
validator from 0014 is tightened (0014 round 1, finding 2): whitespace and
trailing slashes are removed, and a bad port, port 0, a query or a fragment
is rejected.

## Changes

### 1. The startup check

`app/bootstrap/__init__.py` (new, empty) and `app/bootstrap/checks.py` (new)

- **What:**
  - `StartupContext`: a plain dataclass with `settings` and `opensearch`.
  - `Step = Callable[[StartupContext], Awaitable[None]]`.
  - `STEPS: tuple[Step, ...] = (wait_for_cluster_health,)` and
    `run_startup_check(context, steps)`, which awaits each step in order and
    then logs `Startup check passed`.
  - `retry_delays(first, maximum)`: a pure generator, 0.5, 1, 2, 4, 5, 5, ...
  - `is_transient(error)`: true for an opensearch-py `ConnectionError`
    (which covers `ConnectionTimeout` and `SSLError`) and for an integer
    status of 500 or more.
  - `wait_for_cluster_health`: logs the timeout it will wait, then loops:
    a ready status logs `OpenSearch cluster is <status> (attempt N)` and
    returns; a transient error or a `red` status logs a warning and sleeps
    the next delay; a permanent HTTP error raises `StartupCheckError` chained
    to it; the timeout raises `StartupCheckError` with the timeout, the
    attempt count and the last reason. Other exceptions propagate unchanged.
- **Why:** design 1.2 (row 1) and 6.1 place the check here, and ADR-0008
  asks for bounded, logged retries of transient faults only. `is_transient`
  came from round 1 (findings 3 and 4): a wrong path prefix answers 400 or
  404 on every attempt, and used to be retried for the full 120 s. The
  delays are a generator so the backoff can be tested without timing, and
  the constants are read when the step runs so tests can patch them.
- **Effect:** 0016–0020 add their steps by appending functions to `STEPS` in
  1.2's order, with no change to the runner or the lifespan. What later steps
  need goes on `StartupContext`: 0020 adds the Ollama client, and 0016 can
  record the model ID for 0017. That is why it's a mutable dataclass. Later
  polling steps can reuse `retry_delays` and `is_transient`. The integration
  test runs the full `STEPS`, so each new step runs against `nevis-test`
  there too.

### 2. The lifespan

`app/main.py`

- **What:** `create_app(settings, steps=STEPS)` defines the lifespan as a
  closure over `settings`. It opens
  `AsyncOpenSearch(hosts=[settings.opensearch_url])` with `async with`, runs
  `run_startup_check(StartupContext(settings, opensearch), steps)`, then
  yields. `AsyncOpenSearch` is imported by name so tests can replace
  `main.AsyncOpenSearch`.
- **Why:** design 6.2: clients are created once in the lifespan and closed
  on shutdown. `async with` closes the client on every exit path, including
  a failed check. The closure reads the typed `settings`, not the untyped
  `app.state` (0014 round 1, finding 4). The `steps` parameter is a seam for
  the lifespan tests; production always uses the default.
- **Effect:** the api waits for OpenSearch on startup and exits 3 when the
  check fails. The client isn't yet exposed to routes; the first repository
  ticket decides how (round 1, suggestion 22). Importing `app.main` still
  reads nothing from the environment. `httpx.ASGITransport` sends no
  lifespan events, so component tests still need no stack.

### 3. Logging

`app/asgi.py`

- **What:** `logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s: %(message)s")`
  before `create_app(Settings())`.
- **Why:** uvicorn's logging config covers only its own loggers, so an
  `INFO` line from `app.bootstrap.checks` would reach no handler. The format
  lines up with uvicorn's `INFO:     ...` lines. The URL isn't logged, since
  it could carry credentials.
- **Effect:** the check's lines appear in `make logs`. This sets the root
  logger, so other libraries' `INFO` lines (opensearch-py's per-request log)
  reach stdout too (round 1, finding 12). 6.5's `app/logging/` replaces this
  setup.

### 4. URL validation

`app/config.py`

- **What:** `HttpUrlText` strips whitespace first. `_require_http_url` also
  rejects port 0 and, by reading `parts.port`, a non-numeric or out-of-range
  port; it rejects a query or fragment; it returns the URL without trailing
  slashes. A path is still allowed (a reverse-proxy prefix).
- **Why:** this is the first code to use `OPENSEARCH_URL`. A bad port would
  otherwise surface as a raw `ValueError` from the client inside the
  lifespan, not as a `ValidationError` naming the variable, and
  `f"{url}/path"` joins need no trailing slash.
- **Effect:** applies to `OPENSEARCH_URL` and `OLLAMA_URL`. Every existing
  `.env` value stays valid except one with a query, fragment or bad port,
  which never worked against the client.

### 5. pytest warning filter

`pyproject.toml`

- **What:** `filterwarnings` gains
  `"ignore:enable_cleanup_closed ignored:DeprecationWarning"` after
  `"error"`.
- **Why:** aiohttp 3.14 warns when opensearch-py 3.2 creates its connector
  with `enable_cleanup_closed=True`, because Python 3.12.16 no longer needs
  it. `"error"` turned that into a failure in the first real-client
  integration run. It's matched by message and category, not module, since
  aiohttp raises it with `stacklevel=2` and it's attributed to
  `aiohttp.connector`.
- **Effect:** only this third-party warning is ignored; every other warning
  still fails a test. Outside tests Python hides `DeprecationWarning`, and
  the api logs don't show it. It can go when opensearch-py stops passing the
  argument.

### 6. Tests

**Fake cluster: `tests/unit/conftest.py` (new).** `FakeCluster` scripts
`cluster.health` replies (a status, an exception, or `HANG`), counts calls
and records `closed`. The `fake_cluster` fixture builds a real
`AsyncOpenSearch` and replaces its `cluster.health` and `close`, so the code
stays typed and no request leaves the process. Faking the connection layer
was ruled out: opensearch-py's own `max_retries=3` would turn each attempt
into four calls.

**Unit: `tests/unit/test_checks.py` (new).** With delays patched to 0.01 s
(cap 0.04 s) and a 0.2 s timeout:

- the backoff sequence; a `yellow`/`green` cluster passes at once with no
  warning;
- a connection error, then `red`, then `yellow`: three calls, two numbered
  warnings, logged delays `[0.01, 0.02]`;
- a 503, then `green`: retried once (round 1);
- 400, 401, 403, 404: `StartupCheckError` after one call, no warning,
  chained to the original error (round 1);
- never ready (`red`, unreachable): `StartupCheckError` naming OpenSearch,
  one warning per call, delays `[0.01, 0.02, 0.04, 0.04, ...]` (round 1);
- a hanging request ends within 1 s; a `ValueError` propagates after one
  call;
- the runner: steps in order with one context, stops at the first failure,
  logs `Startup check passed` only on success; `STEPS[0]` is the health step.

**Unit: `tests/unit/test_main.py`.** The lifespan builds the client with
`hosts=[settings.opensearch_url]` and passes it to the steps; it closes the
client on shutdown and when a step fails; `create_app(settings)` runs the
default steps. The three 0014 tests are unchanged.

**Unit: `tests/unit/test_config.py`.** `test_rejects_an_invalid_url`
(renamed) gains a bad port, an out-of-range port, a query and a fragment;
`" http://opensearch:9200/ "` loads as `http://opensearch:9200`, for both
URL variables.

**Integration: `tests/integration/test_startup_check.py` (new).**
`create_app(Settings())` against `nevis-test`; the lifespan logs
`Startup check passed`.

- **Effect:** 65 unit, 3 component and 3 integration tests, coverage 100%.
  0016–0020 can reuse `fake_cluster` and add their own fakes.

### 7. README and Makefile

- **What:** a "Startup check" section after "Configuration": what the check
  waits for, which errors are retried, and that `make up` returns once the
  `api` container is running, so on first start you watch `make logs` for
  `Startup check passed`. The targets table and the "Running the stack"
  block now say `make up` waits for opensearch and ollama (round 1,
  finding 17), and so does `make help` (round 2, minor 2).
- **Why:** the `api` has no health check until `/health`, so `--wait`
  doesn't cover the check.
- **Effect:** none on code.

### 8. Plan, validation and reviews

- **Plan** `meta/plans/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md`:
  round 1 added `pyproject.toml` to the file list and the retry rule to
  "What We're NOT Doing". Round 2 corrected the Implementation Approach,
  the sketch, the Phase 1 test list and the tests-to-criteria table for
  `is_transient` and the two new tests. Now `complete`, walkthrough item
  ticked.
- **Validation** `meta/validations/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md`:
  every command and its output.
- **Reviews:** the two files under `meta/reviews/prs/`.
- **Ticket** 0015: `done`, all criteria ticked.

## Tests and validation

All commands ran in WSL Ubuntu through `make` (or `docker compose` for the
container checks), recorded in the validation file with their exit codes.

**Red run (Phase 1).** With the tests in place and nothing under `app/`
changed:

- `make test-unit` stopped at collection: `ModuleNotFoundError: No module
  named 'app.bootstrap'` in `test_checks.py` and `test_main.py` (exit 2).
  `make test-component` and `make test-integration` stopped the same way,
  since pytest collects all of `tests/` before `-m` selects.
- Re-run with `--continue-on-collection-errors`: the 10 new URL cases
  failed and 32 passed; the component tests passed with no stack (3); the
  integration test failed its assertion, `('app.bootstrap.checks', 20,
  'Startup check passed') in []`.
- `make lint` failed only on `I001` import order, because ruff couldn't see
  the missing `app.bootstrap` as first-party.

**Green runs.**

| When | Unit | Component | `make check` | `make test-integration` |
|---|---|---|---|---|
| Phase 2 | 60 passed | 3 passed, no stack | 63 passed, 100% | 3 passed |
| Round 1 fixes | 65 passed | | 68 passed, 100% | 3 passed |
| This walkthrough | | | 68 passed, 100%, exit 0 | 3 passed, exit 0 |

Lint and strict mypy (22 source files) passed in every `make check`. The
first Phase 2 integration run failed on aiohttp's `DeprecationWarning`,
which led to Change 5.

**Backoff proof (round 1, finding 1).** The new tests ran before the fix:
only the four client-error cases failed (4 failed, 61 passed), since every
`TransportError` was still retried. The delay assertions already passed, so
they were checked against two temporary mutations of
`app/bootstrap/checks.py`, restored afterwards (`git status --porcelain app/`
empty):

- `delay = RETRY_DELAY_SECONDS` (a constant delay);
- `delay = next(retry_delays(...))` (a fresh generator per attempt).

Each made 7 tests fail: the retry-until-ready test, both never-ready cases
and the four client-error cases.

**Container checks.** Throwaway Compose overrides in WSL's `/tmp`, started
with `--no-deps`, then removed:

- **Healthy start (AC5):** before the code, the `api` log had no
  `app.bootstrap` line. After, it shows `Waiting up to 120.0 s ...`,
  `OpenSearch cluster is green (attempt 1)` and `Startup check passed`
  before `Application startup complete`.
- **Unreachable URL** (`http://nowhere.invalid:9200`, timeout 5 s): before,
  `api running 0`. After, `api exited 3`, with warnings for attempts 1–4
  retrying in 0.5, 1.0, 2.0 and 4.0 s, then `StartupCheckError: OpenSearch
  did not report yellow or green within 5.0 s (4 attempts, last:
  ConnectionError ...)` and `Application startup failed`. Re-run after
  round 1 with `--force-recreate`, same result, and the container's image
  matched the new build.
- **Wrong prefix** (`http://opensearch:9200/wrong-prefix`): `api exited 3`
  at once, with `StartupCheckError: OpenSearch answered the cluster health
  request with HTTP 400` and no retries.
- **Positive control:** each time, a plain `make up` brought the `api` back
  to `running` with the check passing. The dev stack was left that way.

## Review

Two rounds, over the correctness, test-coverage, code-quality, standards,
architecture, documentation and safety lenses (round 1 also security).

### Round 1: COMMENT, 1 major, 17 minor, 6 suggestions

`meta/reviews/prs/0015-opensearch-connection-and-startup-check-hook-review-1.md`

Fixed (`791e056`):

- **Major 1:** no test showed the step backs off. The tests now assert the
  delays logged with each warning, with the cap raised to 0.04 s so the
  doubling shows; proven by the two mutations above.
- **Minors 3 and 4:** every `TransportError` was retried, and only
  `ConnectionError` was tested. Now `is_transient`, with a 503 retry test
  and 400/401/403/404 fail-fast tests.
- **Minor 16:** the plan's file list lacked `pyproject.toml`.
- **Minor 17:** the README still said `make up` waits until the api is
  healthy. The `make help` half of this fix was lost before the commit and
  is made in round 2's fixes.

Left as comments:

- **2. A bare `?` or `#` passes the URL validator.** An unlikely typo; the
  deployment ticket reworks URL validation with credentials (14).
- **5. Port 0 and path preservation untested.** Small validator gaps; same
  place as 2.
- **6. The ready-status log assertion is loose.** The runner and
  integration tests pin the exact `passed` line; tighten when the log
  messages settle with 6.5.
- **7. The timeout message is checked only for "OpenSearch".** Message
  wording belongs with 6.5's log and error format.
- **8. The retry reason repeats the exception name.** Cosmetic; 6.5
  decides the log format.
- **9. The port check relies on reading `.port`.** Tested by the bad-port
  cases, so a "simplification" would fail them.
- **10. The client is built with opensearch-py's default retries and
  timeout.** The request-time policy belongs to the first repository
  ticket; the deployment ticket adds TLS and auth to the same call.
- **11. Steps share data through a mutable context.** Decided when 0016
  adds the first such field.
- **12. Root `INFO` logging lets opensearch-py's logs through.** 6.5's
  logging setup replaces `basicConfig`.
- **13. Hidden transport retries make an attempt up to ~40 s.** Still
  bounded by the overall timeout; set with 10.
- **14. URLs with embedded credentials are accepted.** The deployment
  ticket (8.5, ADR-0009) owns credentials.
- **15. Tests import helpers from `conftest.py`.** Move them to a
  `fakes.py` when 0016 adds the next fake.
- **18. Compose not recreating the api was recorded only as "the report".**
  Raised below as the open item.
- **19. The timeout message can pair attempt N with attempt N-1's reason.**
  Rare and harmless; the message stays accurate to the last completed
  attempt.
- **20. A non-OpenSearch JSON reply fails as a bare `KeyError`.** It still
  fails fast; revisit if wrong-service URLs turn up.
- **21. Delays are patched through module globals.** Kept, as the plan
  chose; a retry policy seam comes with 23.
- **22. The lifespan yields nothing.** Deferred on purpose to the first
  repository ticket.
- **23. The polling loop isn't shared.** Extract `poll_until` when 0016
  adds the second poller.
- **24. SIGTERM isn't acted on during the check.** Harmless now; revisit
  when 0016/0020 add long steps that change state.

### Round 2: COMMENT, no critical or major, 3 minor, 2 suggestions

`meta/reviews/prs/0015-opensearch-connection-and-startup-check-hook-review-2.md`

The round 1 fixes were confirmed correct, with `make check` at 68 passed and
100% coverage. Fixed in this walkthrough:

- **Minor 1:** the plan's Implementation Approach, sketch, test list and
  criteria table still described the old retry rule.
- **Minor 2:** `make help` still said `make up` waits "until it is
  healthy". It now says until opensearch and ollama are healthy. The
  recorded output in the validation file is unchanged.

Left as comments:

- **3. Backoff is checked through the logged delay, not the sleep.** The
  mutations show the log tracks the delay used; an upper bound on calls
  would make the test timing-sensitive.
- **4. HTTP 429 fails fast.** Unlikely for one `_cluster/health` call on
  this stack; decide with 0016–0019, whose heavier steps might see it.
- **5. The 5xx boundary is tested only at 503.** `>= 500` is one
  comparison; widen the parametrization if `is_transient` changes.

## Open item for the user

`make up` runs `docker compose up -d --build --wait`. In Phase 3 it rebuilt
the `api` image after the code change but didn't recreate the running
container, so the old code kept running until a later run whose
configuration differed (recorded in the validation file, with Docker
Compose v2.38.2). Anyone running `make up` after a code change can see stale
behaviour with no hint why.

Proposed fix, not applied: build first, then force the `api` to be
recreated, for example

    up:
    	docker compose build api
    	docker compose up -d --wait --force-recreate api
    	docker compose up -d --wait

Limiting `--force-recreate` to `api` keeps OpenSearch and Ollama (and their
data) running; the last line starts anything not yet up. It belongs in its own small ticket, with a
command check in `meta/validations/`.

## Commits on the branch

| Commit | Message |
|---|---|
| `93b41ed` | Add plan for ticket 0015: OpenSearch connection and startup check hook |
| `39795c1` | Add failing tests for the OpenSearch startup check (ticket 0015) |
| `14197b7` | Add the startup check hook with the cluster health step (ticket 0015) |
| `791e056` | Address round 1 review of ticket 0015 |

This walkthrough's commit adds this document and the round 2 review, fixes
the plan and `make help`, and closes the ticket and the plan.
