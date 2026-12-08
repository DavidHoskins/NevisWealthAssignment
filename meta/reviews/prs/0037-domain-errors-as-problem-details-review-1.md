---
date: "2026-12-08T23:30:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0037-domain-errors-as-problem-details"
pr_number: 0037
pr_title: "Domain Errors as Problem Details"
review_number: 1
verdict: COMMENT
lenses: [security, correctness, test-coverage, code-quality, architecture, documentation, standards]
status: complete
---

## Code Review: 0037 - Domain Errors as Problem Details

**Verdict:** COMMENT (no critical findings; 2 major, 12 minor, 8 suggestions)

The code is small, correct and does what the ticket asks. `app/services/errors.py` has no imports. The status lives only in `ERROR_HANDLERS`. Each handler is keyed on a concrete class, so Starlette's MRO lookup gives a later subclass of one of the three dependency errors its parent's handler. The handlers run in `ExceptionMiddleware`, inside `RequestIdMiddleware`, so the response keeps `X-Request-ID`, the `Dependency error` line keeps `request_id`, and `Request handled` comes after it with the real status. Every acceptance criterion has a test that would fail if it broke, and no test was lost: 604 unit and component tests before, 617 after (+6 unit, +7 component), and 43 integration tests unchanged.

**Can a cause's text reach a body?** No. The three dependency handlers send a fixed detail and read `__cause__`/`__context__` only for the log. `server_error` is unchanged, and the app has no debug mode. A bare `DependencyError` falls through to the generic `500` (finding 5). The only free text a body can hold is a `NotFound`/`Conflict` detail. That text comes from the service, and only a convention in 5.4 keeps it constant (finding 20).

**Is the logged cause redacted?** Yes. `cause` is a string context value, so the handler-level `RedactionFilter` passes it through `scrub`. Emails are masked, URL user info is redacted, and IBAN, card and phone patterns are caught. The component test shows `j***@neviswealth.com` in the log and no `jane.doe`. Hosts are not redacted, by design (6.5). Free text is not scrubbed either: names, OpenSearch `reason` strings, bearer tokens and `?api_key=` values (finding 8, a known limit).

**Does the mapping in 5.4 match spikes 0032 and 0033?** Yes for the rows it states. OpenSearch's `ConnectionError`, `ConnectionTimeout`, `RequestError` (`400` "Model not ready yet") and `TransportError` (`500`, `502`–`504`, `429`) are all `503`, as in 0032's outcomes table. Ollama is `503` unreachable, `504` timeout and `502` for any other error, as in 0033's error table and 3.3. Two gaps remain:
- The text around 5.4 still says otherwise. The README's new row and design 5.3's table read as if any dependency's timeout is `504` and any error is `502` (finding 1).
- 5.4's "every OpenSearch failure" leaves out the reservation's `ConflictError`, which is `409` (finding 6).

**The `S603` per-file ignore is right.** It covers one rule in one file. The only subprocess in that file runs `sys.executable -c` with a module-level constant script and no shell. The project has no `noqa` comments, and CLAUDE.md rule 1 rules them out, so a per-file ignore is the narrowest tool available. A subprocess is needed because the test process already has `fastapi` loaded. The one residual risk is that a later subprocess added to the same file wouldn't be flagged (finding 19).

**The validation record matches its runs, with one false sentence.** Every block was compared by script with the 25 files in `scratchpad/s37/out/`. The untrimmed blocks appear verbatim. Every part of each trimmed block is present, and the trims are marked. The red run fails for the stated reason (`ModuleNotFoundError`), and every other test passes (502 unit, 102 component). The plan's "component 110" is an arithmetic slip, and the record discloses it: 102 + 5 + 1 + 1 is 109. The Recording paragraph says no test run of `make` is shortened by a pipe, but block 05 is `make check 2>&1 | tail -15` (finding 2). For this review, `make check` was re-run at `69c77ff` in WSL: 617 passed, 100% coverage, exit 0.

### Cross-Cutting Themes

