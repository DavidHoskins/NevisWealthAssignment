---
date: "2026-12-06T23:30:00Z"
type: pr-review
skill: review-pr
target: "PR #0015"
pr_number: 0015
pr_title: "OpenSearch connection and startup check hook"
review_number: 2
verdict: COMMENT
lenses: [correctness, test-coverage, code-quality, standards, architecture, documentation, safety]
status: complete
---

## Code Review: #0015 - OpenSearch connection and startup check hook

**Verdict:** COMMENT

The round 1 fixes are correct. `is_transient` checks `ConnectionError` first, which also covers `ConnectionTimeout` and `SSLError`, so the "N/A" status code is never compared as a number. HTTP 5xx is retried. Any other HTTP error raises `StartupCheckError` at once, chained to the original error. It is not a `TimeoutError`, so the outer handler leaves it alone. The new tests would fail if the fixes were reverted. `make check` passes: 68 tests, 100% coverage. There are no critical or major findings. Three things are left over from the fixes: the plan's Implementation Approach still describes the old retry rule, the `make help` change was never committed, and the backoff is checked only through the logged delay. Three lenses separately raise one point: HTTP 429 is treated as permanent.

### Cross-Cutting Themes
- **HTTP 429 fails fast** (flagged by: correctness, safety, architecture). OpenSearch sends 429 for transient overload (circuit breaker, rejected execution), but `is_transient` treats it as permanent. This is unlikely on the current stack, and all three lenses rate it a suggestion.
- **Plan not fully updated for the new retry rule** (flagged by: documentation, standards). The Implementation Approach paragraph contradicts the plan's own "What We're NOT Doing" section and the code.

### Strengths
- ✅ `is_transient` is a small pure predicate, kept out of the polling loop. Later startup steps and the deployment ticket can reuse or narrow it in one place.
- ✅ A permanent error fails at once with the HTTP status in the message and the original error as `__cause__`. Tests pin this for 400, 401, 403 and 404: one call, no warnings, cause checked. So they can't pass by accident through the timeout path.
- ✅ The backoff test reads the delays from the warning records instead of timing anything. With a cap of 0.04, the expected `[0.01, 0.02, 0.04, 0.04]` shows both the doubling and the cap.
- ✅ The 503 test uses a plain `TransportError`, so it exercises the real `status_code >= 500` branch.
- ✅ The README Startup check section, the targets table and the Running-the-stack comment now match the code and the compose file. The validation record has mutation checks for the backoff assertions and a real wrong-prefix 400 run.

### General Findings
- 🟡 **Documentation**: `make help` (Makefile line 12, outside the diff) still says `make up` waits "until it is healthy" and so contradicts the corrected README. See finding 2.

## Findings by severity

### Critical
None.

### Major
None.

### Minor
1. `meta/plans/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md:184-188`: the Implementation Approach still says every `TransportError` is retried (documentation, standards)
2. `meta/validations/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md:552` and `Makefile:12`: the `make help` fix is recorded but was never committed (documentation)
3. `tests/unit/test_checks.py:156-160`: the backoff is checked through the logged delay, not the actual sleep (test-coverage)

### Suggestion
4. `app/bootstrap/checks.py:38-41`: HTTP 429 is treated as permanent and stops startup at once (correctness, safety, architecture)
5. `tests/unit/test_checks.py:105-115`: the 5xx retry boundary is tested only at 503 (test-coverage)

## Inline Comments

### 1. `meta/plans/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md:184-188` — Implementation Approach still says every TransportError is retried
**Severity**: minor | **Confidence**: high | **Lens**: documentation, standards

The paragraph still says "`TransportError` (which includes `ConnectionError`) and a status other than `yellow`/`green` count as 'not ready'. Any other exception propagates at once." Since the round 1 fix, only connection errors and HTTP 5xx are retried, and any other HTTP error raises `StartupCheckError` at once. The plan's "What We're NOT Doing" section and the README already state the new rule, so the plan now contradicts itself. Several other places were also not updated:
- the Phase 2 sketch of `wait_for_cluster_health` and the Desired End State entry for `checks.py`: no `is_transient`
- the Phase 1 test list and the tests-to-criteria table: they leave out `test_wait_for_cluster_health_retries_a_server_error_until_the_cluster_is_ready` and `test_a_client_error_fails_at_once_without_retrying`

**Impact**: Tickets 0016 to 0020 reuse this polling pattern and will read this paragraph as the rule. CLAUDE.md rule 7 says documents must be kept correct.

