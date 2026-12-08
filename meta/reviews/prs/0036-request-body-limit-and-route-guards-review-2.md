---
date: "2026-12-08T23:30:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0036-request-body-limit-and-route-guards"
pr_number: 0036
pr_title: "Request Body Limit and Route Guards"
review_number: 2
verdict: COMMENT
lenses: [security, correctness, test-coverage, documentation]
status: complete
---

## Code Review: 0036 - Request Body Limit and Route Guards (round 2)

**Verdict:** COMMENT (no critical or major findings; 4 minor, 4 suggestions)

**Both round 1 majors are resolved.**
- Finding 1: design 5.3 now says "For the table's `400` and `415` rows". That matches the table, where `413` is the second row.
- Finding 2: design 8.4 and the README now say the allowlist test covers operations in the OpenAPI document other than `GET /health`. Both list what it doesn't check: `include_in_schema=False`, `app.add_route`, `app.mount` and websockets. This matches `test_every_operation_but_the_open_ones_needs_the_api_key`, which reads only `/openapi.json`.

Minors 3, 4, 8, 9, 10 and 11 are also fixed correctly. Findings 6, 7 and 12–21 were left on purpose, and nothing in this round changes them.

**The `Content-Length` change is correct and safe.** `ContentLengthLimitMiddleware` now runs `.lstrip("0")` on the header. It then refuses a value when `isascii() and isdigit() and (len(length) > len(str(max_bytes)) or int(length) > max_bytes)`. Security and correctness traced every case independently, and this review checked the library behaviour in the container (Python 3.12, Starlette 1.10):
- **`"0"`, `"000"`, `""`** all strip to `""`. `isdigit()` is False, so the request passes through, which is right: `max_bytes` is a `PositiveInt`, so zero is never over it. A missing header behaves as before.
- **Leading zeros.** Once the zeros are stripped, the digit count matches the numeric value. `0…0` + `300000` is still refused (6 digits, over 262144), and `0…0` + `10` passes at limit 10.
- **Longer than the limit's digit count.** A stripped string with d digits is at least 10^(d-1), so it is always over a limit with fewer digits. `int()` only ever sees at most `len(str(max_bytes))` digits (7 at the default), so Python's 4300-digit `ValueError` can no longer escape outside `ServerErrorMiddleware`.
- **The two layers.** `int("0"*5000 + "10")` does raise: leading zeros count toward the 4300-digit limit. Starlette's `_get_content_length` catches that `ValueError`, returns `None` and counts the stream. So a zero-padded value at or under the limit gets the same answer from both layers, and a padded value over the limit is refused by ours first. No value now gets past both layers or raises.
- **Each new test pins its own part of the fix.** Without the digit-count shortcut, the 5000-ones test raises `ValueError` (file 63). Without `lstrip`, the `0…010` test gets `413`. Changing `>` to `>=` also breaks the leading-zeros test.

**The validation record matches its runs.** Every new block (files 63–70, 72, 73, 75) was compared with its raw file in `scratchpad/s36/out/` by script, and each appears in the record contiguously and verbatim. File 74 is labelled *trimmed* and shows the file's first and last lines exactly. File 71 exists but isn't mentioned (finding 2). The counts add up:
- unit 502 + component 102 = 604 passed, and 604 + 43 = 647 collected;
- against `base/after-0028` (483/84/43), unit gained 19 and component 18;
- no test was lost.

**Integration runs for this review.** File 70's failure had no recorded cause, so `make test-integration` was run twice more at `5fc2919`, with the full output saved:

- `scratchpad/r2/integ-run-1.txt`: 43 passed, 604 deselected in 82.27s (exit 0).
- `scratchpad/r2/integ-run-2.txt`: 43 passed, 604 deselected in 81.99s (exit 0).

That makes four passes in a row since file 70, so no flaky test could be named. The raw file timestamps give one clue. File 70 took about 117 s (05:29:17 to 05:31:14), about as long as the passing file 73 (about 120 s). So the stack most likely came up and pytest ran to the end with a failing test, rather than failing at `up --wait`. The test that failed cannot be recovered.

### Cross-Cutting Themes

- **Zero-padded values over the limit have no test** (flagged by: security, test-coverage). The code refuses them correctly today, but only the at-limit padded case is pinned (finding 1).
- **File 70's integration failure** (flagged by: test-coverage, and this review's reruns). See above and finding 3.

### Tradeoff Analysis

None. The lenses agree.

### Strengths

- ✅ The guard short-circuits in a safe order: `isascii`, then `isdigit`, then the digit count, then `int()`. No header value can raise in the outermost layer.
- ✅ The fix was test-first, with two recorded red runs (63, 64) before any production change. The second run added a test for the false positive that the digit count alone would cause.
- ✅ The round 1 doc fixes use the same scope wording in design 8.4 and the README, and 5.3's row reference is now correct.
- ✅ The record is open about file 70's uncaptured failure and doesn't claim a cause it doesn't have.
- ✅ No user-facing document describes how `Content-Length` is parsed, so the parsing change leaves the README and design correct.

### General Findings

- 🔵 **Test Coverage**: file 70's integration failure was never identified (finding 3).
- 🔵 **Documentation**: the README's `title` is "the status phrase", without 5.4's new status-line note (finding 4).

---
*Review generated by /review-pr*

## Inline Comments

