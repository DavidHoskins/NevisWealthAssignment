---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0037-domain-errors-as-problem-details"
pr_number: 0037
pr_title: "Domain Errors as Problem Details"
review_number: 2
verdict: COMMENT
lenses: [correctness, security, code-quality, test-coverage, documentation]
status: complete
---

## Code Review: 0037 - Domain Errors as Problem Details (round 2)

**Verdict:** COMMENT (no critical findings; 1 major, 6 minor, 3 suggestions)

Round 1's two majors are resolved. The README rows and design 5.3's table now split OpenSearch (`503`) from Ollama (`503` / `504` / `502`), which agrees with 5.4, 1.3, 3.3 and spikes 0032 and 0033 (finding 1 of round 1). The validation record's Recording paragraph now names block 05 as the one piped `make check` and says why its exit can be trusted; no other `make` test run is piped, in round 2 either (finding 2 of round 1). The code changes in `ab66db7` are small and correct for every caller that exists or is planned. One new major is in the plan, which was not updated for round 1, unlike the plans for 0014, 0015, 0026, 0028 and 0036 (finding 1).

**`reason` and `fields`, checked against the four questions:**

- **A reserved `LogRecord` name raises, and the `503` becomes a `500`.** Yes. `Logger.makeRecord` raises `KeyError("Attempt to overwrite ... in LogRecord")` for `name`, `msg`, `args`, `module`, `message`, `asctime` and the other record attributes. That happens inside the handler, so `ServerErrorMiddleware` answers with the generic `500`. `Unhandled error` is logged and the `Dependency error` line is lost. This review confirmed it in Docker: `fields={"name": ...}` and `fields={"message": ...}` both gave `500` with `Unhandled error` and `Request handled` `500` (scratchpad `r2/02-probe.txt`).
- **`fields` can overwrite `request_id`.** Yes. `add_request_id` keeps a `request_id` that is already on the record, so `fields={"request_id": "x"}` logged the `Dependency error` line under `x`, while `Request handled` kept `rid-123`. A field named `event` also replaced `Dependency error` in the output line. `level`, `logger` and `exception` are open to the same overwrite through pythonjsonlogger; only `event` was run.
- **Field values are redacted.** Yes. The filter walks every non-reserved record attribute through `entry` → `field`. Credential-named keys become `[REDACTED]`, the configured strategies apply (`email` is masked), and every other value is pattern-scrubbed. The component test shows `email` and the email inside `reason` masked. `reason` itself is only pattern-scrubbed (finding 6).
- **Nothing from `reason` or `fields` reaches the body.** Confirmed. `problem_response` gets only the fixed detail, `str(error)` stays the dependency name, and the component test checks that `llama`, `not found`, `jane`, `neviswealth` and the client ID are absent from the response.

`fields` is spread before the handler's own keys, so it can't replace `dependency`, `status`, `cause` or `reason`. The collisions are graded minor: no code passes `fields` yet, and the keys 0040 and 0041 plan to use (`client_id`, `email`) are safe. But `name` is a natural key in a clients domain, and 5.4 sets no rule on key names, so this should be settled before 0040 (findings 2 and 3).

**The base-class `503` mapping is right.** Starlette walks `type(exc).__mro__`, so the three concrete classes and their subclasses find their own entry first. Only a bare `DependencyError`, or a class that subclasses it directly, reaches the fallback. The order of the dict's entries doesn't matter. The new `base` case runs through the full parametrised test, and the red run (block 28) shows it as `500` before the entry was added.

**The recursive no-HTTP test is sound but not proven recursive.** `walk_packages(..., "app.services.")` lists a subpackage even when importing it fails. The explicit `import_module` loop then raises again, so the test still fails. The subset check on the qualified names means an empty walk can't pass. `app/services` has no subpackages, though, so reverting to `iter_modules` would still pass (finding 5).

**The validation record matches its runs.** Blocks 26–34 were compared with their raw files. Blocks 26, 30, 32, 33 and 34 are verbatim. Every line kept in the trimmed blocks 27, 28, 29 and 31 is verbatim. The counts reconcile: unit 509 (502 + 7), component 112 (102 + 10), 621 in `make check` (617 + 4), integration 43 unchanged. The red runs fail for the stated reasons: `AttributeError` on `.reason`, `TypeError` on the `reason=` keyword, and `500 == 503` for the bare base class. The one inexact spot is block 31's trim note (finding 7). For this review, `make check` was re-run at `ab66db7` in WSL: 621 passed, 43 deselected, 100% coverage, exit 0 (scratchpad `r2/03-make-check.txt`).

