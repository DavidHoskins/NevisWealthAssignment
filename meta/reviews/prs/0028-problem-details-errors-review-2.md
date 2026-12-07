---
date: "2026-12-07T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0028-problem-details-errors"
pr_number: 0028
pr_title: "Problem Details Errors"
review_number: 2
verdict: COMMENT
lenses: [correctness, documentation, test-coverage, code-quality, architecture]
status: complete
---

## Code Review: 0028 - Problem Details Errors (round 2)

**Verdict:** COMMENT (no critical findings; 1 major, 5 minor, 9 suggestions)

Round 1's fixes are in and correct. Design 5.3 now describes FastAPI's malformed-JSON `422` correctly. The README lead-in, the `415` precedence and media-type note, the `Unhandled error` wording and the `/docs` sentence match `app/api/errors.py` and `app/api/middleware.py`. Design 6.5, design 7.2, ADR-0001 and the plan's `test_request_id.py` note are fixed. `test_an_unhandled_error_still_gets_the_id_and_a_request_line` now uses the shared `client` fixture, whose `ASGITransport` keeps `raise_app_exceptions=True`, so a regression to propagating would fail it. `make check` passes on this branch: lint, format, mypy, 474 tests and 100% coverage. The production code hasn't changed since round 1. The one major finding is that the plan still repeats round 1's false claim in two places, although its own Key Discoveries contradict it. The rest are latent edge cases and small gaps in the tests and docs.

The branch is based on `base/after-0026`; only this ticket's change was reviewed. Round 1's accepted minors and suggestions aren't repeated unless there was something new. Security, standards and compatibility weren't run again: their round 1 findings were accepted, and the code they reviewed hasn't changed. Usability, performance, database, portability and safety were skipped for the same reasons as in round 1.

### Round 1 follow-up

- 🟡 Major (design 5.3, malformed JSON echoed in `input`): **resolved** in the design. The plan still has the claim; see the major finding below.
- 🔵 `README.md:191` `/docs` coverage: **resolved**.
- 🔵 `README.md:187-189` "a `500` is logged": **resolved** ("An unexpected error is logged once").
- 🔵 Plan says `test_request_id.py` is otherwise unchanged: **resolved** for `request_lines`. The acceptance-criteria table still calls the round 1 test change "(unchanged)" (new minor).
- 🔵 `errors.py:95` `415` wording: **resolved by documenting it**. The README and design 5.3 now say the detail names only `application/json`.
- 🔵 README table lead-in and precedence, design 6.5, ADR-0001 and 7.2 `415` wording: **resolved**.
- 🔵 Stale `raise_app_exceptions=False` in `test_request_id.py`: **resolved** and verified.
- Not changed, as accepted: the helper edge cases (`errors.py:48`), `msg` passthrough, the JSON-only `415` rule, the separate 422 schema and body sources, the middleware's role in 500 logging, the `Lines` import from conftest, `is_json` prefix mutation, and the second `/openapi.json` fetch.

### Cross-Cutting Themes

- **Design 5.3 and the plan disagree about what FastAPI echoes** (flagged by: documentation, correctness). The design is right now. The plan's Current State Analysis and Phase 2 item 5 still say malformed JSON echoes the body. The corrected design sentence also leaves out the empty-body case (`missing`, nothing echoed).
- **The handlers assume FastAPI's own error shapes** (flagged by: correctness, code-quality). `json_invalid` from a `Json[...]` field would be read as a malformed body, and a hand-built `RequestValidationError` without `type` would become a `500`. Neither is reachable today.

### Tradeoff Analysis

- None new. Round 1's security-vs-simplicity and harden-now-vs-later tradeoffs still apply.

### Strengths

- ✅ Every round 1 documentation fix matches the code it describes.
- ✅ The shared `client` fixture keeps `raise_app_exceptions=True`, and `RequestIdMiddleware` wraps `ServerErrorMiddleware`. Both 500 component tests would fail if the `except` branch or the `status is None` guard were removed.
- ✅ Narrowing `request_lines` to `Request handled` is needed. A 500 now writes two middleware lines, and the `[handled] = ...` unpack would break otherwise.
- ✅ `finally` still logs `Request handled` and resets `REQUEST_ID` on all three paths: success, logged and swallowed, and re-raised. `BaseException` (cancellation) isn't caught.
- ✅ `assert_problem` compares whole bodies, and the precedence cases (415 over 400, empty body, query-only 422) catch the likely mutations.
- ✅ All error formatting stays in `app/api/errors.py`, and `app/main.py` only wires it up. `ERROR_HANDLERS` goes through the constructor, so later routers get it without wiring each route.
- ✅ The validation record has a "Review round 1 fixes" section with a re-run.

