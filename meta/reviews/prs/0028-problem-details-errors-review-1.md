---
date: "2026-12-07T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0028-problem-details-errors"
pr_number: 0028
pr_title: "Problem Details Errors"
review_number: 1
verdict: COMMENT
lenses: [architecture, code-quality, test-coverage, correctness, security, standards, documentation, compatibility]
status: complete
---

## Code Review: 0028 - Problem Details Errors (round 1)

**Verdict:** COMMENT (no critical findings; 1 major, 10 minor, 12 suggestions)

The change is small and well placed. One module, `app/api/errors.py`, holds the problem+json helper, three handlers passed to the `FastAPI` constructor, and the OpenAPI rewrite. The middleware gains a four-line guard that logs an unhandled exception with the request ID once the `500` has gone out. `is_json` matches FastAPI's own JSON rule, so `415` is never returned for a body FastAPI parsed. The order 415, then 400, then 422 is sound. Every acceptance criterion has a component test. `make check` passes on this branch: lint, format, mypy, 474 tests and 100% coverage. The one major finding is a sentence in design 5.3 that misstates FastAPI's malformed-JSON response; a probe in the tools container shows `input: {}`. The rest are latent edge cases in the shared helper, README wording and test hygiene.

The branch is based on `base/after-0026`; only this ticket's change was reviewed. Usability, performance, database, portability and safety were skipped: there is no CLI, configuration, data, deployment or hot-path change, and the handlers do constant work.

### Cross-Cutting Themes

- **`http_error` and `problem_response` assume a string detail and a standard status with a body** (flagged by: correctness, compatibility, standards, test-coverage). A dict detail becomes a Python repr, `204`/`304` get a body, and an unregistered code raises `ValueError` and turns into a `500`. No route reaches these today, but 0029 and step 3 build on the helper.
- **The 422 schema and the 422 body have separate sources** (flagged by: architecture, code-quality). `FieldError` and `ValidationProblem` only feed OpenAPI; the handler builds plain dicts.
- **The 415 rule assumes every body is JSON** (flagged by: code-quality, architecture). Both `validation_error` and `document_problems` rely on it. True for the planned API; a future form or upload route would break it without warning.
- **`msg` is passed through as is** (flagged by: security, correctness). Probed: the email-validator messages for common failures name the character class (`SPACE`, `NO-BREAK SPACE`), not the value. The IDNA message quotes a decoded codepoint. No value was echoed in the cases tried.
- **`Lines` is imported from `conftest.py`** (flagged by: standards, code-quality). The suite otherwise shares helpers through plain modules (`tests/unit/fakes.py`).
- **Design 5.3's claim about FastAPI's malformed-JSON body** (flagged by: correctness, documentation). Confirmed wrong; see the major finding.

### Tradeoff Analysis

- **Security vs simplicity on `msg`**: replacing messages with fixed per-type text would guarantee no fragment is echoed, but would make 422s less useful and add a mapping to maintain. The probe found no echo. Recommendation: leave the code; keep the plan's note that step 3's `ValueError` texts must not hold values.
- **Hardening the helper now vs later**: guarding non-string details, `204`/`304` and unknown codes costs a few lines, but no current route needs it. Recommendation: either add the guards now or note "details are strings, statuses are standard" in design 5.4 for later tickets.

### Strengths

- ✅ One helper, `problem_response`, builds every body; `headers` and `**extensions` let 0029's `401` and step 3's `409`/`502`-`504` and `/health` `503` reuse it.
- ✅ Handlers go through the `exception_handlers` constructor argument, so later routers get them without per-route wiring, and they type-check strictly.
- ✅ `is_json` mirrors FastAPI 0.165's parse rule; `415` and `400` can't both apply to one request, and `test_json_media_types_are_accepted` pins it.
- ✅ The 422 items are built from `loc` and `msg` only, so pydantic's `input` and `ctx` can't leak by construction. The 500 detail is fixed.
- ✅ The middleware logs the `500` where `REQUEST_ID` is still set, through 0026's redaction, and stops uvicorn's null-ID line. An exception before any response still propagates; `finally` still logs `Request handled` and resets the context.
- ✅ `assert_problem` compares whole bodies, so every error test also checks nothing extra leaks. Precedence cases (415 over 400, empty body, query-only 422) and adversarial PII cases are covered. The 500 test uses the default client, so a regression to propagating would fail it.
- ✅ The OpenAPI document now matches the runtime: problem+json content, `Problem`/`ValidationProblem`, FastAPI's `HTTPValidationError` removed, rewritten once on the cached schema.
- ✅ The 422 title is RFC 9110's `Unprocessable Content`; `Allow` and future `WWW-Authenticate` pass through.
- ✅ The validation record shows the red run and writes up its deviations.

### General Findings

