---
date: "2026-12-07T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0029-api-key-authentication"
pr_number: 0029
pr_title: "API Key Authentication"
review_number: 1
verdict: COMMENT
lenses: [architecture, code-quality, test-coverage, correctness, security, standards, documentation]
status: complete
---

## Code Review: 0029 - API Key Authentication (round 1)

**Verdict:** COMMENT (no critical or major findings; 8 minor, 5 suggestions)

The change is small and fits the existing patterns. `API_KEYS` is parsed the way 0026's `LOG_REDACT_FIELDS` is: `NoDecode`, a `BeforeValidator`, `hide_input_in_errors`. It is held as `tuple[SecretStr, ...]`, and an unset or malformed value stops startup naming `api_keys` without the value. `require_api_key` reads only `X-API-Key` and encodes it as latin-1, which round-trips exactly what Starlette decoded, so a non-ASCII header gets `401`, not `500`. It compares the header with every key through `hmac.compare_digest` in a list, so the check never stops at the first match. Missing and empty headers become `b""`, which never matches a key from the environment. The 401 goes through 0028's problem+json handler and keeps `WWW-Authenticate: ApiKey`. The business router is built per app in `create_app`, so `/docs`, `/openapi.json` and app-level routes stay open and test routers don't leak between tests. `up: .env` only creates a missing `.env` and never rebuilds one. No lens found a way past the key check, a timing leak beyond the inherent per-key length, or a key in logs, errors, `repr` or OpenAPI. Every acceptance criterion has a test, and the core mutations (short-circuiting `any`, dropping the router dependency, `match` for `fullmatch`, `str` comparison, missing redaction) are all caught. `make check` passes on this branch: lint, format, mypy, 516 tests and 100% coverage.

The branch is based on `base/after-0028`; only this ticket's change was reviewed. Usability, performance, database, compatibility, portability and safety were skipped: there is no data, deployment or hot-path change, and the one configuration change (`up: .env`) is covered by correctness and documentation.

### Cross-Cutting Themes

- **Authentication is opt-in per router** (flagged by: architecture, security, test-coverage). Only routers in `BUSINESS_ROUTERS` get the key check. A step 3 router wired with `app.include_router(...)` next to 0030's `/health` would be public, and no test would fail: `test_the_app_has_no_business_routes_yet` only pins today's empty `paths`. An allowlist test over the real app's OpenAPI document would make that fail closed.
- **"A key is never empty" holds only for the environment path** (flagged by: security, correctness). `_parse_api_keys` passes non-strings through, so `Settings(api_keys=(SecretStr(""),))` is accepted and would let a request with no header through. Not reachable today, since `app/asgi.py` always reads the environment.
- **"Any other request without a valid key gets 401" overstates** (flagged by: correctness, documentation, test-coverage, security). An invalid-UTF-8 body also gets `400`, a wrong method gets `405`, and an unknown path `404`, all before the key check. An anonymous caller can also make the server read and parse a JSON body of any size before the `401`.
- **The 401 detail and its OpenAPI description are two separate strings** (flagged by: code-quality, architecture), and `document_problems` adds the API-key 401 to any operation with any `security`.
- **The `.env.example` placeholder works as a real key** (flagged by: security, documentation). The plan records this as deliberate; the README doesn't warn about it.
- **The two-key settings fixture is copied into three modules** (flagged by: code-quality, test-coverage).

### Tradeoff Analysis

- **Security vs simplicity on the pre-auth body read**: an ASGI check before FastAPI reads the body would close the pre-auth parse and the `400` exception, but it duplicates the dependency and the OpenAPI wiring. Recommendation: keep the dependency, state the limit in README/design 8.4, and add a body size cap when step 3 adds bodies.
- **Hardening the placeholder vs a working example file**: rejecting `replace-with-a-random-key` closes a footgun, but the `.env.example` test would then need to swap the value. Recommendation: at least one README sentence; rejecting it is cheap if wanted.

### Strengths

