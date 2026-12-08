---
date: "2026-12-07T21:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0026-log-redaction"
pr_number: 0026
pr_title: "Log Redaction"
review_number: 1
verdict: COMMENT
lenses: [security, correctness, test-coverage, code-quality, architecture, documentation]
status: complete
---

## Code Review: 0026 - Log Redaction

**Verdict:** COMMENT (no critical findings; 9 major, 11 minor, 6 suggestions)

The design is right, and so is most of the implementation. One `RedactionFilter` sits on the root handler. It renders the message, exception and stack text itself, scrubs them, and returns a redacted copy (Python 3.12), so the formatter only sees clean text and caplog and the caller's `extra` keep the originals. It fails closed with a fixed line and never raises. API key names are forced to `redact`, and settings errors no longer echo input (`hide_input_in_errors`). `make check` passes on the branch: lint, mypy, 316 tests and 100% coverage.

The weak spot is coverage of the inputs that matter. A probe run in the tools container against the real `json_handler` with the default fields leaked data in 15 of 16 shapes; the 16th, a dict with a bytes key, lost the line instead. These need no exotic call sites:
- a dataclass, an exception or a pydantic model in `extra`;
- `full_name`, `embedding_chunks` and highlight keys such as `email.parts`;
- a percent-encoded email (`q=zelda%40ex.com`);
- a 16-digit card number and `tel:+41441234567`;
- a lowercase IBAN and an email with a non-ASCII character;
- `http://svc:s3cret@ollama:11434`;
- ASGI header pairs (the API key comes out base64-encoded) and a dict message with `api_key`;
- `authorization`, and an email under a context key that isn't on the list.

The README and design 6.5 also promise more than the patterns do ("any run of 9 or more digits"; "removed from every log line").

Standards, usability, performance, database, compatibility, portability and safety were skipped: no public API, no hot path, no database and no deployment change. Naming and conventions are covered by code quality.

### Cross-Cutting Themes

- **Free-text patterns match less than the docs say** (flagged by: security, correctness, documentation, test-coverage). PHONE matches only 9 to 15 digits and never starts after `:` or `/`. EMAIL needs a literal `@` and ASCII characters. IBAN is upper case only. The README (line 111-113), design 6.5 (line 1018-1024) and the plan's claim that uvicorn's access line is masked until 0027 all overstate this, and no test covers the boundaries.
- **The walk sees only plain dicts, lists, tuples and sets with str keys** (flagged by: security, correctness). python-json-logger serialises everything else after the filter has run: `dataclasses.asdict`, `"Type: str(exc)"`, `str(model)` and base64 for bytes. So those values get past both the key rules and the pattern net. Header pairs and a dict passed as the message get past the always-redacted API key rule.
- **Fail-closed is safe but opaque** (flagged by: architecture, code-quality, test-coverage). The fixed line says nothing about why redaction failed. Its most dangerous variant, a record carrying `exc_info` or `stack_info`, is untested.
- **The hash-key rule and name normalisation live in both `config.py` and the filter** (flagged by: architecture, code-quality).

### Tradeoff Analysis

- **Coverage vs false positives**: security wants the pattern net applied to context strings. The design leaves it off so that digit-only IDs aren't redacted as phone numbers. Recommendation: apply EMAIL and IBAN, which rarely give false positives, to context strings, and leave PHONE out.
- **Default list breadth vs debuggability**: adding `full_name`, `embedding_chunks`, `query` and `query_text`, and matching dotted keys by their first segment, makes logged hits and query bodies safe by default. It costs a little visibility while tuning relevance, which `LOG_REDACT_FIELDS` can already restore on purpose.

### Strengths