- 🔵 **Architecture** (suggestion): decide before step 3 how services signal `502`/`503`/`504`. Domain exceptions registered in `ERROR_HANDLERS` would keep services free of `HTTPException`. A sentence in design 5.4 would record it.
- 🔵 **Test Coverage** (suggestion): `test_request_id.py::test_an_unhandled_error_still_gets_the_id_and_a_request_line` still uses `ASGITransport(raise_app_exceptions=False)`. Since 0028 nothing propagates, so the option is stale and hides a regression. Switch to the shared `client` fixture.
- 🔵 **Documentation** (suggestion): ADR-0001's "Later changes" and design 7.2 describe `415` only as "a non-JSON `Content-Type`". Add "(or missing)" or point to 5.3.
- 🔵 **Compatibility** (suggestion): the error contract changes in breaking ways (body shape, 422 to 400/415, OpenAPI components). Fine pre-release and documented; once routes are public, record how future changes to it are versioned.

---
*Review generated by /review-pr*

## Inline Comments

### `meta/research/2026-12-01-search-api-architecture.md:766-769` — FastAPI does not echo the body for malformed JSON
**Severity**: major | **Confidence**: high | **Lens**: correctness, documentation

🟡 **Correctness / Documentation**

The new paragraph says FastAPI 0.165 returns `422` "with the body echoed in `input`, for malformed JSON and for a body that isn't JSON". A probe in the tools container, with FastAPI's default handlers, gives for malformed JSON:

```json
{"detail":[{"type":"json_invalid","loc":["body",27],"msg":"JSON decode error","input":{},"ctx":{"error":"Expecting property name enclosed in double quotes"}}]}
```

`input` is `{}`; the body is not echoed. Only the non-JSON content-type case echoes the raw body. The plan's Key Discoveries record it that way too. The behaviour implemented is unaffected; the design's rationale is wrong.

**Suggestion**: "FastAPI 0.165 itself returns `422` for both: a `json_invalid` error for malformed JSON, and, for a body that isn't JSON, a model error that echoes the raw body in `input`."

---

### `app/api/errors.py:48` — `http_error` and `problem_response` mishandle non-string details, 204/304 and unregistered codes
**Severity**: minor | **Confidence**: medium | **Lens**: correctness, compatibility, standards, test-coverage

🔵 **Correctness / Compatibility / Standards**

- `str(exc.detail)` turns a dict or list detail into a Python repr (`"{'field': 'email'}"`), which isn't JSON and may hold values.
- Starlette's default handler sends no body for `204`/`304`; this one always writes problem+json.
- `HTTPStatus(status).phrase` (lines 35-37) raises `ValueError` for an unregistered code such as `499`, so the intended error becomes a generic `500`.

None is reachable today, but this is the helper 0029 and step 3 build on, and no test covers a non-string detail (test-coverage).

**Suggestion**: Short-circuit `204`/`304` to a bodiless `Response`, fall back to a generic title for unknown codes, and either reject non-string details or state in design 5.4 that details are strings. Add a unit test for `http_error` with a dict detail.

---

### `app/api/errors.py:62` — 422 `msg` and `loc` are passed through unfiltered
**Severity**: minor | **Confidence**: medium | **Lens**: security, correctness

🔵 **Security / Correctness**

`input` and `ctx` are dropped, but `msg` and `loc` are sent as pydantic produced them. Custom validators produce `Value error, <text>`, `uuid_parsing` names the character found, and `loc` holds unknown keys as sent. Probed with five invalid emails: the messages name the character class (`SPACE`, `NO-BREAK SPACE`, `LINE SEPARATOR`) or the rule, not the address; the IDNA failure quotes a decoded codepoint (`'\x80'`). No submitted value was echoed. The plan scopes this out and asks step 3 to keep `ValueError` texts free of values.

**Suggestion**: No code change needed now. Keep the step 3 constraint, and consider a guard test there for its own validators.

---

### `app/api/errors.py:53-58` — The 415 rule assumes every request body is JSON
**Severity**: minor | **Confidence**: medium | **Lens**: code-quality, architecture

🔵 **Code Quality / Architecture**

Any body-located error on a non-JSON `Content-Type` becomes `415`, and `document_problems` (lines 93-95) adds `400`/`415` to every operation with a `requestBody`. A future `Form(...)` or `UploadFile` route would get `415` for ordinary field errors and be documented as JSON-only. The rule also relies on FastAPI's error shape, pinned by `~=0.165.0` and the tests.

**Suggestion**: Record "all request bodies are JSON" in design 5.3, or limit the check to routes whose body field is a model if a non-JSON route is ever added.

---

### `app/api/errors.py:59-63` — The documented 422 schema and the runtime 422 body come from separate sources
**Severity**: minor | **Confidence**: medium | **Lens**: architecture, code-quality

🔵 **Architecture / Code Quality**