- **The `504`/`502` statuses are described as applying to any dependency** (flagged by: documentation, correctness). The new 5.4 paragraph says `DependencyTimeout` and `DependencyFailed` are Ollama's alone. The README's new row and design 5.3's table say otherwise.
- **A dependency error can carry only its cause chain to the log** (flagged by: architecture, correctness). `DependencyError` holds only the dependency's name, and the handler logs only `Type: message` of `__cause__`/`__context__`. 0041 must log Ollama's `error` and has failed reply checks with no library exception. 0040 must log a client ID and a masked email. Neither has a documented way to do that in the one `Dependency error` line (finding 3).
- **How the handler picks the cause** (flagged by: correctness, security, test-coverage, documentation). `exc.__cause__ or exc.__context__` ignores `from None` and stops at a nested domain error (finding 4). No test raises `from` a different exception than the one being handled (finding 9). 5.4 doesn't mention the `__context__` fallback or the `null` case (finding 7).
- **"Every module in `app/services`" holds only for top-level modules** (flagged by: test-coverage, documentation). `pkgutil.iter_modules` is not recursive (finding 11).

### Tradeoff Analysis

- **Richer errors vs a minimal module.** Architecture and correctness would give `DependencyError` an optional `reason` (or keyword context) that the handler logs. That keeps "logged once by its handler" true for 0040 and 0041. The plan kept the classes minimal and left the mapping to the callers. Two other ways out are documenting in 5.4 that a failure with no library exception raises `from` an exception that carries the reason, or listing which service-level ERROR lines are allowed alongside the handler's. Any of the three resolves finding 3. Deciding before 0041 starts avoids a second change to this module.

### Strengths

- ✅ No HTTP knowledge in services. The status is only in `app/api/errors.py`, and a transitive subprocess test enforces this. The test asserts that `errors` and `health` were discovered, so an empty scan can't pass.
- ✅ The handler factories keep `ERROR_HANDLERS` declarative, with one line per error. The MRO lookup means an "outcome unknown" subclass under `DependencyUnavailable` (0032, 0039) needs no new entry.
- ✅ The body never holds the cause. The component test checks that `opensearch`, `9200`, `jane`, `neviswealth`, `ConnectionError` and `refused` are all absent from the response text. It also checks that the logged cause holds the host and the masked email.
- ✅ The component tests compare the whole problem body for all five errors. They require exactly one ERROR line with the matching `request_id` and no `Unhandled error` line. They also check that `Request handled` comes after the error line with status `503`, which proves the handler's position.
- ✅ The status meanings fit RFC 9110: `502` for a bad upstream answer, `504` for an upstream timeout, `503` for an unavailable dependency. The titles come from `HTTPStatus` through `problem_response`.
- ✅ The validation record is honest. It records the unplanned `S603` and the `I001` artifact of the red state, discloses the plan's arithmetic slip, and records the integration run in full.

### General Findings

- 🔵 **Correctness**: A domain error raised after the response has started bypasses the handlers (finding 14).
- 🔵 **Test Coverage**: Subclass dispatch through the MRO is relied on but not tested (finding 22).

---
*Review generated by /review-pr*

## Inline Comments

### 1. `README.md:224` and `meta/research/2026-12-01-search-api-architecture.md:869` — `504`/`502` are presented as applying to any dependency
**Severity**: major | **Confidence**: high | **Lens**: documentation, correctness

The new README row reads "A dependency fails during a request on a business endpoint | `503` unavailable, `504` timed out, `502` failed". Design 5.3's table row (line 869, which predates this ticket) reads "A dependency can't be reached / returns an error / times out | `503` / `502` / `504`". Both say that an OpenSearch timeout is `504` and an OpenSearch error answer is `502`. That contradicts the new 5.4 paragraph ("`DependencyTimeout` and `DependencyFailed` are Ollama's alone"), design 1.3 and spike 0032: every OpenSearch failure, timeouts and `400`/`500` answers included, is `503`. The README is the API consumer's reference, so a client written from it would expect a `504` that never comes. **Suggestion:** split the row by dependency in both places. For example: "OpenSearch fails (unreachable, a timeout or an error) | `503`" and "The summary call (Ollama) is unreachable / times out / fails | `503` / `504` / `502`", each with a generic detail (CLAUDE.md rule 7).

---

### 2. `meta/validations/2026-12-08-0037-domain-errors-as-problem-details.md:22-25` — The record says no `make` test run is piped, but block 05 is
**Severity**: major | **Confidence**: high | **Lens**: test-coverage, documentation