**Suggestion**: Reword the paragraph to: "Connection errors, HTTP 5xx and a status other than `yellow`/`green` count as 'not ready'. Any other HTTP error raises `StartupCheckError` at once, and any other exception propagates." Add `is_transient` to the Desired End State, and add the two tests to the Phase 1 list and the criteria table (ADR-0008).

---

### 2. `meta/validations/2026-12-06-0015-opensearch-connection-and-startup-check-hook.md:552` — The `make help` fix is recorded but was never committed
**Severity**: minor | **Confidence**: high | **Lens**: documentation

The round 1 re-run's `git status --porcelain` shows ` M Makefile`, but no commit on the branch changes the Makefile. The Makefile was last changed in ticket 0008, and the working tree is clean. `make help` (Makefile line 12) still says "Build the api image and start the stack, waiting until it is healthy". The api has no healthcheck, so `make up --wait` returns before the startup check finishes, and the help text contradicts the corrected README line for `make up`. It looks like the help-text half of the round 1 finding 17 fix was lost before the commit.

**Suggestion**: Change the help line to match the README (for example, "Build the api image and start the stack, waiting until OpenSearch and Ollama are healthy"), and commit it.

---

### 3. `tests/unit/test_checks.py:156-160` — Backoff is checked through the logged delay, not the actual sleep
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

The delays are read from the warning record's arguments (`record.args[2]`). If `await asyncio.sleep(delay)` were changed to sleep for `0` or a fixed value while the log still printed `delay`, every test would still pass. `cluster.calls >= 4` is only a lower bound.

**Suggestion**: Add an upper bound that a slow machine can only make easier to meet. With the real backoff, about 6 attempts fit in 0.2 s, so `assert 4 <= cluster.calls <= 8` would work. The alternative is to record the sleep durations by monkeypatching `checks.asyncio.sleep` in a separate test.

---

### 4. `app/bootstrap/checks.py:38-41` — HTTP 429 is treated as permanent and stops startup at once
**Severity**: suggestion | **Confidence**: medium | **Lens**: correctness, safety, architecture

`is_transient` retries only connection errors and status codes of 500 or above. OpenSearch sends 429 for `circuit_breaking_exception` and `es_rejected_execution_exception`. A 2 GB node that is still recovering shards can send one, and opensearch-py's transport doesn't retry 429 itself. The api has no restart policy, so a single 429 at startup keeps it down until someone runs `make up` again. That is the opposite misclassification to the one round 1 fixed. This is unlikely with today's single `_cluster/health` call, but 0016 to 0019 will probably reuse `is_transient` for heavier steps.

**Suggestion**: Either treat 429 as transient (`error.status_code == 429 or error.status_code >= 500`), with a test case and a README update, or record in the plan that leaving 429 out is a deliberate choice.

---

### 5. `tests/unit/test_checks.py:105-115` — The 5xx retry boundary is tested only at 503
**Severity**: suggestion | **Confidence**: high | **Lens**: test-coverage

`is_transient` retries `status_code >= 500`, but the only 5xx in the tests is 503. Changing the check to `> 500`, `>= 502` or `in (502, 503, 504)` would not fail any test.

**Suggestion**: Parametrize this test over `500` and `503`.

## Per-Lens Results

### Correctness
**Summary**: The fixes are correct. `ConnectionError` is checked first, so its "N/A" status code is never compared, and the `int` guard stops a `TypeError`. The fail-fast error escapes `except TimeoutError` with its cause kept. The backoff assertions match the loop, and the timeout can only fire inside `asyncio.sleep`, so there is exactly one warning per call.
**Comments**: finding 4.

### Test Coverage
**Summary**: The fixes are covered by tests that would fail if the fixes were reverted. Two small gaps are left: the backoff is checked through the log, not the sleep, and the 5xx boundary is tested only at 503.
**Comments**: findings 3 and 5.

### Code Quality / Standards
**Summary**: The fix code is clean and idiomatic. The test helpers and the parametrization follow the suite's style. The plan is still out of date.
**Comments**: finding 1 (standards).

### Architecture
**Summary**: The fixes fit ADR-0008. The step's shape and its extension points are unchanged. The only point is how 429 is classified.
**Comments**: finding 4.

### Documentation
**Summary**: The README and the plan's file list fixes are correct. The plan's Implementation Approach is still out of date, and the Makefile help text fix was never committed.
**Comments**: findings 1 and 2, and the general finding on Makefile:12.

### Safety
**Summary**: The split between transient and permanent errors is safe for this stack. Compose starts the api only after OpenSearch is healthy, and security is off. Boot-time 503s, including the future "security not initialized", are retried. The one gap is 429.
**Comments**: finding 4.