`FieldError` and `ValidationProblem` only generate OpenAPI components. The handler builds `{"loc", "msg"}` dicts by hand. A change to one won't follow the other; only the component test's exact-key check would notice.

**Suggestion**: `errors=[FieldError(loc=list(e["loc"]), msg=e["msg"]).model_dump() for e in errors]`.

---

### `app/api/middleware.py:43-46` — 500 logging depends on Starlette's re-raise and the wrapping order
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

🔵 **Architecture**

`server_error` builds the body; the log line comes from `RequestIdMiddleware`, which sees the exception only because `ServerErrorMiddleware` re-raises and `Api.build_middleware_stack` wraps the whole stack. The middleware now has three jobs. `test_an_unhandled_error_is_logged_once_with_the_request_id` is the only guard.

**Suggestion**: Keep the design; mention in design 6.1 next to `errors.py` that the `500` is logged by the middleware (6.5).

---

### `app/api/errors.py:95` — 415 detail and OpenAPI description name only `application/json`
**Severity**: minor | **Confidence**: medium | **Lens**: standards

🔵 **Standards**

The `415` detail ("Content-Type must be application/json", line 56) and the OpenAPI description ("Content-Type isn't application/json") say only `application/json` is accepted. `is_json`, the README and design 5.3 also accept `application/*+json`.

**Suggestion**: Make the three agree, e.g. "Content-Type must be JSON (application/json)".

---

### `README.md:191` — `/docs` doesn't show 400/415/422 for every route
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**

`document_problems` adds `400`/`415` only to operations with a `requestBody`, and rewrites `422` only where FastAPI documented one. `/health` documents none of them.

**Suggestion**: "`/docs` shows the `422` of each route that takes input, and the `400` and `415` of each route with a JSON body."

---

### `README.md:187-189` — Only an uncaught exception is logged as `Unhandled error`, not every 500
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

🔵 **Documentation**

A `500` returned on purpose (`problem_response(500, ...)` or `HTTPException(500)`) writes no `Unhandled error` line.

**Suggestion**: "An unexpected error is logged once, as `Unhandled error`, ...", matching the table row.

---

### `meta/plans/2026-12-07-0028-problem-details-errors.md:419-420` — Plan says `test_request_id.py` is otherwise unchanged
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**

The diff also changes its `request_lines` helper to filter on `event == "Request handled"`. The validation record writes this up as a deviation; the plan doesn't point to it.

**Suggestion**: Add one line pointing to the validation record's deviation.

---

### `tests/component/test_errors.py:9` — `Lines` imported from `conftest.py`
**Severity**: minor | **Confidence**: medium | **Lens**: standards, code-quality

🔵 **Standards / Code Quality**

`test_errors.py` and `test_request_id.py` import `Lines` from `tests.component.conftest`. The suite otherwise shares helpers through plain modules (`tests/unit/fakes.py`), and pytest discourages importing conftest files.

**Suggestion**: Move `Lines` to a small module such as `tests/component/logs.py`.

---

### `app/api/errors.py:44` — No `is_json` case kills removal of the `application/` prefix check
**Severity**: suggestion | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

Deleting `media_type.startswith("application/") and` leaves every test passing. **Suggestion**: add `("text/vnd.foo+json", False)` to `test_is_json`.

---

### `tests/component/test_errors.py:223` — Second `/openapi.json` fetch can't detect a double rewrite
**Severity**: suggestion | **Confidence**: low | **Lens**: test-coverage

🔵 **Test Coverage**

`document_problems` is idempotent, so removing the `openapi_schema is None` guard still passes. **Suggestion**: drop it, or assert `app.openapi() is app.openapi()`.

---

### `app/api/errors.py:56` — 415 could advertise accepted media types
**Severity**: suggestion | **Confidence**: medium | **Lens**: standards, compatibility

🔵 **Standards / Compatibility**

RFC 9110 15.5.16 allows an `Accept` header on a `415` (or `Accept-Post`/`Accept-Patch`). **Suggestion**: pass `{"Accept": "application/json"}` through `headers`.

---

### `app/api/errors.py:93-95` — OpenAPI rewrite repeats the handler's status rule
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

🔵 **Code Quality**

`document_problems` and `validation_error` decide independently when `400`/`415` apply. **Suggestion**: if the JSON-only rule is ever narrowed, apply one predicate in both.

---

### `app/api/errors.py:84-87` — `schemas.update` silently overwrites same-named components
**Severity**: suggestion | **Confidence**: low | **Lens**: compatibility

🔵 **Compatibility**

A later model named `FieldError` or `Problem` would be replaced. **Suggestion**: assert no conflicting definition before `update`.

---

### `app/api/errors.py:48` — HTTPException detail is sent as is, including for 5xx
**Severity**: suggestion | **Confidence**: medium | **Lens**: security