### Cross-Cutting Themes

- **`**exc.fields` is spread into `extra` unchecked** (flagged by: correctness, security, code-quality, test-coverage, documentation). All five lenses found the same thing. A reserved `LogRecord` key turns a dependency error into a `500`. `request_id`, `event`, `level`, `logger` and `exception` are silently overwritten. No test or doc sentence pins the key rules. The simplest fix covers all of it: nest the fields under one key (`extra={..., "fields": exc.fields}`; the filter walks nested mappings key by key, so masking and credential redaction still apply), or reject reserved keys in `DependencyError.__init__`. Either way, add one test and a clause in 5.4 (findings 2, 3).

### Tradeoff Analysis

- **Flat log keys vs safe log keys.** Spreading `fields` at the top level keeps `client_id` and `email` queryable as first-class keys, and per-key redaction strategies apply directly. Nesting them under `fields` removes every collision at the cost of one level in queries. Rejecting reserved names in `__init__` keeps the flat shape and fails at the raise site, but it needs the list of names, and `RESERVED_ATTRS` lives in `app.logging.setup`. Stdlib `logging.makeLogRecord({})` keeps `app.services` free of the app's logging module. The reviewers lean towards nesting for simplicity, or validation if flat keys matter for 0040's queries.

### Strengths

- ✅ Both round 1 majors are fixed, and the README, 5.3, 5.4, 1.3, 3.3 and the spikes now agree on every status.
- ✅ `reason` and `fields` are optional keyword arguments, so the existing call shapes are unchanged. `dict(fields or {})` copies the caller's mapping.
- ✅ The handler's own keys come after `**exc.fields`, so a field can't replace `dependency`, `status`, `cause` or `reason`.
- ✅ Field keys get full key-based redaction (credential names, `email` masked, configured strategies), and `reason` is pattern-scrubbed. The test proves both and checks that the body holds none of it.
- ✅ The chained route raises `from` an exception other than the one being handled, which closes round 1's finding 9 for the cause-selection branch.
- ✅ The base-class fallback closes round 1's finding 5, and its red run shows the `500` it replaced.
- ✅ 5.4 now carries the `ConflictError` carve-out, scoped to the reservation, so it doesn't contradict 0032's row for `clients/_create`. It also describes the `__context__` fallback and `null`, and the subclass rule for 0039.
- ✅ The validation record is honest about the two tests that were never red (`walk_packages`, the chained cause) and says why.

### General Findings

- 🔵 **Test Coverage**: The chained-cause test was never seen red (finding 9).
- 🔵 **Documentation**: Round 1's finding 21 is still open (finding 10).

---
*Review generated by /review-pr*

## Inline Comments

### 1. `meta/plans/2026-12-08-0037-domain-errors-as-problem-details.md:145` — The plan was not updated for round 1 and now contradicts the code
**Severity**: major | **Confidence**: high | **Lens**: documentation

`ab66db7` changes no file under `meta/plans`, and the plan has no "review round 1" note. The plans for 0014, 0015, 0026, 0028 and 0036 all have one; 0036's reads "*As changed in review round 1:* ... The sketch below ... predate[s] that. See the validation." This plan's statements are now false against the code:
- Desired End State (line 145) says `app/services/errors.py` has "no imports". It now imports `Mapping` and `Any`.
- The sketch's `DependencyError.__init__(self, dependency)` has no `reason` or `fields`.
- The `ERROR_HANDLERS` sketch has no `DependencyError` entry.
- The handler sketch logs only `dependency`, `status` and `cause`.
- Line 340 describes the test as using `pkgutil.iter_modules`.
- Phase 2 still prescribes the README row that round 1 found wrong ("`503` unavailable, `504` timed out, `502` failed").

0039 and 0041 will read this plan for `DependencyError`'s shape. **Suggestion:** add a short "As changed in review round 1" note near the top. List `reason`/`fields`, the `DependencyError` `503` entry, `walk_packages` and the split README/5.3 rows, and point to the validation's round 1 section. Mark the superseded sketches, as 0036 does.

---

### 2. `app/api/errors.py:95` — `**exc.fields` in `extra`: a reserved key turns the `503` into a `500`; `request_id` and output keys are silently overwritten
**Severity**: minor | **Confidence**: high | **Lens**: correctness, security, code-quality

