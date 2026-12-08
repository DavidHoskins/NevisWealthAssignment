---
date: "2026-12-08T20:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0035-opensearch-request-timeout-and-retry-policy"
pr_number: 0035
pr_title: "OpenSearch Request Timeout and Retry Policy"
review_number: 1
verdict: COMMENT
lenses: [architecture, code-quality, test-coverage, correctness, documentation, safety]
status: complete
---

## Code Review: 0035 - OpenSearch Request Timeout and Retry Policy (round 1)

**Verdict:** COMMENT (no critical findings; 1 major, 8 minor, 7 suggestions)

The code change is small and correct. `build_opensearch(settings)` is the only `AsyncOpenSearch(` construction in `app/`, with `max_retries=0`, `retry_on_timeout=False` and `timeout=OPENSEARCH_REQUEST_TIMEOUT_SECONDS`. The lifespan gets it through `create_app(..., opensearch_factory=build_opensearch)`, which follows the existing `steps` and `routers` seam, and `test_main.py` no longer monkeypatches `main.AsyncOpenSearch`. The new setting reuses the `Timeout` type, so it is validated (positive and finite) and its errors name the variable. All five acceptance criteria have a matching test or a recorded run. No test was lost in the `test_main.py` rewrite: the old `hosts=[url]` check is now split between `built_for == [settings]` and the factory test's `transport.hosts` assertion.

**Does the startup check still survive transient failures?** Yes, for its waits. Every wait (cluster health, the ML tasks, the model settle) goes through `poll_until`, and `is_transient` treats every `ConnectionError` (including `ConnectionTimeout`) and every status ≥ 500 as retryable. That covers everything opensearch-py used to retry. Each attempt is now one request bounded by 15 s, inside the wait's own `asyncio.timeout`. The one real behaviour change is in the one-shot `request()` calls between the waits (cluster settings, model search/register/deploy, pipelines, indices): a single 502/503/504 or dropped connection now stops the start, where opensearch-py used to retry up to three times with no delay. Design 1.2 states this and says `make up` again resumes, since every step reads first. The README doesn't (finding 2). Every step reading first makes this safe, and dropping the retries also removes a real hazard: a retried `register_model` whose first try was applied could create a second model.

**The first `/health` hang after OpenSearch stops is pre-existing, not introduced or worsened.** The validation records the same hang in the "before" run (`probe-0035-before`, reason `no answer within 5.0 s`, no `opensearch` log lines) as in the "after" run. Before, the request timeout was 10 s with `retry_on_timeout=False`; after, it's 15 s with no retries. Both are longer than the 5 s health timeout, so `/health` gives the same status and reason either way. The diagnosis (aiohttp's 10 s DNS cache keeping the stopped container's address, so the connect hangs instead of failing) fits the evidence: a fresh process fails to resolve at once, and a call 15 s later fails at once with `ClientConnectorDNSError`. It's real behaviour of a long-lived client, not only a measurement artefact. But it can't reach the startup check, which runs with a new client and an empty cache, and inside `/health` it is bounded. The only difference is that an unbounded call now waits up to 15 s instead of 10 s, which matters for the request-time repositories (0039) (finding 9).

**The major finding is in the validation record.** Three `docker compose ps` outputs from separate runs are identical to the second, including `nevis-ollama-1 Up 2 minutes` at 03:48, 03:53 and about 04:06. `make up` only force-recreates `api`, so Ollama can't have been up for two minutes at all three times. At least two of the blocks aren't the output of the command they follow.

The branch is based on `base/after-0028`; only this ticket's change was reviewed. Security, standards, usability, performance, database, compatibility and portability were skipped. The change adds a client factory and a timeout setting, with no new input, endpoint, data or deployment surface, and the selected lenses cover the rest. Nothing was run for this review; the validation file records `make check` (567 passed, 100% coverage) and `make test-integration` (43 passed) green after Phase 2.

### Cross-Cutting Themes

- **One-shot startup calls now fail on a single transient error** (flagged by: correctness, documentation, safety). This is intended and stated in design 1.2. The README's Startup check section only describes step 1's wait, and its "the attempts logged are all the attempts made" overstates things.
- **The stale-DNS hang** (flagged by: architecture, correctness, safety). It is pre-existing, and only the validation file records it. All three lenses suggest stating it as a known limit for the request-time work.
- **The validation and the plan claim more than the runs show** (flagged by: documentation). There are the copied `ps` outputs, a "run again with the flag" block that starts with a run without it, and Phase 1 boxes ticked for `make` runs that exited non-zero.

### Tradeoffs

- **Safety vs. operability.** No transport retries means no silent duplicate writes (safety), but a blip on a read-only one-shot call now fails `make up` (operability). The safety lens suggests that, if this proves flaky, a bounded and logged retry could go around the read-only calls only (`get_settings`, `search_models`, `indices.get`), never the writes. ADR-0008 allows that.

### Strengths