🔵 **Security**

A later `HTTPException(502, str(upstream_error))` would put exception text in the body. **Suggestion**: state in design 5.4 that details are constant strings, or replace the detail for `>= 500`.

---

### `README.md:173-181` — Table lead-in says the codes differ from FastAPI's
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

🔵 **Documentation**

Only `400` and `415` differ; `404`/`405`/`422`/`500` keep FastAPI's status. The table also doesn't say `415` wins over `400`. **Suggestion**: "The status for each kind of error:", plus one line on precedence.

---

### `meta/research/2026-12-01-search-api-architecture.md:1085-1089` — Design 6.5 suggests every unhandled exception is logged
**Severity**: suggestion | **Confidence**: medium | **Lens**: documentation

🔵 **Documentation**

When nothing was sent, the middleware re-raises without logging. **Suggestion**: "Once a response has started, the middleware logs it ... and doesn't re-raise it. If nothing was sent, it is not logged there and propagates to the server."

## Per-Lens Results

### Architecture

**Summary**: All error formatting sits in one module with one helper, one handler map and one OpenAPI rewrite, matching design 5.3, 5.4 and 6.1. No major structural problems; residual risks are implicit couplings (500 logging across three places, the 415 rule inferred from FastAPI's error shape, the 422 schema and body from separate sources).

**Comments**: `app/api/middleware.py:43-46` (minor), `app/api/errors.py:59-63` (minor), `app/api/errors.py:51-56` (suggestion; merged into the 415 minor).

**General Findings**: service-layer error convention before step 3 (suggestion).

### Code Quality

**Summary**: Small and easy to follow. Main maintainability risk is the JSON-only assumption behind 415/400. Otherwise small duplication between models and dicts, and conftest imports.

**Comments**: `app/api/errors.py:53-58` (minor), `app/api/errors.py:62` (suggestion; merged into the 422-source minor), `app/api/errors.py:93-95` (suggestion), `tests/component/test_errors.py:9` (suggestion; merged into the conftest minor).

### Test Coverage

**Summary**: Every acceptance-criterion case has a component test; the middleware branch has unit tests both ways; the red run is recorded. Gaps are small and none leaves a criterion unverified.

**Comments**: `app/api/errors.py:44` (suggestion), `app/api/errors.py:48` (suggestion; merged into the helper minor), `tests/component/test_errors.py:223` (suggestion).

**General Findings**: stale `raise_app_exceptions=False` in `test_request_id.py` (suggestion).

### Correctness

**Summary**: Core logic correct for every case the ticket covers. `is_json` matches FastAPI; the 415/400/422 order is sound; the middleware re-raises only when nothing was sent.

**Comments**: `app/api/errors.py:48` (minor), `app/api/errors.py:62` (minor), `meta/research/...:766-769` (minor; raised to major after the probe confirmed it).

### Security

**Summary**: Every error path returns a fixed body; 500s are generic; 422 items drop `input` and `ctx`; 400/415 carry no body text. The 500 traceback is logged once, redacted, with the request ID. Remaining concerns are pass-through `msg` and `detail` text.

**Comments**: `app/api/errors.py:62` (minor), `app/api/errors.py:48` (suggestion).

### Standards

**Summary**: Follows RFC 9457 and RFC 9110 closely. Gaps: 415 could carry `Accept`, its wording is narrower than what is accepted, the `HTTPException` handler drops Starlette's 204/304 handling, and tests import from `conftest.py`.

**Comments**: `app/api/errors.py:56` (suggestion), `app/api/errors.py:95` (minor), `app/api/errors.py:47-48` (minor; merged into the helper minor), `tests/component/test_errors.py:9` (minor).

### Documentation

**Summary**: README, design 5.3, 5.4, 6.1 and 6.5, and the validation record match the code closely. Three README statements are slightly too broad, one design sentence misstates FastAPI, and the plan doesn't note the `test_request_id.py` change.

**Comments**: `README.md:191` (minor), `README.md:173-181` (suggestion), `README.md:187-189` (minor), `meta/research/...:766-769` (minor; raised to major), `meta/research/...:1085-1089` (suggestion), `meta/plans/...:419-420` (minor).

**General Findings**: ADR-0001 and design 7.2 415 wording (suggestion).

### Compatibility

**Summary**: The error contract break is deliberate, documented and acceptable pre-release. Protocol compliance is good; the JSON rule matches FastAPI's and FastAPI is pinned. Remaining findings are edge cases in `http_error` and `problem_response`.

**Comments**: `app/api/errors.py:48` (minor), `app/api/errors.py:35-37` (minor; both merged into the helper minor), `app/api/errors.py:56` (suggestion), `app/api/errors.py:84-87` (suggestion).

**General Findings**: breaking contract acceptable only pre-release (suggestion).
