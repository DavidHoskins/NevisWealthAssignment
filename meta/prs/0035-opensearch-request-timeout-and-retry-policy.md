---
date: "2026-12-08T22:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0035"
pr_title: "OpenSearch Request Timeout and Retry Policy"
status: complete
---

# 0035: OpenSearch Request Timeout and Retry Policy

**Stacked branch.**
`ticket/0035-opensearch-request-timeout-and-retry-policy` is based on
`base/after-0028`, not `master`, and merges into `base/after-0028`.
Tickets 0026 and 0028 are unmerged pending the user (see
`meta/notes/unattended-run-log.md`). Step 3 of epic 0031, after the 0034
tidy.

## Summary

- **One factory builds the OpenSearch client:**
  `build_opensearch(settings)` in `app/bootstrap/opensearch.py`, with
  `max_retries=0`, `retry_on_timeout=False` and
  `timeout=OPENSEARCH_REQUEST_TIMEOUT_SECONDS`. It is the only
  `AsyncOpenSearch(` construction in `app/`.
- **New setting `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`**, default 15
  (0032's slowest worst-case create, 3.93 s, × 3, rounded up to a
  multiple of 5), validated like the other timeouts.
- **`create_app(..., opensearch_factory=build_opensearch)`**: the lifespan
  gets the client through the factory, and `test_main.py` no longer
  monkeypatches `main.AsyncOpenSearch`.
- **No hidden retries:** a 5xx, a refused connection or a timeout now
  costs one try. The only OpenSearch retries left are `poll_until`'s,
  which back off and log each failed attempt (ADR-0008).
- **Behaviour change at startup:** a one-shot call between the waits
  (cluster settings, model search/register/deploy, pipelines, indices)
  now stops the start on a single transient error, where opensearch-py
  used to retry it up to three times. `make up` again resumes, since
  every step reads first.
- **Deviations from the plan:** none in the code. Phase 1's red runs
  errored at collection rather than failing, so `make test-unit`,
  `make test-component` and the guard were shown with
  `--continue-on-collection-errors`; the plan's ticked items say so.

## Changes

### 1. The client factory and the setting

`app/bootstrap/opensearch.py`, `app/config.py`, `app/main.py`,
`.env.example`

- **What:** `build_opensearch(settings) -> AsyncOpenSearch` with the
  policy above. `Settings.opensearch_request_timeout_seconds: Timeout =
  15`. `create_app` takes `opensearch_factory: Callable[[Settings],
  AsyncOpenSearch] = build_opensearch` and the lifespan opens
  `opensearch_factory(settings)`. `.env.example` lists the setting.
- **Why:** the lifespan built `AsyncOpenSearch(hosts=[...])` with
  opensearch-py's defaults: three silent retries on connection errors,
  `502`, `503` and `504`, and a 10 s timeout (0015 review, findings 10
  and 13). The same client serves requests, and a retried `_create` whose
  first try was applied answers `409` to its own write; a timed-out write
  may still have been applied (0032). Only code that knows the operation
  should retry.
- **Effect:** every OpenSearch call, at startup and (from 0039) during
  requests, is one request bounded by 15 s. The waits still retry on
  their own: `is_transient` covers every `ConnectionError` (including
  `ConnectionTimeout`) and every status ≥ 500, everything opensearch-py
  used to retry. The one-shot startup calls stop on one transient error
  (Summary). It also removes a hazard: a retried `register_model` whose
  first try was applied could create a second model. TLS and credentials
  (design 8.5) have one place to go. `main.py` imports `AsyncOpenSearch`
  only for the type.

### 2. Tests

`tests/unit/test_opensearch.py` (new), `tests/unit/test_config.py`,
`tests/unit/test_main.py`, `tests/integration/conftest.py`,
`tests/integration/test_startup_check.py`