### General Findings

- 🔵 **Test Coverage** (minor, carried over): no test for a non-string `HTTPException` detail. Add one when 0029 or step 3 first raises a structured detail, or state in design 5.4 that details are strings.
- 🔵 **Architecture** (suggestion): later routes have no shared way to document their own problem responses (`401`, `404`, `409`, `502`-`504`, `/health` `503`). FastAPI's default for `responses=` is `application/json`. Expose `documented` or a small `PROBLEM_RESPONSES` map before step 3.

---
*Review generated by /review-pr*

## Inline Comments

### `meta/plans/2026-12-07-0028-problem-details-errors.md:67-68` — Plan still says FastAPI echoes the body in `input` for malformed JSON
**Severity**: major | **Confidence**: high | **Lens**: documentation

🟡 **Documentation**

Current State Analysis says: "A body error is always a `422` that echoes the submitted value in `input`, a malformed or non-JSON body included." Phase 2 item 5 (lines 655-657) says the same: "FastAPI 0.165 itself returns `422` with the body echoed in `input` for both `400` cases and `415`." That is the claim round 1 rated major. It was fixed in design 5.3 but not here. The plan's own Key Discoveries (lines 99-106) contradict it: malformed JSON is `json_invalid`, an empty body is `missing`, and the second `400` case is FastAPI's `HTTPException(400)` for body read errors, not a `422`.

**Suggestion**: At line 67: "A non-JSON body is a `422` that echoes the raw body in `input`; malformed JSON is a `422` `json_invalid` that echoes nothing." At lines 655-657, use the wording design 5.3 now has.

---

### `meta/plans/2026-12-07-0028-problem-details-errors.md:803` — Acceptance-criteria table calls a test unchanged that round 1 changed
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**

`test_request_id.py::test_an_unhandled_error_still_gets_the_id_and_a_request_line` is listed as "(unchanged)". Round 1 moved it to the shared `client` fixture.

**Suggestion**: Drop "(unchanged)". Point the note at line 420 to the validation record's "Review round 1 fixes" section as well.

---

### `README.md:179` — The 422 row covers only body validation
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

🔵 **Documentation**

"Valid JSON that fails validation" leaves out query and path parameter errors. These also give a problem+json `422`, and never a `415`, even with no `Content-Type`. That matters once `/search?q=` arrives.

**Suggestion**: "Valid JSON, or a query or path parameter, that fails validation".

---

### `app/api/errors.py:57-58` — The 400 check matches any `json_invalid` error, not only FastAPI's body decode failure
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

🔵 **Correctness**

pydantic also raises `json_invalid` for a `Json[...]` field whose string isn't valid JSON. That request would get `400 The request body is not valid JSON`, without the `errors` array, even though its body parsed. No route uses `Json[...]` today or in the plan.

**Suggestion**: Narrow the check to FastAPI's decode error, `loc == ("body", <int>)`, or record that `Json[...]` fields aren't used.

---

### `app/api/errors.py:85-89` — The OpenAPI rewrite deletes `HTTPValidationError` but only rewrites `paths`
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

🔵 **Architecture**

FastAPI also writes `422` references to `HTTPValidationError` into `webhooks` and route `callbacks`. Those references would point at a component that no longer exists, and `/openapi.json` would become invalid without any test noticing. Neither feature is used or planned.

**Suggestion**: Rewrite `webhooks` too, or pop the components only when nothing refers to them.

---

### `app/api/middleware.py:43-46` — The outermost middleware is now where exceptions stop
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

🔵 **Architecture**

Exceptions raised after a response has started, including failures in streams and `BackgroundTasks`, stop at `RequestIdMiddleware`. An APM or error-reporting ASGI wrapper added later around the app would never see them.

**Suggestion**: One line in design 6.5: `RequestIdMiddleware` must stay the outermost layer, and error reporting hooks in there or in `server_error`.

---

### `meta/research/2026-12-01-search-api-architecture.md:766-768` — Corrected 5.3 sentence leaves out the empty-body case
**Severity**: suggestion | **Confidence**: medium | **Lens**: correctness, documentation

🔵 **Correctness / Documentation**

With an empty body and no `Content-Type` (mapped to `415`), FastAPI reports `missing` at `["body"]` and echoes nothing. The mapping is right; only the description is incomplete.

**Suggestion**: Add "(or `missing`, for an empty body)".

---

### `app/api/errors.py:40-44` — `is_json` accepts a media type with two slashes that FastAPI won't parse
**Severity**: suggestion | **Confidence**: low | **Lens**: correctness

🔵 **Correctness**

`application/a/b+json` passes `is_json`, but `email.message.Message` reads it as `text/plain`, so FastAPI doesn't parse it and the client gets `422` instead of `415`. No real client sends that header.