- ✅ The filter renders `getMessage()`, `formatException()` and the stack itself, and passes the formatter `exc_info=None` with a scrubbed `exc_text`. This closes the 0025 gap where tracebacks were rendered after filters, uvicorn's text tracebacks included.
- ✅ It works on a `copy.copy` of the record and rebuilds the containers. The caller's `extra` and other handlers (caplog) are untouched, and a test pins this.
- ✅ It fails closed with no context, exception or stack, and never raises. Format errors and recursion in cyclic context are both caught.
- ✅ The API key names are forced to `redact` whatever `LOG_REDACT_FIELDS` says. Hashing uses keyed HMAC-SHA256, so tokens for emails can't be reversed with a dictionary.
- ✅ The settings parser is strict: blank names, trailing commas, unknown strategies and duplicates are rejected. The `hash` key check reads `info.data` after the field list, `validate_default=True` checks a missing key, and `hide_input_in_errors` covers the path the filter can't reach.
- ✅ `configure_logging` takes the filter as an argument, `setup.py` never imports `redaction.py`, and `RESERVED_ATTRS` is shared by the formatter and the filter.
- ✅ The tests are strong. They assert that the raw value is absent from the whole serialised line, compare against an independently computed HMAC, include false-positive cases (UUIDs, timestamps, IP:port, SHA-256), and check the error `loc` without the value for every validator type.
- ✅ README, `.env.example`, design 6.7 and `DEFAULT_REDACT_FIELDS` agree, and a test keeps `.env.example` in step. The validation record shows before and after runs on the real process.

### General Findings

- 🔵 **Security** (minor): string values under keys that aren't on the list are never pattern-scanned. The probe showed `extra={"detail": "failed for zelda@ex.com"}` written as is. This is documented, to protect numeric IDs. Consider running EMAIL and IBAN, but not PHONE, on context strings.
- 🔵 **Test Coverage** (suggestion): two documented boundaries have no test. One is a bare run of 9 or more digits in text. The other is that context strings are not scanned, for example a digit-only `request_id` is kept.

---
*Review generated by /review-pr*

## Inline Comments

### `app/logging/redaction.py:64-69` — Dataclasses, exceptions and pydantic models in `extra` get past both layers
**Severity**: major | **Confidence**: high | **Lens**: security (correctness)

🟡 **Security**

`walk` returns any value that isn't a Mapping, list, tuple or set unchanged. python-json-logger then serialises it after the filter has run. The probe showed what comes out:
- dataclass: `"client": {"first_name": "Zelda", "email": "zelda@ex.com"}`;
- exception: `"error": "ValueError: zelda@ex.com"`;
- pydantic model: `"client": "first_name='Zelda' email='zelda@ex.com'"`.

These are context values, so the pattern net never sees them. Design 6.5 mentions pydantic models only as a call-site convention, which goes against "no call site has to remember to redact". `extra={"error": exc}` is a common idiom, and an opensearch-py `RequestError` carries the query body.

**Suggestion**: Normalise before walking. Use `dataclasses.asdict` for dataclasses and `model_dump()` for pydantic models. Turn anything that isn't str, int, float, bool or None into `scrub(str(value))`, or fail closed for it. Add a test for each of the three shapes.

---

### `app/config.py:74-76` — The default list leaves out personal-data keys the system actually uses
**Severity**: major | **Confidence**: medium | **Lens**: security

🟡 **Security**

