---
date: "2026-12-08T22:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0036-request-body-limit-and-route-guards"
pr_number: 0036
pr_title: "Request Body Limit and Route Guards"
review_number: 1
verdict: COMMENT
lenses: [security, correctness, test-coverage, code-quality, architecture, documentation, standards]
status: complete
---

## Code Review: 0036 - Request Body Limit and Route Guards

**Verdict:** COMMENT (no critical findings; 2 major, 12 minor, 7 suggestions)

The code is correct and the security design holds. `ContentLengthLimitMiddleware` sits directly inside `RequestIdMiddleware` and outside FastAPI's `AppBodyLimitMiddleware`. A declared `Content-Length` over the limit gets a problem+json `413` with `X-Request-ID` before routing, before the key check and before any route runs. FastAPI's `max_body_size` wraps `receive`, so every reader of a streamed body is counted, including `request.stream()` as well as body parameters. Its `HTTPException(413)` reaches our `http_error` handler. The `>` comparison matches the built-in count, and the tests pin it from both sides. The `413` body is fixed and identical with or without a key and for known or unknown paths. It leaks nothing that `/openapi.json` doesn't already publish. `_check_api_keys` closes 0029's hole on every input path: an empty key passed in code used to match a request with no header. Every acceptance criterion has a test or a recorded run, and no test was lost against `base/after-0028`. `test_errors.py`'s 422 test was folded into a parametrised test, not weakened.

**Ways past the body limit.** None for a body that a route reads. A body that no route reads can still go past it: a chunked body to `/health`, to a route without a body parameter, or to an unknown path is never counted. The plan, design 5.3 and the README's Errors note all state this limit. In-process, the two layers parse `Content-Length` differently, and an all-digit value over 4300 characters makes `int()` raise (findings 5 and 6). uvicorn/httptools rejects both before the app runs, so production is unaffected.

**The allowlist test** catches what the ticket asks for. A router added with `app.include_router` and shown in OpenAPI fails it, as validation file 55 shows. It compares `security` exactly, so an empty `security` list or a different scheme also fails. It is blind to anything outside the OpenAPI document: a route or router with `include_in_schema=False`, `app.add_route`, `app.mount` or a websocket route. The plan leaves these out on purpose, but design 8.4 and the README now promise more than the test gives (finding 2). On today's app, `BUSINESS_ROUTERS` is `()`, so the `KEYED` branch has never matched a real operation (finding 7).

**The validation record matches its runs.** Every one of the 62 raw files in `scratchpad/s36/out/` was compared with the record by script:
- Files 01–18 and 25–62 appear verbatim. That covers every Phase 3 block: before (06–18), after (41–52) and the allowlist demonstration (53–57).
- Files 19–24 are the superseded first red run. The record summarises them rather than pasting them, and says so. The summary is consistent with them: file 24 has the `var-annotated` error, file 23 has ruff's one error, and the second error in file 25 comes from the mid-run edit the record discloses.

The Simplify block's output matches `scratchpad/simplify-check.out` verbatim, but the record names it as `$S/simplify-check.out`, a path that doesn't exist (finding 8). `make check` was re-run for this review at `71619f1` in WSL: 602 passed, 100% coverage, exit 0.

### Cross-Cutting Themes

- **The design and README claim more than the code guarantees** (flagged by: security, documentation, correctness, architecture, test-coverage). Three sentences overstate the guarantee:
  - Design 8.4 says the allowlist test makes a router "can't become public unnoticed", which holds only for OpenAPI operations.
  - Design 8.4 says the server reads "at most that many bytes", which doesn't hold for streams that no route reads.
  - The README says `413` comes "before anything else", which holds only for a declared length.

  The precise rules are already written in design 5.3 and the README's Errors note. These three summary sentences need to match them.
- **The `413` detail is coupled to a private Starlette string** (flagged by: code-quality, standards). The middleware sends `TITLES[413]` as the `detail` so that it equals `_RequestBodyTooLarge`'s detail. The component tests' exact-body assertion is the only guard.
- **One limit has four names** (flagged by: code-quality, standards): `request_body_max_bytes`, `max_body_bytes`, `max_body_size` and `max_bytes`.

### Tradeoff Analysis