The handler spreads `exc.fields` into `logger.error(extra=...)` without checking the keys. A probe at `ab66db7` in Docker showed three failure modes:
1. **A `LogRecord` attribute or `message`/`asctime` raises.** `fields={"name": ...}` and `fields={"message": ...}` each gave the generic `500`, an `Unhandled error` line whose traceback chains the `DependencyError` and its cause, and `Request handled` `500`. There was no `Dependency error` line. The same applies to `msg`, `args`, `module`, `filename`, `created`, `process`, `thread`, `levelname`, `taskName` and the rest.
2. **`request_id` is replaced.** `add_request_id` (`app/logging/setup.py:27`) keeps an existing attribute, so `fields={"request_id": "x"}` logged the line under `x` while `Request handled` kept the real ID. That breaks the README's promise that `X-Request-ID` finds the line.
3. **Output keys are replaced.** `fields={"event": "x"}` logged `event: "x"` instead of `Dependency error`. `level`, `logger` and `exception` would be overwritten the same way.

Nothing leaks into the body. Graded minor because no caller passes `fields` yet, and 0040/0041's planned keys are safe. But `name` is a natural key for a client, and the failure appears only in production, as a wrong status. **Suggestion:** nest the fields under one key (`extra={..., "fields": exc.fields}`). Or reject reserved names in `DependencyError.__init__` (against `vars(logging.makeLogRecord({}))`, `message`, `asctime`, `request_id` and the renamed output keys). Add a test either way.

---

### 3. `meta/research/2026-12-01-search-api-architecture.md:935-938` — 5.4 invites arbitrary `fields` keys without saying which names are unsafe
**Severity**: minor | **Confidence**: high | **Lens**: documentation

5.4 calls `fields` "an optional mapping of extra log keys, such as `client_id` or `email`", with no limit on names. The README's "any reason or extra fields the error carries" (line 243) has the same gap. Given finding 2, the first caller has no warning. **Suggestion:** if the code keeps flat keys, add one clause: field names must not be a `LogRecord` attribute, `request_id`, or one of the line's own or output keys (`dependency`, `status`, `cause`, `reason`, `event`, `level`, `logger`, `exception`, `timestamp`). If the fields are nested, say that instead.

---

### 4. `app/api/errors.py:94-100` — No test covers a `fields` key that collides with another key
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

The only tested keys are `client_id` and `email`. Moving `**exc.fields` after the fixed keys would let a caller's `dependency` or `status` win, and no test would fail. Neither the reserved-name `KeyError` nor the `request_id` overwrite is tested. **Suggestion:** a component case with `fields={"dependency": "x", "status": 1}` that asserts the handler's values win. Add a test for whichever fix finding 2 gets.

---

### 5. `tests/unit/test_domain_errors.py:21` — Nothing shows that the no-HTTP test recurses
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

`app/services` has no subpackages, so `walk_packages` yields what `iter_modules` did. A revert would still pass, and the validation record says the change "changes no behaviour". 5.4's "transitively" relies on a function name that no test pins. Low risk while the package is flat. **Suggestion:** parametrise the script on the package and add a case against a test-only package with `sub/leaf.py` importing `starlette`, asserting that `sub.leaf` is found and `http` is non-empty. Or accept the gap.

---

### 6. `meta/research/2026-12-01-search-api-architecture.md:935-938` — `reason` is free text, so it bypasses the key-based redaction that `fields` gets
**Severity**: minor | **Confidence**: medium | **Lens**: security

`reason` is only pattern-scrubbed, and the key `reason` is not in `LOG_REDACT_FIELDS`. 5.4 names "a failed reply check (0041)" as a use. A reason that quotes the model's reply or the document (`f"reply has no full sentence: {text}"`) would log that text in clear. The same text under `fields={"summary": ...}` would be redacted. This extends round 1's known free-text limit (finding 8) to a new channel. **Suggestion:** say in 5.4 that `reason` holds a constant description or the dependency's own error text, never document, summary or client values, which go in `fields` under their redacted names.

---

### 7. `meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md:638-639` — Block 31's trim note understates what it cut
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

The note says the trim removed "the pytest header and the unit files' progress lines other than `test_domain_errors.py`". The block also cuts the component files' progress lines (`test_app.py`, `test_auth.py`, `test_body_limit.py`, `test_errors.py`, `test_health.py`, `test_request_id.py`). Every line kept is verbatim, the cut lines are all passing dots, and `621 passed` reconciles, so nothing is hidden. **Suggestion:** "the pytest header and every file's progress line other than the two `test_domain_errors.py` lines".

---

### 8. `tests/component/test_domain_errors.py:148-164` — The context and chained tests check only the cause
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