**Suggestion**: Require exactly one `/`, or reuse FastAPI's rule.

---

### `app/api/errors.py:53-62` — A hand-built `RequestValidationError` without `type` becomes a `500`
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

🔵 **Code Quality**

`error["type"]` raises `KeyError` for an error dict that application code builds without `type`.

**Suggestion**: Use `error.get("type")`, or state in design 5.4 that validation failures come from pydantic validators or `HTTPException(422)`.

---

### `app/api/errors.py:13` — Titles depend on the interpreter's `HTTPStatus` phrases
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

🔵 **Code Quality**

Python 3.13 renames several phrases to follow RFC 9110 (`413`, `416`, `422`). A base-image upgrade would change `title` without a code change. The project is on 3.12, and only the statuses in the tests are pinned.

**Suggestion**: Accept it and note it in design 5.4, or list the titles for the statuses the API returns.

---

### `app/api/errors.py:36` — Extensions can overwrite `type` and `title`
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

🔵 **Code Quality**

`model_dump() | extensions` gives a stray `type=` or `title=` extension precedence over the core members.

**Suggestion**: Merge as `extensions | core`, or reject keys that clash with `Problem.model_fields`.

---

### `tests/component/test_request_id.py:45-50` — `request_lines` no longer catches stray middleware lines
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

🔵 **Test Coverage**

Because the filter now keeps only `Request handled`, the 200, 404 and 405 tests no longer fail if the middleware writes an extra line, such as `Unhandled error` for a handled `HTTPException`.

**Suggestion**: In `test_error_responses_carry_the_id`, assert that every middleware line is `Request handled`. Or accept it as it is.

---

### `tests/component/test_errors.py:205-207` — No check that a route without input has no documented 422
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

🔵 **Test Coverage**

If `document_problems` dropped its `"422" in responses` guard, `/test/raise` would gain a false `422` and every test would still pass.

**Suggestion**: `assert "422" not in document["paths"]["/test/raise"]["get"]["responses"]`.

---

### `tests/unit/test_errors.py:38-49` — `is_json` prefix mutation still survives (carried over)
**Severity**: suggestion | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

This is round 1's suggestion, still open. **Suggestion**: add `("text/vnd.foo+json", False)`.

---

### `tests/component/test_errors.py:223` — The second `/openapi.json` fetch can't detect a missing cache guard (carried over)
**Severity**: suggestion | **Confidence**: low | **Lens**: test-coverage

🔵 **Test Coverage**

This is round 1's suggestion, still open. **Suggestion**: drop the line, or assert `app.openapi() is app.openapi()`.

## Per-Lens Results

### Correctness

**Summary**: Round 1's fixes are correct, and the core logic is still sound: the order 415, then 400, then 422; re-raising only when nothing was sent; and `finally` resetting the context on every path. Nothing new at major. New: `json_invalid` from a `Json[...]` field, the empty-body gap in the 5.3 sentence, and the `is_json` two-slash case.

**Comments**: `app/api/errors.py:57-58` (minor), `meta/research/...:766-768` (suggestion; merged with documentation), `app/api/errors.py:40-44` (suggestion).

### Documentation

**Summary**: All round 1 documentation fixes are in and accurate. The plan still repeats the round 1 false claim in two places, and its acceptance-criteria table calls a changed test unchanged. The README's 422 row covers only body errors.

**Comments**: `meta/plans/...:67-68` (major), `meta/plans/...:803` (minor), `README.md:179` (minor), `meta/research/...:766-768` (suggestion).

### Test Coverage

**Summary**: The round 1 test fix holds: the shared client would fail on propagation. Every acceptance criterion still has a component test with exact assertions. The round 1 suggestions not taken are still only suggestions.

**Comments**: `tests/component/test_request_id.py:45-50`, `tests/component/test_errors.py:205-207`, `tests/unit/test_errors.py:38-49`, `tests/component/test_errors.py:223` (all suggestions).

**General Findings**: non-string `HTTPException` detail still untested (minor, carried over).

### Code Quality

**Summary**: The code is small and unchanged since round 1. New: shape assumptions in `validation_error`, titles that depend on the runtime, and extensions overriding core members, all latent.

**Comments**: `app/api/errors.py:53-62`, `app/api/errors.py:13`, `app/api/errors.py:36` (all suggestions).

### Architecture

**Summary**: The structure is sound and dependencies point the right way. New latent risks: dangling references outside `paths`, and the outermost middleware being where exceptions stop.

**Comments**: `app/api/errors.py:85-89` (minor), `app/api/middleware.py:43-46` (minor).

**General Findings**: a shared way for later routes to document their problem responses (suggestion).