The Recording paragraph says the only `tail` pipes are on "collection counts and the `--continue-on-collection-errors` summaries only; no test run of `make` is shortened by a pipe". The Before block from `$S/out/05-make-check.txt` is `$ make check 2>&1 | tail -15`, and the raw file confirms it. The run passed, and `pipefail` makes its `(exit 0)` trustworthy, so nothing was hidden. But the sentence is false, and the baseline's ruff, format and mypy output isn't in the record. This is the kind of process claim the plan added after 0036 lost a failing run's cause to `tail`. **Suggestion:** name block 05 in the parenthetical as a third piped case (it passed, and its exit is checked with pipefail). The baseline can't be re-run now that the code has changed.

---

### 3. `app/services/errors.py:11-14` — `DependencyError` has nowhere to carry a reason or context for the one log line
**Severity**: minor | **Confidence**: medium | **Lens**: architecture, correctness

`DependencyError` holds only `dependency`, and the handler logs only `dependency`, `status` and `cause`. Here `cause` is `Type: message` of `__cause__`/`__context__`. Design 5.4 now says a dependency error is "raised `from` the library's exception and logged once by its handler". But the next tickets need more:
- 0041 (and 3.3) must log Ollama's `error` for a non-200 answer. httpx's `HTTPStatusError` text doesn't include the body.
- 0041's failed reply checks (empty `response`, `done` not true, a `length` reply with no full sentence) raise no library exception, so `cause` would be `null`.
- 0040 must log the client ID and the masked email on an outcome-unknown save.

To meet their tickets, they will either log a second ERROR line, which breaks "logged once", or raise `from` an invented exception that the design doesn't describe. Graded minor because no code raises these errors yet and a workaround exists. **Suggestion:** decide before 0041. Options: an optional `reason: str | None` (or keyword context) on `DependencyError` that the handler adds to `extra`, where the redaction filter scrubs it; or a sentence in 5.4 saying that a failure with no library exception raises `from` an exception carrying the reason.

---

### 4. `app/api/errors.py:91` — `__cause__ or __context__` ignores `from None` and stops at a nested domain error
**Severity**: minor | **Confidence**: high | **Lens**: correctness, security