- **Test reach vs ticket scope.** Security and test-coverage would extend the allowlist test to walk `app.routes`. Each `APIRoute` outside the allowlist would need `require_api_key` in its dependant, and any route that isn't an `APIRoute` would have to be a FastAPI docs route. The ticket asks only for an OpenAPI test. Qualifying the two sentences is the smaller fix. Extending the test closes the gap the 0029 review raised. Either resolves finding 2.

### Strengths

- ✅ The middleware is placed correctly: `RequestIdMiddleware(ContentLengthLimitMiddleware(<FastAPI stack>))`. Every `413` is logged and carries `X-Request-ID`, the built-in's plain-text `send` wrapper never sees it, and design 6.5's outermost rule holds.
- ✅ Two layers with no double counting. The new middleware only refuses a declared length, and FastAPI counts the stream. The plan's Key Discoveries back this with library evidence and raw-socket runs under uvicorn.
- ✅ The check acts only on ASCII digits (`isascii() and isdigit()`), which keeps `+1`, ` 1 `, `1_0` and `²` away from `int()`. Unit tests show that each part of the guard is needed: `+11` needs `isdigit`, `\xb2` needs `isascii`.
- ✅ The API key rule is enforced in one `AfterValidator` for both the environment and code, with the same message. The test compares that message with the one from the environment, not with a copied string.
- ✅ The component tests check which transfer mode was used: chunked mode asserts no `content-length` and `transfer-encoding: chunked`. `assert_too_large` pins the content type and the whole body. `ran == []` on `GET /test/business` really tests the middleware's position, because without it the route would run.
- ✅ `Api` takes the limit as a keyword-only argument and passes the same value to both layers, so they can't disagree and nothing depends on `app.state`.
- ✅ The validation record is honest about the unplanned collection error in `make test-component` and about the superseded first red run.

### General Findings

- 🔵 **Correctness**: In-process, the two layers parse `Content-Length` differently (finding 6).
- 🔵 **Test Coverage**: The streamed-body scope limit is pinned only by a manual command (finding 12).
- 🔵 **Security**: Before auth, a body is buffered up to 256 KiB per request, and there is no concurrency cap (finding 14).
- 🔵 **Architecture**: Design 6.5 doesn't name the new outer layer (finding 21).

---
*Review generated by /review-pr*

## Inline Comments

### 1. `meta/research/2026-12-01-search-api-architecture.md:863` — The new `413` row breaks "the table's first two rows" in 5.3
**Severity**: major | **Confidence**: high | **Lens**: documentation

The `413` row was inserted as the table's second row. The paragraph under the table (line 872) still says "For the table's first two rows, FastAPI 0.165 itself returns `422`…" and goes on to describe the `400` and `415` rows. The first two rows are now `400` and `413`. FastAPI returns no `422` for an oversized body, and the same table says its default is "— (no limit)". The section now contradicts itself. **Suggestion:** move the `413` row below the `415` row, as the README orders it, or reword line 872 to "For the `400` and `415` rows, …".

### 2. `meta/research/2026-12-01-search-api-architecture.md:1604-1606` and `README.md:187-188` — The allowlist guarantee is stated without its OpenAPI-only scope
**Severity**: major | **Confidence**: high | **Lens**: security, documentation, test-coverage

Design 8.4 now says "a router added with `app.include_router` can't become public unnoticed". The README says "A test fails if a business endpoint is added without the key." `test_every_operation_but_the_open_ones_needs_the_api_key` (`tests/component/test_app.py:38-51`) only reads `/openapi.json`. Each of these would be public and the test would still pass:
- a router or route with `include_in_schema=False`, which can also be added with `app.include_router`;
- a plain Starlette `app.add_route`;
- an `app.mount`;
- a `@app.websocket` route.

The plan's "What We're NOT Doing" accepts this limit, but the security section and the README now state the opposite. A maintainer who trusts them could expose an endpoint hidden from `/docs`. **Suggestion:** qualify both sentences, for example "…if any operation *in the OpenAPI document* other than `GET /health` lacks the `ApiKey` security; routes hidden from the schema, plain Starlette routes and mounts aren't checked". Alternatively, extend the test to walk `app.routes` (see Tradeoff Analysis).

### 3. `meta/research/2026-12-01-search-api-architecture.md:1592-1594` — 8.4's "read at most that many bytes" overstates the limit
**Severity**: minor | **Confidence**: high | **Lens**: correctness, security, architecture, documentation