- ✅ Every key is compared with `hmac.compare_digest` on bytes, without short-circuiting, and `test_every_key_is_compared_with_compare_digest` pins it with a key that already matches on the first comparison.
- ✅ Missing, empty and wrong keys all get the same fixed `401` body, so the response doesn't help anyone enumerate keys. The key is read only from `X-API-Key`; `Authorization` and `?api_key=` are refused, and tests show it.
- ✅ Keys are `SecretStr`, `api_keys` and `x_api_key` are always redacted, uvicorn's access log is off, and the request line logs only method, path and status. The tests cover `repr`, `model_dump`, startup errors, `%s` arguments, `extra`, f-strings, header dicts and raw header pairs.
- ✅ Startup fails closed: `API_KEYS` has no default, and `make up` creates a random 64-hex key when `.env` is missing.
- ✅ `require_api_key` takes its settings through `get_settings`, so it is unit-tested with plain arguments and step 3 can reuse `get_settings`.
- ✅ `routers=` mirrors `steps=STEPS`; the business router is built per app; the OpenAPI `security` and `401` come from the same dependency that enforces the key, so they can't drift.
- ✅ `auto_error=False` with `scheme_name="ApiKey"` makes the OpenAPI scheme name, the challenge and ADR-0009 agree, instead of FastAPI's own `APIKey` / `Not authenticated`.
- ✅ `assert_unauthorized` checks the whole problem+json contract and `X-Request-ID`; the log test asserts the statuses `[200, 401, 401]`, so the absence of the key isn't vacuous.
- ✅ The validation record has the red runs, `make check`, `make test-integration`, and the before/after commands for `make up` with the user's `.env` restored byte-identical.

### General Findings

- 🔵 **Security / Documentation** (minor): `.env.example` ships `API_KEYS=replace-with-a-random-key`, which passes validation, and `test_env_example_lists_every_setting_with_its_default` now asserts it parses. An `.env` copied by hand gives an api protected by a published key. The plan states this; the README and design 6.7/8.4 don't. Add one sentence to the README Authentication section, or reject that value in `_parse_api_keys`. A minimum key length would also block keys like `a`.
- 🔵 **Architecture** (suggestion): design 8.4 says open routes are "routes on the app itself" but doesn't say business routers are registered only through `BUSINESS_ROUTERS`. One sentence there (or in 6.1's `main.py` line) gives 0030 and step 3 the rule.

---
*Review generated by /review-pr*

## Inline Comments

### `app/config.py:57-58` — Key rules are enforced only for string input; an empty key would let a missing header through
**Severity**: minor | **Confidence**: high | **Lens**: security, correctness

🔵 **Security / Correctness**

`_parse_api_keys` returns any non-string value unchanged, so "at least one key, each non-empty visible ASCII" applies only to the environment path. `test_api_keys_can_be_passed_directly` exercises the other path. Through it, `Settings(api_keys=())` is accepted, so "startup fails if empty" doesn't hold, and `Settings(api_keys=(SecretStr(""),))` is accepted too. `require_api_key` then computes `compare_digest(b"", b"")` for a request with no header, which is `True`. The plan's invariant ("a key can't be empty") depends on how `Settings` was built. Today only tests build it directly; `app/asgi.py` always reads the environment.

**Suggestion**: check the result whatever the input type, e.g. an `AfterValidator` on `ApiKeys` requiring a non-empty tuple whose every element fullmatches `API_KEY`. Or, in `require_api_key`, `if not api_key or not any(matches): raise ...`.

---

### `app/main.py:45-48` — Routes are open unless they join `BUSINESS_ROUTERS`, and no test guards the real app
**Severity**: minor | **Confidence**: medium | **Lens**: architecture, security, test-coverage

🔵 **Architecture / Security / Test Coverage**