Round 1's finding 9 also asked for `assert_problem` in the context test. Neither the context test nor the new chained test checks the response, and neither checks that the logged cause is masked, though both routes carry `jane.doe@neviswealth.com`. The paths share one branch today, so nothing is unguarded yet. A later special case for `__context__` (round 1's finding 4) would have no body or redaction check. **Suggestion:** call `assert_problem(response, *UNAVAILABLE)` in both tests. In the context test, also assert `j***@neviswealth.com` is in the cause and `jane.doe` is not.

---

### 9. General — The chained-cause test was never seen red
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

It passed in the red run because the handler already preferred `__cause__`, and the record says so. Reading the test, it would fail for a handler that reads only `__context__`. **Suggestion (optional):** record a one-off mutation run (`cause = exc.__context__`) as evidence.

---

### 10. `README.md:242` — Round 1's finding 21 ("logged once" doesn't exclude `/health`) is still open
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

`/health` logs a failing dependency at `WARNING` as `Dependency down`. **Suggestion:** "A dependency failure during a request on a business endpoint is logged once...".

---

### 11. `app/api/errors.py:112-115` — The `DependencyUnavailable` and `DependencyError` entries are identical
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

Both are `dependency_error(503, "A dependency is unavailable")`. The MRO lookup would already send `DependencyUnavailable` to the base entry, so the status and detail are written twice and could drift. **Suggestion:** bind the handler once (`unavailable = dependency_error(503, ...)`) and use it for both keys. That keeps the explicit row 5.4 lists.

## Per-Lens Results

### Correctness

**Summary**: Both round 1 majors are fixed. The round 2 code is correct for every caller that exists or is planned: nothing from `reason` or `fields` reaches the body, MRO dispatch is sound, and the recursive test fails on an import error. One minor hazard remains: unchecked `fields` keys can raise inside the handler or overwrite `request_id` and the output keys.

**Strengths**: the split status rows; block 05 named; counts reconcile (509 + 112 = 621); fallback placement and order-independence; fixed keys after the spread; `walk_packages` safety; the chained test closes round 1's finding 9.

**Comments**: finding 2 (minor, merged).

**General Findings**: none.

### Security

**Summary**: `reason` and `fields` never reach the body, and both go through the `RedactionFilter`: field keys get key-based redaction, and `reason` is pattern-scrubbed. Two minor gaps come from the unchecked spread (a reserved key gives a `500`; `request_id` is overridden), and `reason` is a new free-text channel.

**Strengths**: body exclusion tested; key-based redaction of fields (`email` masked, credentials redacted); `reason` scrubbed; fixed keys win; the filter fails safe to `Log record could not be redacted`.

**Comments**: finding 2 (minor, merged; the lens filed the `request_id` overwrite separately), finding 6 (minor).

**General Findings**: none.

### Code Quality

**Summary**: The fixes are small and in keeping with the module. One new fragility: `fields` is an unconstrained mapping spread into `extra`. There is a small redundancy in `ERROR_HANDLERS`.

**Strengths**: optional keyword arguments; a defensive copy of `fields`; fixed keys after the spread; the base fallback with its test; the clean `chained` and `reasoned` routes; the recursive walk with qualified-name assertions.

**Comments**: finding 2 (minor, merged), finding 11 (suggestion).

**General Findings**: none.

### Test Coverage

**Summary**: The round 1 fixes come with tests that would fail if the new behaviour broke. Blocks 26–34 match their raw files, the counts reconcile, and both red runs fail for the stated reasons. Round 1's finding 2 is fixed. The remaining gaps are minor: key collisions are untested, recursion is unproven, some of finding 9's assertions are still missing, and block 31's trim note is incomplete.

**Strengths**: the reasoned test checks the body, the masked `reason` and `email`, the raw `client_id` and the `null` cause; the chained test separates `__cause__` from `__context__`; the `base` case's red run; the unit defaults; the record is honest about tests that were never red.

**Comments**: finding 4 (minor), finding 5 (minor), finding 8 (minor), finding 7 (minor).

**General Findings**: finding 9 (suggestion).

### Documentation

**Summary**: Both round 1 majors are fixed, and the new 5.4 text matches the code. The plan was not updated for round 1 and now contradicts the code. 5.4 invites arbitrary `fields` keys without naming the unsafe ones.

**Strengths**: README, 5.3, 1.3, 3.3 and the spikes agree; the `ConflictError` carve-out is scoped correctly; the cause fallback and the base `503` are described exactly; "transitively" is now true in the code; blocks spot-checked verbatim.

**Comments**: finding 1 (major), finding 3 (minor).

**General Findings**: finding 10 (suggestion).
