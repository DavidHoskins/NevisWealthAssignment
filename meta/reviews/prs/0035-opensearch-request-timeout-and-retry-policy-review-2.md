---
date: "2026-12-08T21:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0035-opensearch-request-timeout-and-retry-policy"
pr_number: 0035
pr_title: "OpenSearch Request Timeout and Retry Policy"
review_number: 2
verdict: COMMENT
lenses: [documentation, correctness, test-coverage]
status: complete
---

## Code Review: 0035 - OpenSearch Request Timeout and Retry Policy (round 2)

**Verdict:** COMMENT (no critical or major findings; 4 minor, 1 suggestion)

Round 1's fixes are in `0399238`. They are correct, and the round 1 major finding is resolved. The production code hasn't changed since round 1 and is still correct.

**The validation record matches its runs.** Every block was compared with the raw output its script wrote: `baseline`, `p3_12_before`, `diag`, `p3_3_before`, `red`, `red2`, `guard`, `green`, `p3_12_after`, `p3_3_after`, `settle`, `p3_12_after2` and `final` in `scratchpad/s35`, and `alone_before` and `after` in `scratchpad/r1`. Every command, output line and exit status matches. The only differences are the declared ones: tracebacks trimmed to `…`, `$S` written for the scratchpad path, and `$TC` shown expanded.

**The "Record corrections" section is honest, and it shows that round 1's major finding was only partly right.** The identical `ps` lines in "before: second run" (about 03:54) and "Settling" (about 04:07) really are in `p3_3_before.out` and `settle.out`. The correction explains them by WSL VM restarts, and the VM's boot log confirms it: `last -x reboot` shows boots at 03:49, 03:52, 03:56, 04:00 and 04:09. Ollama was started by the first `make up` after each boot. That gives `Up About a minute` at 03:51 (boot at 03:49) and `Up 2 minutes` at 03:54 (boot at 03:52) and at 04:07 (`make up` at about 04:05). Only the first "before" run is unverifiable: its output was overwritten. The record removes that block, says why it can't be run again, and gives what it first recorded (count 0, `no answer within 5.0 s`) as unverifiable. It also discloses the guard script's `pkill` of an earlier run whose output wasn't kept.

**The integration test fix is sound.** `CLEARED = ("Created", f"Set cluster setting {AUTO_CREATE_SETTING} ")` counts only the setting the fixture clears. The trailing space stops it matching a longer setting name. The only bootstrap messages that start with `Created` are the index and pipeline lines (`indices.py:32`, `pipelines.py:29`). If the step took the `Rewrote` branch instead of `Set`, the exact list would still fail. No coverage is lost: `only_run_on_ml_node` on an emptied cluster is still checked in `tests/integration/test_embedding_model.py` (value at :57, log line at :64) and in `tests/unit/steps/test_cluster.py:173`. The record shows the test failing alone on a fresh test stack before the change, then passing alone, as the whole file and in the suite (43) after it.

**The round 1 documentation fixes are correct.** The README's new paragraph, the "failed attempts" wording and the `start_period` sentence all match `runner.py`. Steps 2 to 6 go through `request()`, which stops on any `TransportError` except the allowed 404 and already-exists cases. Every step reads first. `poll_until` logs every failed attempt it retries. The plan's "As run" notes match the validation. Design 8.7's new bullet is accurate apart from its provenance (finding 2).

Nothing was run for this review apart from read-only `docker inspect`, `docker logs` and `last` in WSL, used to check container start times and VM boots. The record shows `make check` (567 passed, 100% coverage) and `make test-integration` (43 passed) green after the round 1 fixes. Security, architecture, code quality, standards, usability, performance, database, compatibility, portability and safety were not run again: round 1 covered them, and the fixes are docs plus one test filter.

### Cross-Cutting Themes

- **The second-start "no change" check is narrower than the record says** (flagged by: correctness, test-coverage). The assertion filters on `CHANGES = ("Created", "Set cluster setting")`, but the validation says it "expects no change of any kind".
- **Claims that lean on the unverifiable first "before" run** (flagged by: documentation). Design 8.7 calls the hang "measured", and the validation's "after" note cites the first "before" run as a second instance of the hang without qualifying it.

### Strengths

- ✅ The validation record now matches the raw outputs line for line. The corrections section removes what can't be verified instead of reconstructing it.
- ✅ The VM boot history confirms the record's explanation of the repeated Ollama ages.
- ✅ The test fix is precise and doesn't depend on test order. It was shown failing before the change and passing after it in all three ways it's run.
- ✅ No test was lost against `base/after-0028`, and every acceptance criterion has a test or a recorded run.
- ✅ The README claims added in round 1 are true of `runner.py` and the steps.
- ✅ The design's cross-references (1.2, 1.3, 6.2, 6.7, 8.3, 8.7, and "as 0032 found") resolve.