The claim is wrong in two cases:
- A chunked body sent to a route that doesn't read it, or to an unknown path, is never counted. uvicorn takes it off the socket and discards it. Validation file 47 shows this: a 262145-byte chunked `POST /health` got `405`.
- After an early `413` on a keep-alive connection, uvicorn still reads and discards the rest of the body.

Design 5.3 states this limit three paragraphs earlier, which is why this is minor. Correctness rated it major as a wrong security claim. **Suggestion:** "…so an anonymous caller can make the app buffer and parse at most that many bytes of a body; a streamed body that no route reads is discarded by the server, not counted (5.3)."

### 4. `README.md:182-183` — "`413` before anything else" is false for streamed bodies
**Severity**: minor | **Confidence**: high | **Lens**: correctness, documentation

The claim holds only for a declared `Content-Length`. A chunked body over the limit is routed first, so it gets `404` or `405` (validation file 47). Sent to a route that doesn't read it, it gets that route's normal answer. The Errors note at lines 221-223 states the correct rule. **Suggestion:** "A body over `REQUEST_BODY_MAX_BYTES` gets `413` before it is parsed or the key is checked (see [Errors](#errors) for streamed bodies)."

### 5. `app/api/middleware.py:31` — `int()` on a digit string over 4300 characters raises
**Severity**: minor | **Confidence**: medium | **Lens**: correctness, security

Python 3.12 limits how many digits `int()` will convert from a string, and raises `ValueError` past 4300. The middleware sits outside `ServerErrorMiddleware`, and `RequestIdMiddleware` re-raises when no response has started. The client then gets the server's bare `500`, not problem+json. httptools rejects such a header first, so this can only happen in-process or under a lenient server. It contradicts the plan's intent that the check leaves odd values "to the server". **Suggestion:** `length.isdigit() and (len(length) > len(str(self.max_bytes)) or int(length) > self.max_bytes)`.

### 6. `app/api/middleware.py:31` — In-process, the two layers parse `Content-Length` differently
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

Our check skips `+1025`, ` 1025 ` and `1_025`. Starlette's built-in still sits behind it and parses them with `int()`. Under an in-process transport or a lenient server, such a value skips the problem+json check. It reaches the built-in's `send` wrapper, which answers a plain-text `413`, and for a route that doesn't read the body it answers only after the route has run. That is the behaviour the new middleware exists to prevent. uvicorn answers `400` first, so production is unaffected. This is noted so that "every error is problem+json" is understood to depend on the server's header validation.

### 7. `tests/component/test_app.py:38-51` — The allowlist test never checks a keyed operation on today's app
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

`BUSINESS_ROUTERS` is `()`, so on the real app the loop only ever takes the `OPEN_OPERATIONS` branch. The `KEYED` value (`[{"ApiKey": []}]`) has never been compared with a real operation's `security`. A change in how FastAPI writes the scheme would first show in 0040. **Suggestion:** run the same assertion over `create_app(settings, routers=(router,))` with a keyed test route as well. Otherwise, leave it to 0040 and note that there.