- **What:**
  - `test_opensearch.py`: the factory's transport has `max_retries` 0,
    `retry_on_timeout` False, the configured timeout and URL; and three
    tests against an in-process aiohttp loopback server: a `503` fails
    after one request and one warning, a refused connection fails at once
    with one warning, and a request slower than the timeout raises
    `ConnectionTimeout` after one try. They run under the `unit` marker.
  - `test_config.py`: the default, a value from the environment, and the
    four invalid values (0, -1, inf, nan) naming the variable.
  - `test_main.py`: a `factory` fixture records the settings it was built
    for; a new test pins `build_opensearch` as the default.
  - The integration `opensearch` fixture uses `build_opensearch(Settings())`,
    so the whole integration suite runs with the production policy.
  - A new integration test runs the lifespan on an emptied cluster and
    then again: the first start logs exactly the expected `Set` and
    `Created` lines, the second none starting `Created` or
    `Set cluster setting`.
- **Why:** the acceptance criteria. Only a real HTTP answer goes through
  opensearch-py's retry loop and its log line, hence the loopback server.
- **Effect:** unit 474 → 483, component 84, integration 42 → 43.

### 3. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:** the README's Health section (each request bounded, no
  retries), the `start_period` sentence (the requests between the waits
  are bounded by the request timeout), startup step 1 ("the failed
  attempts logged are all the failed attempts made"), and a paragraph
  after the steps: the one-shot calls aren't retried, `make up` again
  resumes, with a pointer to design 8.7's duplicate-register window. The
  design: 1.2 ("Retries at startup"), 1.3, 6.1, 6.2, the 6.7 settings
  table, 8.3 and a new 8.7 known limit (the stale-address hang).
- **Why:** the ticket's documentation requirement and the review rounds.
- **Effect:** whoever raises the request timeout must check the
  `start_period` margin (about 20 one-shot calls × the timeout).

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`;
`meta/validations/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md`
records each with its exit code.

| When | Result |
|---|---|
| Before | unit 474, component 84, integration 42; `make check` 558 passed, 100%; the running client has 3 retries and the 10 s default timeout |
| Phase 1 red | `test_main.py` and `test_opensearch.py` error at collection (14 tests), seven `test_config.py` tests fail, the other 462 unit and 84 component tests pass; lint passes; mypy fails only on the missing names; `app/` unchanged |
| Guard | 43 integration tests pass on the old code, the new one included (exit 1 from the two collection errors only) |
| Phase 2 | `make check` 567 passed, 100%; `make test-integration` 43 passed; unit 483, component 84, integration 43 |
| Phase 3 | the running api's client: `0 False {'timeout': 15.0}`; startup check passes, `/health` `200` |
| Round 1 fixes | the empty-cluster test fails alone on a fresh cluster before, passes alone, as the file and in the suite after; `make check` 567, `make test-integration` 43 |
| Close-out | `make check`: 567 passed, 100%, exit 0 |

**Retries, before and after (Phase 3, block 3).** With OpenSearch
stopped, a `/health` call and a direct call of the client each logged 4
`opensearch` lines before (one try, three retries) and 1 after.

**The stale-address hang.** The first `/health` call just after the stop
got no answer within the 5 s health timeout, with no `opensearch` line,
in the "after" run (and, as first recorded, in the first "before" run,
whose output wasn't kept). A fresh process fails to resolve `opensearch`
at once, and a call 15 s later fails at once. The likely cause is
aiohttp's DNS cache (10 s by default) holding the stopped container's
address. It is pre-existing, can't reach the startup check (new client,
empty cache), and is bounded in `/health`; design 8.7 states it.

**The `503` after a restore** is the known limitation of design 8.7: the
model reads `DEPLOYED` before ML Commons redeploys it. Blocks 1 and 2
were run again once the stack had settled.

`.env` was neither read nor changed.

## Review

Two rounds.

### Round 1: COMMENT, no critical, 1 major, 8 minor, 7 suggestions

`meta/reviews/prs/0035-opensearch-request-timeout-and-retry-policy-review-1.md`

**The major: the validation record didn't fully match the runs.** Three
`docker compose ps` outputs in separate runs were identical. Each block
was then compared with the raw output its script wrote. One block, the
first "before" run of block 3, was copied: its raw output had been
overwritten by the second run, so its `ps` lines were the second run's.
That block has been removed as unverifiable, with a note giving what it
first recorded. The other two blocks the review suspected ("before:
second run" and "Settling") are genuine: they match their raw files, and
round 2 confirmed them against the raw outputs and the WSL VM's boot
history (`last -x reboot`: the VM restarted several times, and Ollama
was started by the first `make up` after each boot, so it read
`Up 2 minutes` both times). The diagnostic, guard and end-state blocks
also gained the commands they had left out.

Fixed in `0399238`:

- **The empty-cluster test relied on an earlier test** (minor): it now
  counts only the `Set cluster setting` line for `action.auto_create_index`,
  which its fixture clears.
- **The README didn't say one-shot startup calls fail on one transient
  error** (minor), and "the attempts logged are all the attempts made"
  overstated it: both fixed.
- **The stale-DNS hang was only in the validation** (minor): design 8.7
  states it as a known limit.
- **The plan ticked Phase 1 boxes for runs that exited non-zero** and the
  validation mislabelled one run (minors): the plan's items say how they
  ran; the run has its own block.
- **The `start_period` margin depends on the request timeout**
  (suggestion): the README and design 8.3 say so.

Left as comments:

- **Loopback tests' timing and port** (minors): the slow-request test has
  a 0.1 s budget for the handler to run; `closed_port()` could in theory
  be reused before the request.
- **A single transient error on a one-shot call fails `make up`** (minor):
  intended and documented; a bounded, logged retry around the read-only
  calls is an option if it proves flaky.
- **Suggestions:** declare an `OpenSearchFactory` alias once in
  `app/bootstrap/opensearch.py`; compare whole log messages in the
  integration test; reword the `unit` marker or move the loopback tests to
  `component`; move the client factory out of `bootstrap` when 0039 lands;
  word a timed-out write in `request()` as "may have been applied"; drop
  "retries" from design 6.x's alternatives table.

### Round 2: COMMENT, no critical or major, 4 minor, 1 suggestion

`meta/reviews/prs/0035-opensearch-request-timeout-and-retry-policy-review-2.md`

Round 1's fixes are correct; the record matches its raw outputs line for
line, apart from the declared trims.

Fixed in the closing change (documentation only):

- **The validation said the second start "expects no change of any
  kind"** (minor): it now says the check rejects only lines starting
  `Created` or `Set cluster setting`.
- **Design 8.7 called the hang "measured"** (minor): now "seen in 0035",
  with the ~10 s attributed to aiohttp's default DNS cache.
- **The validation cited the lost first "before" run as evidence**
  (minor): it now says that run's output wasn't kept.
- **The README's "Run `make up` again" didn't mention the
  duplicate-register window** (minor): it points to design 8.7.

Left as comments:

- **The second-start check misses `Rewrote cluster setting`,
  `Registering`, `Deploying` and `Pulling` lines** (the test side of the
  first minor): a start that rewrote a cluster setting every time would
  pass. Widening `CHANGES` is a test change, out of scope here.
- **Dropping `retry_on_timeout=False` fails no test** (suggestion): it is
  the library default; the assertion would catch a change of it.

## Commits on the branch

Base: `base/after-0028`.

| Commit | Message |
|---|---|
| `7a0e5e8` | Add approved plan for ticket 0035 |
| `4995e37` | Build the OpenSearch client without hidden retries (ticket 0035) |
| `4c85c57` | Document the OpenSearch request policy, tick 0035 plan |
| `970200c` | Add round 1 review of ticket 0035 |
| `0399238` | Address round 1 review of ticket 0035 |
| `e9604d9` | Add round 2 review of ticket 0035 |

The closing commit adds this document and the run log entry, makes the
round 2 documentation fixes, records `make check` in the validation, and
closes the ticket and the plan.