### 1. `tests/unit/test_middleware.py:196-211` — The leading-zero cases cover only a value at the limit
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage, security

The only padded case is 5000 zeros then `10` at limit 10, which passes. No test covers:
- zeros in front of a value over the limit (`0…011`, `011`), which is the value an attacker would try in order to make the layers disagree;
- a header of `"0"` or `"000"`, which strips to `""` and is right today only because `""` isn't a digit string.

A change that strips too much would survive: `.strip("0")` turns `0…010` into `"1"`, and the test still passes, but `0…020` would then go through as `"2"`. **Suggestion:** parametrise the test. `0…010`, `0`, `000` and `010` reach the app; `0…020` and `011` get `413`, and the app never runs.

### 2. `meta/validations/2026-12-08-0036-request-body-limit-and-route-guards.md:960-962` — Raw file 71 is skipped without a word
**Severity**: minor | **Confidence**: high | **Lens**: documentation

The round 1 section goes from file 70 to file 72. `71-r1-git-status.txt` exists and has the same content as file 75, but it is neither pasted nor mentioned. For files 19–24 the record said explicitly which files were summarised rather than pasted. This is an omission, not a mismatch: no pasted block differs from its file. **Suggestion:** one line, for example "`71-r1-git-status.txt` is an earlier status check, identical to file 75, and isn't pasted."

### 3. `meta/validations/2026-12-08-0036-request-body-limit-and-route-guards.md` (file 70 block) — An integration failure was accepted without its cause
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

File 70 failed, and its `tail -4` hid which test failed. The record says so honestly and shows two passing reruns. Two more full runs for this review both passed 43/43 (`scratchpad/r2/integ-run-1.txt`, `integ-run-2.txt`). That makes four passes in a row, so no flaky test can be named. File 70 took about 117 s, close to a passing run, which points to a test failure rather than a stack start-up failure. **Suggestion:** record integration runs in full, or with `grep -vE` as in file 73, never with `tail`. Then if the failure comes back, the test is named. No ticket is needed until it does.

### 4. `README.md:203` — `title` is "the status phrase", but the status line shows a different phrase for `413`
**Severity**: minor | **Confidence**: high | **Lens**: documentation

Finding 10 was fixed only in design 5.4. On an oversized body, a README reader sees `HTTP/1.1 413 Request Entity Too Large` on the status line and `"title": "Content Too Large"` in the body (validation file 43). The README calls both "the status phrase". **Suggestion:** "`title` (the RFC 9110 status phrase; for `413` uvicorn's status line shows `Request Entity Too Large`)".

### 5. `app/api/middleware.py:30-35` — No unit test for an over-limit value behind padding
**Severity**: suggestion | **Confidence**: low | **Lens**: security

This is the security view of finding 1. `b"0" * 5000 + b"11"` at limit 10 is refused today: it strips to `11` and is compared with `int()`. Nothing pins it. **Suggestion:** fold it into finding 1's parametrised test.

### 6. `tests/unit/test_middleware.py:192-193` — The too-long test checks the status but not the problem body
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

Only `ran == []` and status `413` are asserted. Both paths call the same `problem_response(413, TITLES[413])`, so the risk is low. **Suggestion:** optionally assert the `application/problem+json` content type and the `title`.

### 7. `meta/plans/2026-12-08-0036-request-body-limit-and-route-guards.md:183-188` — The plan still describes the check before round 1
**Severity**: suggestion | **Confidence**: high | **Lens**: documentation

Key Discoveries and the sketch at line 302 show `isascii() and isdigit() and int(length) > max_bytes`. Desired End State gives `test_middleware.py (6)` and unit 500. Plans are historical and sketches may change, so this isn't a factual error in a living document. **Suggestion:** an "As changed in review round 1" note like the one added for finding 9.

### 8. `meta/validations/2026-12-08-0036-request-body-limit-and-route-guards.md` (Red run) — The red runs don't show why the leading-zeros test is needed
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

Both new tests failed with the same `int()` `ValueError`. That proves both are red without the fix. It doesn't show that the second test catches a digit count without `lstrip`, where it gets `413`. **Suggestion:** optionally add one sentence saying so.

## Per-Lens Results

### Security

**Summary**: The fix closes round 1's finding 5 and opens no new gap. No `Content-Length` value can now raise in the outermost layer or get past both layers. Design 8.4 and the README now scope the allowlist guarantee to the OpenAPI document.

**Comments**: finding 5.

### Correctness

**Summary**: Correct for every input traced: empty, `"0"`, `"000"`, padded values at, under and over the limit, values longer than the limit's digit count, and the exact digit-count boundary. Each new test fails if its own part of the change is removed. The layers disagree on no new value in a way that changes the response. No findings.

**Comments**: none.

### Test Coverage

**Summary**: Each part of the new condition is pinned by mutation, the tests were red first, and the counts reconcile with no test lost. The gaps are padded values over the limit and `"0"`, the unit-level 413 body, and file 70's unidentified failure.

**Comments**: findings 1, 3, 6 and 8.

### Documentation

**Summary**: All of round 1's documentation fixes are in place and correct. The validation's round 1 section is consistent: section numbers 5.3, 5.4, 6.7 and 8.4 are right, and so are the arithmetic and the finding mapping. Remaining: the silent gap at file 71, the README's `title` wording, and the plan's stale sketch.

**Comments**: findings 2, 4 and 7.