### 8. `meta/validations/2026-12-08-0036-request-body-limit-and-route-guards.md:765` — The Simplify block names a file that doesn't exist and breaks the record's own rule
**Severity**: minor | **Confidence**: high | **Lens**: documentation, standards (and this review's spot-check)

The block cites `$S/simplify-check.out`, which would be `scratchpad/s36/simplify-check.out`, but no such file exists. The output is in `scratchpad/simplify-check.out` (written by `scratchpad/simplify-check.sh`), and it matches the block verbatim. The `$ make check` line was added by hand; the file has no command line, though the script ran exactly `make check`. That one block isn't covered by the numbered no-overwrite helper that the "Recording" paragraph promises for every block. Simplify also changed `app/api/middleware.py`, `app/config.py` and `tests/unit/test_errors.py` after the integration run (file 58) and the collect counts (36–38), and neither was re-run. The `602 passed` total confirms that unit plus component is unchanged. The output is genuine, so this is minor. **Suggestion:** correct the path to `scratchpad/simplify-check.out` and say it was recorded outside the helper. Optionally add a post-simplify `make test-integration`.

### 9. `meta/plans/2026-12-08-0036-request-body-limit-and-route-guards.md:574` — A ticked red-run criterion doesn't match what happened
**Severity**: minor | **Confidence**: high | **Lens**: documentation

The plan says "`make test-component` fails exactly 13 tests". In fact it exited 2 on the collection error in `tests/unit/test_middleware.py` (file 29), and the 13 failures were shown with `--continue-on-collection-errors` (file 30). The same box names `test_the_413_title_follows_rfc_9110`, which simplify merged into `test_the_title_follows_rfc_9110`. The validation explains both. **Suggestion:** add a one-line "As run" note under the box that points to the validation.

### 10. `meta/research/2026-12-01-search-api-architecture.md:904-905` — The `413` status line differs from the title, and the docs don't say so
**Severity**: minor | **Confidence**: high | **Lens**: documentation

uvicorn writes `HTTP/1.1 413 Request Entity Too Large` (file 43), while the body's `title` is `Content Too Large`. Design 5.4 gives Python's phrase only as background, and the README says `title` is "the status phrase". **Suggestion:** add to 5.4: "uvicorn writes Python's phrase on the status line; the body's `title` is RFC 9110's."

### 11. `meta/research/2026-12-01-search-api-architecture.md:1315` — The 243 KB figure is rounded up, and "the largest valid body" has no upper bound
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

20,200 code points × 12 bytes = 242,400 bytes, plus about 25 bytes of JSON framing, which is about 242.4 KB. JSON allows any amount of whitespace between tokens, so a valid body has no maximum size, and 0042 needs a target that exists. **Suggestion:** "the largest compact valid body (no padding whitespace) … about 242 KB".

### 12. `tests/component/test_body_limit.py` — The streamed-body scope limit is pinned only by a manual command
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

A chunked body over the limit sent to `GET /test/business` is not counted, and gets `200` with the route run. Only Phase 3's curl against `/health` records this. If a later change starts counting unread streams, the documented behaviour goes out of date without a test failing. **Suggestion:** a chunked case on `GET /test/business` that asserts `200` and `ran == ["business"]`.

### 13. `app/main.py:24-30` — The two-layer design assumes no router or route sets its own `max_body_size`
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

FastAPI 0.165 accepts `max_body_size` on `APIRouter` and on routes. A smaller per-router limit would let a declared body between the two limits through our check and into Starlette's plain-text `413`. A larger one would never be reached. The plan says "No per-route limits", but neither the code nor design 5.3 states it as a rule. **Suggestion:** one sentence in 5.3: "one app-wide limit; don't set `max_body_size` on routers or routes."

### 14. General — Before auth, a body is buffered per request, and there is no concurrency cap
**Severity**: minor | **Confidence**: medium | **Lens**: security

Each anonymous request to a body route can now make the app buffer and parse up to 256 KiB before it gets `401`. This is bounded and documented in 8.4, which is a clear improvement. Concurrency and slow senders are left to rate limiting and a proxy (plan, design 8.4), a known, stated limit. Keep it in mind when 0040 adds the first body routes, for example with `--limit-concurrency`.

### 15. `app/api/middleware.py:32` — The `413` detail is taken from the title map and must equal a private Starlette string
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality, standards

`problem_response(413, TITLES[413])` uses a title as the RFC 9457 `detail`, because it must equal `_RequestBodyTooLarge`'s detail. Nothing in the code shows that link. If `TITLES[413]` were edited, or Starlette changed its text, the two layers would drift apart. Only `assert_too_large` would catch it. **Suggestion:** use a named detail constant (the plan's `TOO_LARGE`), or accept the component test as the guard.

### 16. `app/main.py:24-30` — One limit, four names
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality, standards

The names are `request_body_max_bytes` (setting), `max_body_bytes` (`Api`), `max_body_size` (FastAPI) and `max_bytes` (middleware). `max_body_bytes` and `max_body_size` appear side by side in `Api.__init__`. **Suggestion:** use `request_body_max_bytes` on `Api`, and keep `max_body_size` only at the FastAPI call.

### 17. `tests/unit/test_config.py:291` — The value-leak assertion checks only one of the five cases
**Severity**: suggestion | **Confidence**: high | **Lens**: code-quality, test-coverage

`"two words" not in str(caught.value)` checks something only for the `space` case. For the other four it passes trivially. `hide_input_in_errors` makes a regression unlikely. **Suggestion:** assert that no non-empty key value of `value` appears in the error text.