- ✅ One construction point states the whole transport policy. TLS and credentials (design 8.5) have one place to go.
- ✅ Retry ownership now matches ADR-0008: the only retries are `poll_until`'s, which back off and are logged. Design 1.3 explains why (a retried `_create` answers `409` to its own write; a timed-out write may have been applied).
- ✅ The injected `opensearch_factory` replaces monkeypatching of `main`, and the signature test pins the default. If the lifespan ignored the parameter, `test_lifespan_runs_the_check_with_the_client_the_factory_builds` would fail.
- ✅ Each policy test fails if a line of the factory is dropped: without `max_retries=0` the 503 test sees a second request and the refused test logs 4 warnings; without the timeout the slow-server test succeeds.
- ✅ The integration `opensearch` fixture now uses `build_opensearch(Settings())`, so the whole integration suite runs with the production retry policy. It guards the one-shot calls against losing their hidden retries.
- ✅ The new integration test checks the exact change lines on an empty cluster and that a second start changes nothing, which tests idempotency directly.
- ✅ The timeouts are layered: 5 s for the whole health check, 15 s per request, and each wait's own bound. The design 8.3 margin still holds (about 20 one-shot calls × 15 s ≈ 5 min, inside the 40 min `start_period` over the 32 min worst case).
- ✅ The validation is candid: it records the "before" count that wasn't 4, explains the hang, and reruns the block after the cache expires.

### General Findings

- 🔵 **Correctness / Architecture / Safety** (minor): the stale-DNS hang (summary above) is pre-existing and recorded only in the validation file. Consider one line in design 1.3 or 8.7: within about 10 s of OpenSearch going away, a call can hang until its timeout instead of failing at once, so request-time code should treat `ConnectionTimeout` as "outcome unknown". Alternatively, pass a connector with a short DNS TTL when 8.5 adds TLS to the factory.
- 🔵 **Safety** (suggestion): `request()` in `app/bootstrap/runner.py:87-89` reports a `ConnectionTimeout` on a write (`register`, `deploy`, `create index`) as `OpenSearch failed to …: HTTP N/A`, while design 1.3 now says a timed-out write may still be applied. This is harmless at startup, since the next start reads first. Word it as "no answer within N s; it may have been applied", and carry the distinction into 0037's domain errors.
- 🔵 **Documentation** (suggestion): design 6.x's alternatives table (line 1087) still lists "retries" as something the official client gives us, and since 0035 the app turns them off. Drop "retries" there or note that the app disables them.

---
*Review generated by /review-pr*

## Inline Comments

### 1. `meta/validations/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md:142` — Identical `docker compose ps` output in three separate runs
**Severity**: major | **Confidence**: high | **Lens**: documentation

The `ps` output at lines 142-146 ("before: first run", about 03:48), lines 257-261 ("before: second run", about 03:53) and lines 590-594 ("Settling", about 04:06) is identical: `api Up 19 seconds`, `ollama Up 2 minutes`, `opensearch Up 46 seconds`. `make up` force-recreates only `api` (`Makefile:39`), and nothing in the blocks restarts Ollama, so it can't have been up for two minutes at all three times. The Settling copy fits the "after" block's ages (8→19 s, 35→46 s), so the two "before" copies are the suspect ones. The record claims to show each command's real output (rule 3), so evidence that the stack ended each "before" block healthy is not shown. **Suggestion:** replace the two "before" `ps` outputs with what was actually captured, or remove them and say they weren't captured. The `curl` → `200` right above each one already shows the restore.

### 2. `README.md:290` — README doesn't say the one-shot startup calls now fail on one transient error
**Severity**: minor | **Confidence**: medium | **Lens**: correctness, documentation, safety

**Correctness / Documentation:** the README covers the no-retry client only for step 1's wait. Steps 2-6 go through `request()`, where a 502/503/504 or a dropped connection (e.g. a pooled keep-alive the server closed, which opensearch-py raises as `ConnectionError`) used to be retried up to three times and now stops the start. Design 1.2 says this and that `make up` again resumes; the README doesn't. Also, "the attempts logged are all the attempts made" (line 292) overstates it: `poll_until` logs only failed attempts. **Safety:** the `api` service has no restart policy, so the start stays failed until someone reruns it. That is safe, since every step reads first. **Suggestion:** add one sentence, e.g. "The calls between the waits aren't retried: an error stops the api, and `make up` again resumes, since every step reads first." Change the wording to "the failed attempts logged are all the failed attempts".

### 3. `tests/integration/test_startup_check.py:45` — Empty-cluster test relies on an earlier test having set the ML node setting
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

The exact list expects one `Set cluster setting` line, the one for `action.auto_create_index`. The fixtures clear only that setting, not `plugins.ml_commons.only_run_on_ml_node`. On a fresh test cluster where this test runs first (e.g. `-k empty_cluster`), step 2 also logs `Set cluster setting plugins.ml_commons.only_run_on_ml_node`, and the assertion fails. It passes in the suite only because the healthy-cluster test (and `test_embedding_model.py`) run first. **Suggestion:** filter the `Set` lines by `AUTO_CREATE_SETTING`, or also clear the ML node setting and expect both lines.