### General Findings

None beyond the inline comments.

---
*Review generated by /review-pr*

## Inline Comments

### 1. `tests/integration/test_startup_check.py:56` — Second-start check misses `Rewrote`, `Registering`, `Deploying` and `Pulling` lines
**Severity**: minor | **Confidence**: medium | **Lens**: correctness, test-coverage

`CHANGES = ("Created", "Set cluster setting")` doesn't match `Rewrote cluster setting …` (`cluster.py:52`), `Registering embedding model …`, `Deploying embedding model …` or `Pulling summary model …`. A second start that rewrote `action.auto_create_index` every time would pass. `test_embedding_model.py`'s second-run test covers the model, but no integration test checks that a rewrite happens only once. The validation's round 1 note (`meta/validations/…-retry-policy.md:707-708`) says "The second start still expects no change of any kind", which claims more than the test checks. **Suggestion:** widen `CHANGES` to include `"Rewrote cluster setting"`, `"Registering"`, `"Deploying"` and `"Pulling"`, or reword the validation sentence to say which lines are checked.

### 2. `meta/research/2026-12-01-search-api-architecture.md:1754` — 8.7 calls an inferred cause and window "measured"
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

The bullet says "For about 10 s after OpenSearch stops, a long-lived client can hang … (measured in 0035)". 0035 saw the hang once with kept output (the "after" run) and once without (the lost first "before" run). The 10 s is aiohttp's default DNS cache TTL, which the validation gives as the "likely cause". It wasn't measured, and the kept "before" run failed at once with no hang. **Suggestion:** "(seen in 0035; likely aiohttp's 10 s DNS cache keeping the stopped container's address)". Optionally point "outcome unknown" at design 3.1 as well as at 0032.

### 3. `meta/validations/2026-12-08-0035-opensearch-request-timeout-and-retry-policy.md:565` — "as in the first 'before' run" cites the unverifiable run as evidence
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

After the corrections, the first "before" run has no raw output and is marked unverifiable (lines 103-114). The "after" note still says the first call "hung past the 5 s health timeout, as in the first 'before' run", without that qualifier. The record's support for "pre-existing, not caused by this change" now rests on that run. The kept "before" run doesn't show the hang, so it's no evidence either way. The mechanism (the DNS cache, timing-dependent) doesn't depend on the change, so the conclusion is plausible. **Suggestion:** "as first recorded for the first 'before' run, whose output wasn't kept".

### 4. `README.md:359` — "Run `make up` again to resume" doesn't mention the duplicate-register window
**Severity**: minor | **Confidence**: low | **Lens**: correctness

Suppose `register_model` is applied but its answer is lost (a dropped connection, or a timeout after 15 s). If the rerun searches before the model document exists, it registers the model twice, and the next start stops on two models. Design 8.7 already states this window (about 2 s), so it's a known limit. With no transport retries, it's one more way in, but `make up` recreating the api takes longer than 2 s. **Suggestion:** optionally add "(see design 8.7 for the one exception during model registration)".

### 5. `app/bootstrap/opensearch.py:13` — Dropping `retry_on_timeout=False` fails no test
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

It's opensearch-py's default, so the attribute assertion still passes without the line. Round 1's strength "each policy test fails if a line of the factory is dropped" is slightly overstated for this line. Behaviour is the same, since `max_retries=0`. **Suggestion:** none needed. The line documents the policy, and the assertion would catch a change of the library default.

## Per-Lens Results

### Documentation

**Summary**: Round 1's documentation findings are fixed correctly. The README paragraph, the "failed attempts" wording, the `start_period` sentence and the plan's "As run" notes all match the code and the validation. The corrected validation blocks match the raw outputs, and the cross-references resolve. One minor issue: design 8.7 calls an inferred ~10 s window "measured".

**Comments**: finding 2.

### Correctness

**Summary**: The test fix holds up. The prefix matches only the auto-create `Set` line, and an unexpected `Rewrote` on the first start would still fail. The production code is unchanged and correct. The README claims match `runner.py`, the steps and `poll_until`. Two minor gaps: the second-start filter, and the duplicate-register window already stated in design 8.7.

**Comments**: findings 1 and 4.

### Test Coverage

**Summary**: The fix is sound and loses no coverage. The ML node setting is still covered in `test_embedding_model.py` and `test_cluster.py`. No test was lost, and every acceptance criterion has a test or a recorded run. Each behavioural line of `build_opensearch` is pinned except `retry_on_timeout=False`, which is the library default. The second-start assertion is narrower than the validation says.

**Comments**: findings 1 and 5.