Whether a route needs a key depends only on whether it was included through `routers`/`BUSINESS_ROUTERS` or added to the app directly. Both are a one-line `include_router` in `create_app`, and 0030 adds `/health` through the second. A step 3 router added the wrong way, or a plain Starlette route via `router.add_route(...)` (router dependencies aren't applied to those), would serve client data without a key. The component tests use their own routers, and `tests/component/test_app.py:28-32` only asserts `paths == {}`, which 0030 must rewrite.

**Suggestion**: replace `test_the_app_has_no_business_routes_yet` with an allowlist test over `create_app(settings)`: every route other than `/docs`, `/docs/oauth2-redirect`, `/openapi.json` (and later `/health`) is an `APIRoute` whose operation has `security == [{"ApiKey": []}]`. Opening a route then becomes a deliberate edit.

---

### `README.md:182-184` — "Any other request without a valid key gets 401" leaves out other pre-auth responses
**Severity**: minor | **Confidence**: medium | **Lens**: correctness, documentation, test-coverage

🔵 **Correctness / Documentation / Test Coverage**

Malformed JSON isn't the only response that comes before the key check. A body that isn't valid UTF-8 gets FastAPI's own `400` ("There was an error parsing the body"), which the plan's probe recorded. A wrong method on a business path gets `405` with `Allow`, and an unknown path `404`, from routing. None reveals a key, but the sentence as written isn't accurate, and design 5.3 (lines 768-770) and 8.4 say the same. Only the malformed-JSON case is pinned (`tests/component/test_auth.py:134-140`). Kept at minor because a reader would take "request" to mean one that reaches a business endpoint; promote it if the wording is meant literally.

**Suggestion**: "A body that can't be decoded or parsed as JSON gets `400`, an unknown path or wrong method `404`/`405`, even without a key. Any other request to a business endpoint without a valid key gets `401` before it is validated." Make the same change in design 5.3 and 8.4, and parametrise the 400 test over an invalid UTF-8 body.

---

### `README.md:182-184` — Unauthenticated callers can make the server read and parse whole JSON bodies
**Severity**: minor | **Confidence**: medium | **Lens**: security

🔵 **Security**

The README states the visible effect of FastAPI reading the body before solving dependencies, but not the cost. On a business route with a JSON body, an anonymous client can send a large payload; the server reads it into memory and runs `json.loads` before the `401`. No request-body size limit was found in the app, the middleware or the uvicorn command. No route has a body yet, so this lands with step 3.

**Suggestion**: add a body size cap (a middleware returning `413` on a large `Content-Length` or streamed body) when step 3 adds bodies, and state the limit in README/design 8.4 meanwhile.

---

### `meta/research/2026-12-01-search-api-architecture.md:768-772` — New 5.3 paragraph leaves "for both" without a clear reference
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**

The new key-check paragraph sits between the 5.3 status table and the paragraph that begins "FastAPI 0.165 itself returns `422` for both". "Both" meant the table's first two rows (malformed JSON, missing or non-JSON `Content-Type`); the nearest candidates are now `400` and `401`.

**Suggestion**: move the new paragraph below the "FastAPI 0.165 itself returns..." paragraph, or write "for the first two rows".

---

### `app/api/dependencies.py:26-28` — 401 detail duplicated with the OpenAPI description; the 401 is keyed on any `security`
**Severity**: minor | **Confidence**: high | **Lens**: code-quality, architecture

🔵 **Code Quality / Architecture**

"Missing or invalid API key" is raised here and written again in `document_problems` (`app/api/errors.py:96-97`). Nothing ties the two except a test literal, so `/docs` can drift from what clients receive. `document_problems` also adds that API-key description to any operation with any `security` entry, which would be wrong for a second scheme (ADR-0009's future OAuth2/OIDC).

**Suggestion**: export `API_KEY_SCHEME = "ApiKey"` and the detail from `app/api/dependencies.py`, use them in both places, and match on `{API_KEY_SCHEME: []} in operation.get("security", [])`.

---

### `app/api/dependencies.py:26-28` — The challenge names an auth-scheme that `Authorization` doesn't accept
**Severity**: minor | **Confidence**: low | **Lens**: standards

🔵 **Standards**

Under RFC 9110 11.3 and 11.6.1, the challenge's auth-scheme tells a client to retry with `Authorization: ApiKey <credentials>`, but the key is read only from `X-API-Key`, and `test_the_key_is_read_only_from_x_api_key` pins `Authorization: ApiKey <key>` to `401`. The departure is set by ADR-0009 and the ticket; the README and OpenAPI point clients at the header, so normal use is unaffected.

**Suggestion**: optionally add an auth-param (`ApiKey header="X-API-Key"`), or one line in ADR-0009 noting the non-standard use.

---

### `app/config.py:18` — Regex constant named `API_KEY` reads like a key
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality, standards

🔵 **Code Quality / Standards**

`API_KEY = re.compile(r"[!-~]+")` is a pattern, but sits next to `API_KEY_HEADER` and `api_keys`; the module's other pattern check (`_require_sha256`) is inline.

**Suggestion**: rename to `API_KEY_PATTERN`, or inline it.

---

### `app/api/errors.py:96-97` — Documented 401 omits the `WWW-Authenticate` header
**Severity**: suggestion | **Confidence**: medium | **Lens**: standards

🔵 **Standards**

Every 401 carries `WWW-Authenticate: ApiKey`, as RFC 9110 requires, but the OpenAPI response declares only the body. 0028 likewise leaves `Allow` on 405 undocumented.

**Suggestion**: add `"headers": {"WWW-Authenticate": {"schema": {"type": "string", "const": "ApiKey"}}}` to the 401, or accept the gap knowingly.

---

### `tests/unit/test_dependencies.py:11-14` — Two-key settings fixture duplicated across modules
**Severity**: suggestion | **Confidence**: high | **Lens**: code-quality, test-coverage

🔵 **Code Quality / Test Coverage**

The set-`API_KEYS`-to-`",".join(TEST_API_KEYS)`-then-`Settings()` setup is in `test_dependencies.py`, in `test_auth.py`'s `settings` override and inline in `test_redaction.py`. Step 3 will likely add a fourth.

**Suggestion**: a shared `two_key_settings` fixture in `tests/conftest.py` next to `TEST_API_KEYS`.

---

### `tests/component/test_auth.py:89` — The `lower-case-name` case can't fail on its own
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

🔵 **Test Coverage**

`httpx.ASGITransport` lowercases header names when it builds the ASGI scope, so `{"x-api-key": ...}` reaches the app exactly as `{"X-API-Key": ...}` does; the case repeats `first`.

**Suggestion**: drop it, or rename the id so readers know the transport normalises it.

## Per-Lens Results

### Architecture

**Summary**: The business-router design is sound: one router per app carries `require_api_key`, routes on it can't opt out, and dependencies point one way (`config` <- `api.dependencies` <- `main`). The design doc and ADR-0009 match the code. The gap is that "secured unless put on the app" is a convention no test enforces.

**Comments**: `app/main.py:45-48` (minor; merged into the opt-in theme), `app/api/errors.py:96-97` (suggestion; merged into the duplicated-detail minor).

**General Findings**: state in design 8.4 that business routers register only through `BUSINESS_ROUTERS` (suggestion).

### Code Quality

**Summary**: Small and readable; follows the `LOG_REDACT_FIELDS`, `steps=STEPS` and `document_problems` patterns. Only minor maintainability points.

**Comments**: `app/api/dependencies.py:26-28` (minor), `app/config.py:18` (suggestion), `tests/unit/test_dependencies.py:11-14` (suggestion).

### Test Coverage

**Summary**: Every acceptance criterion has a test that fails if it breaks; the core mutations are caught; assertions check whole contracts. Gaps are about the future and small duplication.

**Comments**: `tests/component/test_app.py:28-32` (minor; merged into the opt-in theme), `tests/component/test_auth.py:134-140` (minor; merged into the README 401 minor), `tests/unit/test_dependencies.py:11-14` (suggestion), `tests/component/test_auth.py:89` (suggestion).

### Correctness

**Summary**: Correct for every input that reaches it through the environment. Latin-1 encoding can't fail; a missing or empty header never matches; every key is compared; router wiring keeps app routes open; `up: .env` never overwrites. Every acceptance criterion is met.

**Comments**: `app/config.py:57-58` (minor), `README.md:183-185` (minor; merged into the README 401 minor).

**General Findings**: acceptance criteria traced to the code; none broken.

### Security

**Summary**: No exploitable way past the key check and no key leak in a normal run. Remaining items are hardening: the empty-key rule only on the env path, the working placeholder, open-by-default routing, and the pre-auth body parse.

**Comments**: `app/config.py:57-58` (minor), `app/main.py:45-48` (minor), `README.md:182-184` (minor; pre-auth body read).

**General Findings**: `.env.example` placeholder accepted as a working key (minor).

### Standards

**Summary**: The 401 follows RFC 9110 (always a challenge) and RFC 9457 through 0028's handler; the OpenAPI scheme is right; `API_KEYS` copies 0026's pattern; no code comments; validations recorded.

**Comments**: `app/config.py:18` (suggestion), `app/api/errors.py:96-97` (suggestion), `app/api/dependencies.py:26-28` (minor, low confidence; anchored by the agent at 137-139, outside the 28-line file, and moved to the `raise`).

### Documentation

**Summary**: Almost every claim holds against the code: the error names `api_keys`, the header and setting are always redacted, the Make descriptions match the recipes, the validation record's counts and line numbers are right, and the plan's checkboxes match the evidence.

**Comments**: `meta/research/2026-12-01-search-api-architecture.md:768-770` (minor; re-anchored to 768-772), `README.md:182-184` (minor).

**General Findings**: README doesn't say the `.env.example` placeholder is accepted as a key (minor; merged with security's).