### 4. `tests/unit/test_opensearch.py:99` — Slow-request test has a 0.1 s budget for the handler to run
**Severity**: minor | **Confidence**: low | **Lens**: test-coverage

The 0.1 s timeout covers connection setup and dispatch, so the handler must record the request within 0.1 s or `seen == ["/_cluster/health"]` sees an empty list. The server and client share one loop. On a loaded Docker-on-WSL run with coverage, that's unlikely but possible. **Suggestion:** widen the margin (e.g. 0.5 s against a 5 s sleep), or wait on an `asyncio.Event` set by the handler.

### 5. `tests/unit/test_opensearch.py:38` — `closed_port()` binds, closes and returns a port that could be reused
**Severity**: minor | **Confidence**: low | **Lens**: test-coverage

Another process, or a parallel `TestServer` on port 0, could take the port before the request. The suite runs serially in one container, so this is contrived today; it becomes reachable with pytest-xdist. **Suggestion:** accept it, or keep a socket bound but not listening for the duration of the request (Linux refuses the connect).

### 6. `meta/validations/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md:329` — "Run again with `--continue-on-collection-errors`" block starts with a run without the flag
**Severity**: minor | **Confidence**: high | **Lens**: documentation

The first command under that sentence is a plain `make test-component` that is interrupted with exit 2. Only the two `pytest` commands after it use the flag. A reader can take the interrupted run for the flagged one. **Suggestion:** move that run above the sentence, or drop it.

### 7. `meta/plans/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md:474` — Phase 1 boxes ticked for `make` runs that exited non-zero
**Severity**: minor | **Confidence**: high | **Lens**: documentation

"`make test-component` passes (84)" is ticked, but it exited 2 on collection errors. "The guard: `make test-integration` passes" was run by hand with `--continue-on-collection-errors` and exited 1. The `make test-unit` item says the `test_main.py` tests "fail", but they errored at collection. The validation explains all of this; the plan doesn't. **Suggestion:** add a short note to these items pointing to validation, Phase 1.

### 8. `meta/research/2026-12-01-search-api-architecture.md:180` — A single transient error on a one-shot call now fails `make up`
**Severity**: minor | **Confidence**: medium | **Lens**: safety

This is stated here, so it's a known limit. A first start that is otherwise healthy, e.g. ML Commons answering a 5xx just after the cluster turns yellow, needs a manual rerun. Nothing is lost, and the old retries had no delay, so they rarely bridged a real gap. **Suggestion:** none required. If it proves flaky, see Tradeoffs.

### 9. `app/main.py:37` — Factory type written inline here and redefined as an alias in the tests
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

`Callable[[Settings], AsyncOpenSearch]` is in `create_app`'s signature, and `tests/unit/test_main.py` defines `OpenSearchFactory` with the same shape. **Suggestion:** declare `OpenSearchFactory` once in `app/bootstrap/opensearch.py` and use it in both places.

### 10. `tests/integration/test_startup_check.py:45` — Assertion compares the first three words of each log line
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

Prefix filtering (`CHANGES`) combined with `split(" ")[:3]` makes it hard to see which part of each message the test depends on, and a failure shows a nested-list diff. **Suggestion:** compare whole messages, or use readable prefixes such as `"Created index client-emails-v1"`.

### 11. `tests/unit/test_opensearch.py:8` — Loopback tests do socket I/O under the `unit` marker ("no I/O")
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

The plan chose real HTTP on purpose: only a real answer goes through opensearch-py's retry loop and its log line. Still, the marker's description no longer matches what `-m unit` selects. **Suggestion:** reword the marker ("no I/O beyond in-process loopback"), or move the three loopback tests to `tests/component/`.

### 12. `app/bootstrap/opensearch.py:8` — The request-time client factory lives in `bootstrap`
**Severity**: suggestion | **Confidence**: medium | **Lens**: architecture

The plan made this choice deliberately, and design 6.2 allows imports from bootstrap. Once the 0039 repositories use the client on every request, services will depend on a package named for startup. **Suggestion:** no change now. Consider a neutral module (e.g. `app/opensearch.py`) when 0039 lands.

### 13. `meta/research/2026-12-01-search-api-architecture.md:1538` — The `start_period` margin depends on keeping the request timeout small
**Severity**: suggestion | **Confidence**: medium | **Lens**: safety, documentation

At 30 s or more, about 20 one-shot calls can use up the roughly 8 min margin, and the api would read unhealthy while the check still runs. 8.3 now names the timeout, and the README's matching sentence (README.md:272-273) wasn't updated. **Suggestion:** make the coupling explicit (about 20 requests × `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` must fit the margin), and add the same parenthetical to the README.