Keys must match exactly after lower-casing and `-`→`_`. Several keys that carry personal data are missing:
- `full_name` (the clients mapping's `copy_to` field) and `embedding_chunks` (document text) aren't in the default list;
- dotted highlight and explain keys (`email.parts`, `first_name.prefix`, `full_name.trigram`) don't match their base names;
- the query DSL carries the user's `q` under `query` (`multi_match`) and `query_text` (`neural`).

The probe wrote `{"full_name": "Zelda Z", "embedding_chunks": ["Zelda text"]}` and `{"email.parts": ["<em>zelda</em>"]}` in full.

**Suggestion**: Add `full_name`, `embedding_chunks`, `query` and `query_text` to the default. In `field_key`, match the part before the first `.`. Add a test that logs a realistic OpenSearch hit or highlight dict.

---

### `app/logging/redaction.py:20-22` — Credentials in a URL with a dotless host get past the pattern net
**Severity**: major | **Confidence**: high | **Lens**: security

🟡 **Security**

EMAIL needs a dotted TLD, so userinfo on a single-label Docker host is never matched. The probe wrote `http://svc:s3cret@ollama:11434` unchanged. `OLLAMA_URL` and `OPENSEARCH_URL` with userinfo pass `_require_http_url`, and the startup check puts the URL into `StartupCheckError`, which uvicorn logs as text. The plan's check used `ollama.invalid`, which has a TLD.

**Suggestion**: Add a userinfo pattern to `scrub`, for example `(?<=://)[^/@\s]+@` → `[REDACTED]@`. Or reject userinfo in `_require_http_url`. Test with `http://u:p@ollama:11434`.

---

### `app/logging/redaction.py:32-34` — Percent-encoded emails in uvicorn's access line aren't masked
**Severity**: major | **Confidence**: high | **Lens**: correctness (security)

🟡 **Correctness**

`scrub` matches only a literal `@`. httpx `params=`, `encodeURIComponent` and form posts send `q=jane.doe%40neviswealth.com`, which uvicorn's access line copies unchanged. The probe wrote `GET /search?q=zelda%40ex.com` unchanged. The plan says emails on the access line are masked until 0027 turns that line off. That holds only for clients that send a raw `@`, such as the curl used in the validation.

**Suggestion**: Scrub `urllib.parse.unquote_plus(text)` when the text contains `%` or `+`, or accept `(?:@|%40)` in EMAIL. Add an access-line test with an encoded email.

---

### `app/logging/redaction.py:24` — PHONE misses runs of 16 or more digits and numbers after `:` or `/`
**Severity**: major | **Confidence**: high | **Lens**: correctness (security)

🟡 **Correctness**

`\d(?:[ /()-]{0,2}\d){8,14}` matches 9 to 15 digits. The lookarounds forbid touching another digit, so a run of 16 or more matches nowhere: the probe wrote `card 4111111111111111` in full. The lookbehind `(?<![\w+/.:-])` rejects any start after `:` or `/`: `tel:+41441234567`, `phone:+41 44 …` and `/clients/0441234567` pass, and an encoded `%2B41…` passes too.

**Suggestion**: Make the run unbounded (`{8,}`) or add a `\b\d{9,}\b` pass. Allow a `+`-prefixed number after `:`, `/` or `=`. Add cases for 16 digits and `tel:+41…`.

---

### `README.md:111-113` — "Any run of 9 or more digits" isn't what the pattern does
**Severity**: major | **Confidence**: high | **Lens**: documentation

🟡 **Documentation**

The README says phone-like numbers "including any run of 9 or more digits" are replaced. A run of 16 or more, such as a card number, is logged in full (see the PHONE finding). The sentence also says emails are "replaced", but they are masked.

**Suggestion**: Fix the pattern and keep the wording, or narrow the wording to "9 to 15 digits". In either case, make it say emails are masked.

---

### `meta/research/2026-12-01-search-api-architecture.md:1018-1024` — Design 6.5 repeats the claim
**Severity**: major | **Confidence**: high | **Lens**: documentation

🟡 **Documentation**

"Any run of 9 or more digits counts as phone-like" was introduced in this PR. The approved plan said 9-15. IBAN matching is also upper case only, which the design doesn't say. Later tickets (0027) rely on the safety net described here.

**Suggestion**: Make the design match the code, or change the patterns to match the design.

---

### `app/logging/redaction.py:16, 64-74` — An API key can get past the always-redacted rule
**Severity**: major | **Confidence**: high | **Lens**: security (correctness)

🟡 **Security**

AC5 says a record carrying an API key doesn't show it "under any configuration". Key matching only happens on Mapping keys, after `str(key)`. The probe found these gaps:
- ASGI headers (`[(b"x-api-key", b"SECRETKEY")]`, also `request.headers.raw`) are walked as plain lists. python-json-logger then writes the key base64-encoded (`"U0VDUkVUS0VZ"`), which decodes trivially.
- A dict passed as the message (`logger.info({"api_key": ...})`, an idiom python-json-logger supports) is turned into its repr in `event`, with the key in clear.
- A dict with a bytes key (`{b"x-api-key": ...}`) doesn't match, since `str(b"x-api-key")` is `"b'x-api-key'"`. The formatter then raises `TypeError` after the filter has run. The line is lost and `--- Logging error ---` goes to stderr, so this isn't the fail-closed path.
- `authorization`, `cookie`, `password`, `token` and `apikey` aren't covered by the always-redacted rule.

**Suggestion**: Decode bytes keys before `field_key`. Treat a 2-tuple whose first item is str or bytes as a (name, value) pair. When `record.msg` is a Mapping, walk it instead of rendering it. Add the common credential names to `ALWAYS_REDACTED`.

---

### `app/logging/redaction.py:87-93` — The fail-closed path isn't tested with an exception or a stack
**Severity**: major | **Confidence**: high | **Lens**: test-coverage

🟡 **Test Coverage**

`unredactable()` clears `exc_info`, `exc_text` and `stack_info`, but the only test that reaches it logs without an exception. If that line were deleted, no test would fail, and `logger.exception("Client %d", email)` in an `except` block would write the raw traceback.

**Suggestion**: Add a case that raises `ValueError(EMAIL)` and calls `logger.exception("Client %d", EMAIL, stack_info=True)`. Assert there is no `exception` or `stack_info` key and the email isn't in the text.

---

### `app/logging/redaction.py:20-23` — EMAIL and IBAN miss non-ASCII and lowercase forms
**Severity**: minor | **Confidence**: high | **Lens**: correctness (security)

🔵 **Correctness**

The EMAIL character classes are ASCII only, but `\b` is Unicode-aware. In the probe, `müller@ex.ch` came out unmasked, and `josé@…` and IDN domains fail the same way. IBAN needs `[A-Z]`, so `ch9300762011623852957` passes whole. PHONE can't start after the `h` either.

**Suggestion**: Use `[\w.%+-]` and `[\w-]` in EMAIL. Compile IBAN with `re.IGNORECASE`. Add tests.

---

### `app/logging/redaction.py:77-82` — The hash isn't stable for sets, and mixed-type keys drop the line
**Severity**: minor | **Confidence**: medium | **Lens**: correctness

🔵 **Correctness**

`json.dumps(..., default=str, sort_keys=True)` turns a set into `str(set)`, whose order depends on `PYTHONHASHSEED`, so tokens differ across restarts. A dict with mixed key types makes `sort_keys` raise, and the whole record becomes the unredactable line.

**Suggestion**: Canonicalise first: sets become sorted lists, keys become `str`.

---

### `app/config.py:16` — Config now depends on the logging implementation
**Severity**: minor | **Confidence**: high | **Lens**: architecture

🔵 **Architecture**

`config.py`, which every component imports, now imports `app.logging.redaction`, and through it `setup.py` and python-json-logger, only for `Strategy`, `STRATEGIES` and `field_key`. In the other direction, `RedactionFilter` takes pydantic's `SecretStr`.

**Suggestion**: Move the shared names into a leaf module (for example `app/logging/fields.py`). Optionally, unwrap the key in `asgi.py`.

---

### `app/logging/setup.py:23-27` — Redaction is tied to one handler, not to the root
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

🔵 **Architecture**

The filter is on the stdout handler and returns a copy. Any handler added to the root later (OTLP, file, Sentry) gets the unredacted record, and nothing enforces the guarantee in design 6.5.

**Suggestion**: Make `configure_logging` the only place outputs are attached, or add a test that every root handler carries a `RedactionFilter`. Note the constraint in 6.5.

---

### `app/logging/redaction.py:45-49, 87-93` — The fail-closed line hides why redaction failed
**Severity**: minor | **Confidence**: medium | **Lens**: architecture, code-quality

🔵 **Architecture / Code Quality**

`except Exception` gives an identical fixed line for a format mismatch, a recursion error or a bug in the filter, which makes failures hard to trace (in the spirit of ADR-0008).

**Suggestion**: Add data-free details: `redaction_error = type(error).__name__`, plus the record's `module`, `funcName` and `lineno`.

---

### `app/logging/redaction.py:67` — Tuple and set context values are walked but never tested
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

Every test uses lists. If `tuple` were dropped from the `isinstance` check, the change would not be caught.

**Suggestion**: Add `extra={"documents": ({"title": "Passport scan"},)}` and assert the title is redacted.

---

### `app/asgi.py:7-10` — The HMAC key's wiring from settings to the filter isn't tested
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

🔵 **Test Coverage**

The asgi tests cover a redact-only list and `hash` without a key, but not `hash` with a key. Passing `None` or the wrong key here would only show up in the manual Phase 3 commands.

**Suggestion**: Add a test that sets `LOG_REDACT_FIELDS=email:hash` and `LOG_REDACT_HMAC_KEY=k`, imports `app.asgi` fresh, and compares the token with an HMAC computed independently.

---

### `tests/unit/test_redaction.py:138-148` — The list-hash test checks neither absence nor distinctness
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

The test doesn't assert that `social.example` is absent, or that a different list gives a different token. There is also no dict-order case, so removing `sort_keys=True` would pass.

**Suggestion**: Add those assertions and an `{"a":1,"b":2}` vs `{"b":2,"a":1}` case.

---

### `README.md:111` — The always-redacted names leave out `api_key`
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**

The code redacts `x_api_key`, `api_key` and `api_keys`. The README and design 6.5 mention only the header and `api_keys`.

**Suggestion**: List all three names and say that matching is by key name, in any case, with `-` read as `_`.

---

### `README.md:95-96` — The opening sentence promises more than the filter does
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

🔵 **Documentation**

"Personal data and secrets are removed from every log line" reads as a guarantee. The plan itself excludes names in the access line's query string until 0027, and the findings above show more gaps.

**Suggestion**: Describe the mechanism ("every log line passes through a redaction filter that…") and mention the known gap.

---

### `app/logging/redaction.py:51-96` — Internal helpers are public and have generic names
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

🔵 **Code Quality**

`field`, `apply`, `walk`, `redacted` and `context` are public, and their generic names are the only documentation under the no-comments rule.

**Suggestion**: Prefix them with `_` and use more specific names (`_redact_keyed`, `_apply_strategy`, `_context_fields`).

---

### `app/logging/redaction.py:38-43` — The hash-key rule and normalisation are duplicated in config and the filter
**Severity**: suggestion | **Confidence**: medium | **Lens**: architecture, code-quality

🔵 **Architecture / Code Quality**

`Settings._key_for_hash` and `RedactionFilter.__init__` check the same rule with different messages, and `field_key` runs in both places.

**Suggestion**: Share one helper (for example `needs_hmac_key(fields)`), or state explicitly that the filter's check is a guard for direct callers.

---

### `app/logging/redaction.py:20-25` — The dense regexes and `TRACEBACKS` are hard to read without comments
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

🔵 **Code Quality**

The PHONE lookarounds encode deliberate exclusions (IPv4, ports) that only the plan explains.

**Suggestion**: Build the patterns from named parts, and rename `TRACEBACKS` to something like `EXCEPTION_RENDERER`.

---

### `app/logging/redaction.py:16` — The API key names are hard-coded in the logging module
**Severity**: suggestion | **Confidence**: medium | **Lens**: architecture

🔵 **Architecture**

The header name and the settings name belong to the auth work in 0029.

**Suggestion**: When 0029 lands, define them once and build `ALWAYS_REDACTED` from them. A follow-up on 0029 is enough for now.

---

### `tests/unit/test_redaction.py:302` — The `api_keys: mask` case can't tell mask from redact
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

🔵 **Test Coverage**

The value is a list, and `mask` turns any non-email into `[REDACTED]`, so this case would pass even without the override.

**Suggestion**: Configure `hash` for all three names, or give the masked key a value shaped like an email.

## Per-Lens Results

### Security

**Summary**: The structure is sound: the filter sits on the root handler, renders text itself, works on a copy, fails closed, always redacts the API key names and hides settings input. The real gaps are coverage: dotless-host userinfo, non-plain objects in `extra`, missing default keys, encoding and case gaps in the patterns, and a narrow always-redacted set.

**Comments**: `app/logging/redaction.py:20-22` (major, high) userinfo on a dotless host; `app/logging/redaction.py:64-69` (major, high) objects in `extra`; `app/config.py:74-76` (major, medium) missing default keys; `app/logging/redaction.py:23-24` (minor, high) percent-encoding, lowercase IBANs, `tel:`; `app/logging/redaction.py:16` (minor, medium) narrow always-redacted set, bytes keys, header lists.

**General Findings**: context strings are never pattern-scanned (minor).

### Correctness

**Summary**: The core is sound: copy semantics, fail-closed, `exc_info`/`exc_text` order, and the validator order. The gaps are in what the patterns and the key walk actually match.

**Comments**: `app/logging/redaction.py:32-34` (major, high) percent-encoded emails; `app/logging/redaction.py:24` (major, high) PHONE range and prefixes; `app/logging/redaction.py:20-22` (minor, high) non-ASCII emails; `app/logging/redaction.py:23` (minor, medium) lowercase IBAN; `app/logging/redaction.py:53` (minor, medium) dict message; `app/logging/redaction.py:64-74` (minor, medium) header lists and bytes keys; `app/logging/redaction.py:77-82` (minor, medium) set hashing.

**General Findings**: documented pattern coverage is broader than what the patterns match (minor).

### Test Coverage

**Summary**: Strong. Every AC has a test through the real handler and formatter, and assertions cover the whole line. The gaps are fail-closed with an exception, tuples, the asgi key wiring, and some weak assertions.

**Comments**: `app/logging/redaction.py:87-93` (major, high); `app/logging/redaction.py:67` (minor, high); `app/asgi.py:7-10` (minor, medium); `tests/unit/test_redaction.py:138-148` (minor, high); `tests/unit/test_redaction.py:302` (suggestion, medium).

**General Findings**: two documented pattern boundaries have no test (suggestion).

### Code Quality

**Summary**: Small, well-factored and easy to test, with the filter injected and pure parsing helpers. The broad catch drops the cause of a failure.

**Comments**: `app/logging/redaction.py:45-49` (minor, medium); `app/logging/redaction.py:51-96` (suggestion, medium); `app/logging/redaction.py:38-43` (suggestion, low); `app/logging/redaction.py:20-25` (suggestion, low).

**General Findings**: none.

### Architecture

**Summary**: Structurally sound: the filter is injected at the composition root, there is no import cycle, and `RESERVED_ATTRS` is shared. Costs: `config.py` now depends on logging, redaction is tied to one handler, and the rules are checked in two places.

**Comments**: `app/config.py:16` (minor, high); `app/logging/setup.py:23-27` (minor, medium); `app/logging/redaction.py:87-93` (minor, medium); `app/logging/redaction.py:16` (suggestion, medium); `app/logging/redaction.py:38-42` (suggestion, medium).

**General Findings**: none.

### Documentation

**Summary**: Most docs match the code (defaults, format, strategies, fail-closed, validation record). The "9 or more digits" claim is wrong, `api_key` isn't listed, and the README's opening overpromises.

**Comments**: `README.md:111-113` (major, high); `meta/research/2026-12-01-search-api-architecture.md:1018-1024` (major, high); `README.md:111` (minor, high); `README.md:95-96` (minor, medium).

**General Findings**: none.