`raise DependencyX(...) from None` sets `__suppress_context__` but leaves `__context__` set, so the handler still logs the exception the author chose to hide. This happens even when the point was to keep that exception's text out of the logs. Separately, when a service catches a repository's `DependencyUnavailable` and raises a new dependency error inside the `except` (for example in 0040's compensation path), `cause` becomes `DependencyUnavailable: opensearch` and the real library exception is lost. **Suggestion:** `cause = exc.__cause__ if exc.__cause__ is not None or exc.__suppress_context__ else exc.__context__`, and walk down while the cause is itself a `DependencyError`.

---

### 5. `app/api/errors.py:105-114` — The `DependencyError` base has no entry, so a direct instance or a direct subclass becomes a `500`
**Severity**: minor | **Confidence**: high | **Lens**: correctness

Only the three concrete classes are mapped. A bare `DependencyError(...)`, or a later error that subclasses `DependencyError` directly (say, an "outcome unknown" timeout placed beside `DependencyUnavailable` rather than under it), falls through to `Exception`. The result is a `500`, an `Unhandled error` line with a traceback, and no `Dependency error` line. The inheritance looks as though it guarantees dependency handling, but it doesn't. **Suggestion:** map `DependencyError` to `dependency_error(503, "A dependency is unavailable")` as a fallback, or say in 5.4 that a new dependency error must subclass one of the three concrete classes.

---

### 6. `meta/research/2026-12-01-search-api-architecture.md:931-935` — "Every OpenSearch failure is `DependencyUnavailable`" leaves out the reservation's `409` and the outcome-unknown subclass
**Severity**: minor | **Confidence**: medium | **Lens**: documentation, architecture

3.1, 5.6, row 1 of 0032's outcomes table and the 0039 ticket all say a duplicate reservation's `ConflictError` becomes `Conflict` (`409`). The sentence in 5.4 reads as total, and 5.4 is where 0039 will look up the mapping. The plan's Key Discoveries also name the intended mechanism for a timed-out save, a subclass under `DependencyUnavailable` that keeps the `503`, but 5.4 doesn't record it. Without that subclass, the service would have to inspect `__cause__` for an opensearch-py type to tell a timeout apart. **Suggestion:** "...every other OpenSearch failure ... is `DependencyUnavailable` (1.3, 0032); a duplicate reservation's `ConflictError` is `Conflict` (3.1, 5.6). An error that needs a different path, such as a timed-out write whose outcome is unknown, subclasses one of these classes and keeps its status."

---

### 7. `meta/research/2026-12-01-search-api-architecture.md:928-931` — The description of `cause` leaves out the `__context__` fallback and `null`
**Severity**: minor | **Confidence**: high | **Lens**: documentation

5.4 says `cause` is "`Type: message` of the exception it was raised from". The handler also logs an exception that was being handled when the error was raised (no `from`), and logs `null` when there is none. A component test covers each case. **Suggestion:** "`cause` (`Type: message` of the exception it was raised from, or raised while handling; `null` if none)".

---

### 8. `app/api/errors.py:97` — The logged cause carries library free text that pattern-based redaction doesn't scrub
**Severity**: minor | **Confidence**: medium | **Lens**: security

opensearch-py's `TransportError.__str__` appends `root_cause[0].reason`, which for a parse or mapping failure can quote field values (a name, document text). `scrub` doesn't catch bearer tokens, `?api_key=` values or `password=` in free text either: credential redaction is keyed on field names, and this field is called `cause`. Design 6.5 already accepts unredacted names, so this is a known limit. **Suggestion:** state the limit in 5.4 next to "through redaction". Optionally add a `scrub` pattern for bearer tokens and key or token query parameters.

---

### 9. `tests/component/test_domain_errors.py:131-137` — The `__cause__` branch is never tested on its own
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

Both cause routes raise inside an `except` for the same exception, so `__cause__` and `__context__` are always the same object. A handler that read only `__context__` would pass every test. 0041 is likely to write exactly the case that would show the difference: `raise DependencyFailed(...) from parse_error` inside `except httpx.HTTPStatusError`. The context test also checks only the host, not the body or the masked email. **Suggestion:** add a route that raises `from` an exception other than the one being handled, and assert the logged cause is the `from` one. Call `assert_problem` in the context test too.

---

### 10. `tests/component/test_domain_errors.py:97-101` — "404/409 aren't logged" is checked only at ERROR level
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

The plan says refusals "aren't logged beyond the request line". The test asserts only that there is no ERROR line, so a `logger.warning` or `logger.info` added to `refusal` would pass. **Suggestion:** for the refusal cases, assert that the events are exactly `["Request handled"]`.

---

### 11. `tests/unit/test_domain_errors.py:21-23` — `pkgutil.iter_modules` is not recursive
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage, documentation

If `app/services` gains a subpackage, the test imports only that subpackage's `__init__`. A module inside it that imports FastAPI would go unchecked, while 5.4 (lines 919-922) says the test covers "every module in `app/services`, transitively". The package is flat today, so nothing is missed yet. **Suggestion:** use `pkgutil.walk_packages(app.services.__path__, "app.services.")`, or say "every top-level module" in 5.4.

---

### 12. `meta/research/2026-12-01-search-api-architecture.md:919-922` — The domain errors live in `app/services`, but repositories and the summariser raise them
**Severity**: minor | **Confidence**: high | **Lens**: architecture

0039 has `app/repositories/` raise `DependencyUnavailable`, and 0041 has `app/summarizer/` raise all three dependency errors. In 6.2's diagram, both of those layers sit below services, so they will import from the services package against the drawn direction. The no-HTTP test also guards only `app/services`, not the modules that will raise most of these errors. **Suggestion:** while `app/api` is still the only importer, move the module to a layer-neutral place (`app/errors.py` or `app/domain/errors.py`). Or say in 6.2 that repositories and the summariser may import `app.services.errors` and nothing else from services.

---

### 13. `app/api/errors.py:97` — The `cause` key differs from `/health`'s `reason` for the same value
**Severity**: minor | **Confidence**: medium | **Lens**: standards

`Dependency down` (`app/services/health.py:48`) logs the same `Type: message` value under `reason`. Both lines share the `dependency` key, so a query over dependency failures needs two keys for one field. The ticket fixed the name `cause`, so the split is deliberate. **Suggestion:** use one name (a follow-up can rename one of them), or note the split in 6.5.

---

### 14. General — A domain error raised after the response has started bypasses the handlers
**Severity**: minor | **Confidence**: high | **Lens**: correctness

Starlette checks `response_started` before calling a handler. A domain error from a background task or a streaming body therefore becomes `RuntimeError("Caught handled exception, but response already started.")`, which is logged as `Unhandled error`. An error raised in middleware outside `ExceptionMiddleware` never reaches these handlers either. This isn't reachable today, and no planned route does it. **Suggestion:** optionally say in 5.4 or 6.5 that domain errors are raised before the response starts.

---

### 15. `app/api/errors.py:91-97` — The handler formats the cause itself, which the redaction filter already does
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

`RedactionFilter.walk` (`app/logging/redaction.py:146-147`) already turns a `BaseException` value into `scrub(f"{type(value).__name__}: {value}")` and passes `None` through. `"cause": exc.__cause__ or exc.__context__` would log the same text and remove the conditional. The format is also repeated in `health.py` and `summary_model.py`.

---

### 16. `tests/component/test_domain_errors.py:36-37` — The `unavailable()` helper exists only to get past B904
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

Raising through a helper avoids B904 for a raise without `from`. Without a comment, a maintainer may inline it, hit B904, add `from error`, and quietly turn the context test into a copy of the `caused` test. **Suggestion:** a name that says why it exists, such as `raise_without_from()`.

---

### 17. `app/api/errors.py:82-86` — `refusal` breaks the module's `*_error` naming
**Severity**: suggestion | **Confidence**: medium | **Lens**: standards

The other handlers are `http_error`, `validation_error`, `server_error` and `dependency_error`. "Refusal" appears nowhere else in the code, the design or the README. **Suggestion:** `detail_error(status)` or similar.

---

### 18. `app/api/errors.py:96` — `status` next to `dependency` can be read as the dependency's own status
**Severity**: suggestion | **Confidence**: low | **Lens**: standards

On the log line, `status` holds this API's response status, as it does on `Request handled`. Next to `dependency`, it can be read as Ollama's or OpenSearch's status. **Suggestion:** say in 5.4 or 6.5 that it is the response status.

---

### 19. `pyproject.toml:38` — The `S603` ignore is narrow, but keyed to a file whose name doesn't explain it
**Severity**: suggestion | **Confidence**: medium | **Lens**: standards

The scope is right (see the summary). The subprocess, though, belongs to the layering test, which checks all of `app/services`, not just the domain errors. Any test added to `test_domain_errors.py` later also skips `S603`. **Suggestion:** move the layering test to its own file (for example `tests/unit/test_layering.py`) and key the ignore on that file.

---

### 20. `app/api/errors.py:84` — A `NotFound`/`Conflict` detail goes to the body unchecked
**Severity**: suggestion | **Confidence**: medium | **Lens**: security

5.4 says details are constant strings, but nothing enforces it. `NotFound(f"Client {client_id} not found")` would reflect input, and `Conflict(f"{email} already exists")` would reflect PII. **Suggestion:** closed values (module constants or a `StrEnum`), or an assertion in 0040's and 0043's component tests that every `404`/`409` detail comes from a known set.

---

### 21. `README.md:241-242` — "A dependency failure is logged once" doesn't exclude `/health`
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

`/health` logs a failing dependency at `WARNING` as `Dependency down`. **Suggestion:** scope the sentence as the table row is scoped: "A dependency failure during a request on a business endpoint is logged once...".

---

### 22. General — Subclass dispatch through the MRO is relied on but not tested
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

The plan's handler design depends on it for 0039's subclass. **Suggestion:** one component case with a test-local `class _Sub(DependencyUnavailable)` that asserts the `503` body and one `Dependency error` line.

## Per-Lens Results

### Security

**Summary**: No path lets a cause's text reach a response body. The dependency handlers send fixed details, `server_error` is generic, and there is no debug mode. The logged `cause` is scrubbed by the handler-level `RedactionFilter`, which catches emails, URL user info, IBAN, card and phone patterns, but not free text or bearer tokens. The `S603` per-file ignore is correctly scoped.

**Strengths**: fixed, generic dependency details, with a test that the body omits the host, the email and the exception type; the cause is logged as a string context value and scrubbed; handlers run in `ExceptionMiddleware`, so `X-Request-ID` and `request_id` are kept; `S603` is ignored for one rule in one file, with a constant script and no shell; the transitive no-HTTP test.

**Comments**: finding 8 (minor), finding 4 (suggestion, merged), finding 20 (suggestion).

**General Findings**: answers to the three questions (cause in body: no; logged cause redacted: yes, by pattern; `S603`: right), folded into the summary above.

### Correctness

**Summary**: The handlers are correct in the normal path: MRO dispatch, a single log line with `request_id` before `Request handled`, and no cause text in the body. The problems are in the contract around them: the README's `504` row, no way to log a reason, `from None` ignored, and an unmapped base class.

**Strengths**: concrete-class keys and MRO lookup; the handlers run inside `RequestIdMiddleware`; fixed details; the status kept out of services.

**Comments**: finding 1 (major, merged), finding 3 (graded minor here; the lens said major), finding 4 (minor), finding 5 (minor).

**General Findings**: finding 14 (minor).

### Test Coverage

**Summary**: The tests were written first and are strong. Every acceptance criterion has a test that would fail if it broke, the no-HTTP test is sound and transitive, and no test was lost (604 → 617). The validation record matches its raw files, but one of its claims is false. A few mutations would survive.

**Strengths**: whole-body comparisons; `[error] = errors` catches a duplicate line; strict cause and redaction checks with the real JSON handler; a fresh interpreter for the no-HTTP test, with a non-empty discovery check; `request_id` and log-order checks; the counts reconcile.

**Comments**: finding 2 (major), finding 9 (minor), finding 10 (minor), finding 11 (minor).

**General Findings**: finding 22 (suggestion).

### Code Quality

**Summary**: A small, well-shaped change: import-free errors, two short factories and one entry per error. Only optional refinements remain.

**Strengths**: no HTTP in services; declarative `ERROR_HANDLERS`; the `Handler` alias; clear error categories, with the `__context__` fallback; the `S603` per-file ignore is the narrowest option under rule 1.

**Comments**: finding 15 (suggestion), finding 16 (suggestion).

**General Findings**: none.

### Architecture

**Summary**: HTTP knowledge is in the right place, and the 5.4 mapping matches spikes 0032 and 0033. The main weakness is `DependencyError`'s shape. Smaller points are the package that holds the errors and the gaps in 5.4's mapping sentence.

**Strengths**: `api → services` direction with no cycle; open/closed through MRO lookup; position inside `RequestIdMiddleware`, pinned by a test; the transitive guard; the mapping agrees with both spikes; cause text kept at the boundary.

**Comments**: finding 3 (graded minor here; the lens said major), finding 12 (minor), finding 6 (minor, merged).

**General Findings**: none.

### Documentation

**Summary**: 5.4 matches the code exactly, and the 1.3, 6.1, 6.2 and 6.5 edits are accurate. The README row and the 5.3 table contradict 5.4. 5.4 needs a carve-out for the reservation's `ConflictError`. The validation record's opening contradicts its block 05.

**Strengths**: 5.4 matches the classes, statuses, details, event and keys; the Ollama and OpenSearch mappings agree with 3.3 and the spikes; the 6.5 sentence is right (no `exc_info`); the README log sentence matches the emitted keys; the validation's blocks match its files; the `/docs` sentence is still accurate.

**Comments**: finding 2 (major, merged), finding 1 (major, merged), finding 6 (minor), finding 7 (minor), finding 11 (suggestion, merged), finding 21 (suggestion).

**General Findings**: the 5.3 table contradicts 5.4 (major), merged into finding 1.

### Standards

**Summary**: The new problem responses follow RFC 9457 and RFC 9110 in titles and status meanings. The remaining points are small naming issues.

**Strengths**: a single body builder with titles from `HTTPStatus`; status meanings fit RFC 9110; generic 5xx details; event naming follows the existing sentence case, and `dependency` matches `/health`; the module sits where 6.1 puts it; `per-file-ignores` is used rather than `noqa`.

**Comments**: finding 13 (minor), finding 18 (suggestion), finding 17 (suggestion), finding 19 (suggestion).

**General Findings**: none.