### 18. `app/api/middleware.py:31-33` — The over-limit branch has no unit test
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

The component tests catch a mutation such as `>` changed to `>=`, but they run the full stack, so a failure there doesn't say which layer broke. **Suggestion:** two unit cases with a limit of 10. With `content-length: 11`, the inner app isn't called and the response is a problem+json `413`. With `content-length: 10`, the inner app is called.

### 19. `app/config.py:61` — `_check_api_keys` breaks the `_require_*` naming of the other validators
**Severity**: suggestion | **Confidence**: high | **Lens**: standards

The other `AfterValidator`s in the module are `_require_http_url` and `_require_sha256`. **Suggestion:** rename it to `_require_api_keys`.

### 20. `app/api/errors.py:99` — The OpenAPI `413` description names a server environment variable
**Severity**: suggestion | **Confidence**: medium | **Lens**: standards

The neighbouring descriptions are written from the caller's side, such as "Malformed JSON". "Body larger than REQUEST_BODY_MAX_BYTES" names a setting that a client can't see. **Suggestion:** "Request body too large". The README and design give the setting.

### 21. General — Design 6.5 doesn't name the new outer layer
**Severity**: suggestion | **Confidence**: medium | **Lens**: architecture

6.5 still describes the request-ID middleware as wrapping the stack outside `ServerErrorMiddleware`. The order is now RequestId → ContentLengthLimit → ServerError → …, and the pre-routing `413` never passes through `server_error` or `http_error`. Anyone adding an error-reporting hook needs to know this. **Suggestion:** one sentence in 6.5.

## Per-Lens Results

### Security

**Summary**: The layering is sound. No way past the limit was found for a body that a route reads. Duplicate `Content-Length` headers, and `Content-Length` with `Transfer-Encoding`, are rejected by httptools/h11 before the app runs. The `413` is uniform and leaks nothing, and it never bypasses the key: it refuses, it doesn't admit. The main concern is the documentation: 8.4 and the README promise more for the allowlist test and the byte bound than the code delivers.

**Comments**: findings 2, 3, 5 and 14.

### Correctness

**Summary**: The core logic is correct. The boundary is right, the order of layers keeps the problem+json `413`, `_check_api_keys` gets coerced `SecretStr` from tuple, list or string input, and the test helpers make exact sizes. Every acceptance criterion is met. Two doc sentences overstate the guarantee, and two in-process edge cases affect the parsing of `Content-Length`.

**Comments**: findings 3 (rated major by this lens; downgraded because 5.3 states the limit), 4, 5 and 6.

### Test Coverage

**Summary**: Every acceptance criterion has a test, and the counts match the plan: 17 in `test_body_limit.py`, the allowlist test, 10 in config, 6 in middleware, and errors made parametric. Assertions pin the whole body, the content type and the transfer mode. No test was lost. The gaps are minor: the allowlist test's reach and its untested keyed branch, the over-limit branch tested only through the component tests, and the streamed scope limit not pinned by a test.

**Comments**: findings 2, 7, 12, 17 and 18.

### Code Quality

**Summary**: The change is small and readable: a 12-line pure-ASGI middleware, a simpler `_parse_api_keys`, and a separate `_check_api_keys`. It has no maintainability defects. Suggestions only.

**Comments**: findings 15, 16 and 17.

### Architecture

**Summary**: The design holds. `RequestIdMiddleware` is still the outermost layer, and the new import from `middleware.py` to `errors.py` creates no cycle. The value is passed once through `Api`. The implicit "no per-route `max_body_size`" rule should be written down, and 8.4's byte bound narrowed.

**Comments**: findings 3, 13 and 21.

### Documentation

**Summary**: README, `.env.example` and the design mostly match the code. The validation counts check out: unit 500, component 102, integration 43, and 602 run. There is one factual error, the 5.3 "first two rows" reference, and the allowlist guarantee is stated without its scope. The rest is wording and bookkeeping.

**Comments**: findings 1, 2, 3, 4, 8, 9, 10 and 11.

### Standards

**Summary**: The change follows the project's conventions for settings, middleware, tests and validation records. The `413` complies with RFC 9110 and RFC 9457. The remaining issues are naming and a recording-rule slip in the Simplify block.

**Comments**: findings 8, 15, 16, 19 and 20.
