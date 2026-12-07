---
date: "2026-12-07T21:30:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0026-log-redaction"
pr_number: 0026
pr_title: "Log Redaction"
review_number: 2
verdict: COMMENT
lenses: [security, correctness, test-coverage, code-quality, architecture, documentation]
status: complete
---

## Code Review: 0026 - Log Redaction (round 2)

**Verdict:** COMMENT (no critical findings; 3 major, 22 minor, 7 suggestions)

Round 1's nine majors are resolved. The round 1 probe was re-run against the branch, and 14 of its 16 shapes now come out clean. The two left are a lower-case IBAN and an email with a non-ASCII character, which the validation record lists as left for later. The filter now always gives the formatter plain JSON-safe data: dicts with str keys, lists, str, numbers, dates and None. That removes the base64, `asdict`, model repr and bytes-key `TypeError` routes round 1 found. `make check` passes: lint, mypy, 338 tests and 100% coverage.

The fixes leave one way for a credential to get through, and they add a fair amount of false redaction:
- **Leak**: message args are never walked by key, so an API key passed as `%s` is written in clear. That is the same bypass round 1 closed for dict messages, this time through `record.args`.
- **False redaction**: the unbounded PHONE pattern now runs on every message and context string. The round 2 probe redacted `took %d ns` with 123456789, `indexed 1000000000 docs`, `ports 9200 9300 5601` (three ports joined into one match), `batch 20261207 103000`, the string `"1733600000000"`, `task nodeAbc:123456789`, and `Decimal("1234567890")`. Several smaller rules also alter ordinary values: any `(str, x)` tuple is read as a pair, scrubbed dict keys can collide, USERINFO can run past the URL, and IBAN can run into following words. No test pins ordinary context values as kept.
- **Docs**: the plan still describes the behaviour from before the review.

Standards, usability, performance, database, compatibility, portability and safety were skipped, as in round 1.

### Round 1 majors

| Round 1 finding | Status |
|---|---|
| Dataclasses, exceptions, pydantic models in `extra` | Resolved (probe: masked/redacted) |
| Default list misses `full_name`, `embedding_chunks`, dotted keys, query keys | Resolved |
| Credentials in a URL with a dotless host | Resolved (`http://[REDACTED]@ollama:11434`) |
| Percent-encoded emails | Resolved for `%40`. Encoded phone separators are still missed (minor below) |
| PHONE misses 16+ digits and `tel:+` | Resolved. The unbounded run now over-redacts (major below) |
| README "any run of 9 or more digits" | Resolved |
| Design 6.5 repeats the claim | Resolved |
| API key bypasses (header pairs, dict msg, bytes keys, credential names) | Mostly resolved. Format args are a new route (major below), and names must still match exactly (minor) |
| Fail-closed path not tested with an exception or a stack | Resolved, with a mutation check in the validation record |

### Cross-Cutting Themes

- **Message args bypass the key rules** (flagged by: security, correctness). Both lenses traced the same gap independently, and the probe confirmed it: `logger.info("Headers %s", {"X-API-Key": k})` and `logger.info("Login %(user)s %(token)s", {...})` write the key in clear.
- **The pattern net now redacts ordinary content** (flagged by: correctness, test-coverage, documentation, architecture). This is the unbounded PHONE, IBAN overrun, USERINFO overrun and the `str()` fallback for Decimal and Enum. Meanwhile, the README and design say "numbers logged as numbers are kept", and no test pins ordinary context values as kept.
- **The 2-tuple pair heuristic** (flagged by: correctness, code-quality, security, test-coverage). It is too broad, because `("first_name", "asc")` becomes `["first_name", "[REDACTED]"]`. It is also too narrow, because a list pair `[["x-api-key", k]]` leaks. It works only because of where it sits in `walk`, and only bytes pairs are tested.
- **Round 1 minors carried over without a record** (flagged by: architecture, code-quality, test-coverage). Several round 1 minors are still open with no decision recorded: config depends on logging, the filter sits on one handler, the fail-closed line is opaque, the set hash isn't stable, the asgi HMAC wiring is untested, the list-hash assertions are weak, and the `api_keys: mask` case can't tell mask from redact.

### Tradeoff Analysis

- **Coverage vs false positives**: round 1 recommended EMAIL and IBAN, not PHONE, on context strings. Round 2 applied all of them and made PHONE unbounded. That closed the card number and `tel:` leaks, at the cost of durations, counts, epoch strings and grouped small numbers. Recommendation: keep PHONE unbounded but stop it joining space-separated groups of four digits or fewer unless the number starts with `+` or `0`. Or accept the cost and narrow the README to say so. In either case, pin the chosen behaviour with tests.

### Strengths

- ✅ Every round 1 major is resolved, and the round 1 probe confirms it.
- ✅ The filter now writes only plain JSON-safe data, so python-json-logger has nothing left to serialise after it.
- ✅ A pydantic model is walked with `dict(model)`, so a `SecretStr` field comes out as `**********`.
- ✅ `scrub` is idempotent, so walking a dict message and then scrubbing `getMessage()` is safe. `args=()` is set after rendering, so the text is never formatted twice.
- ✅ The PHONE lookarounds still keep UUIDs, ISO timestamps with 9 fractional digits, IP:port, floats and hex hashes.
- ✅ The tests are strong where they exist. The fail-closed test covers an exception and a stack, the credential tests assert that the base64 forms are absent, and each new `walk` branch has an exact expected value.
- ✅ The README, design 6.5/6.7, `.env.example` and `DEFAULT_REDACT_FIELDS` agree, and the regex descriptions match the code character by character.

### General Findings

- 🔵 **Test Coverage** (minor): four round 1 test minors have no recorded decision: the set half of tuple/set, the asgi HMAC wiring, the list-hash assertions and the `api_keys: mask` case. Fix them or record them as accepted.
- 🔵 **Security** (suggestion): header pairs held in two-item lists aren't recognised (see the pair-rule finding).
- 🔵 **Documentation** (suggestion): the plan's front matter still says `status: approved`. Completed plans such as 0021 use `complete`.

---
*Review generated by /review-pr*

## Inline Comments

### `app/logging/redaction.py:70-71` — Message args are never walked, so an API key passed as `%s` is written in clear
**Severity**: major | **Confidence**: high | **Lens**: security, correctness

🟡 **Security / Correctness**

`redacted()` walks `record.msg` when it isn't a str, but `record.args` goes straight into `getMessage()` and is only pattern-scanned afterwards. `LogRecord` unwraps a single Mapping argument into `args`. The probe wrote:
- `logger.info("Headers %s", {"X-API-Key": "SECRETKEY"})` gives `"Headers {'X-API-Key': 'SECRETKEY'}"`;
- `logger.info("Login %(user)s %(token)s", {"user": "u", "token": "SECRETKEY"})` gives `"Login u SECRETKEY"`;
- `logger.info("Updated %s", client_model)` writes the model's fields by name.

This breaks AC5 ("under any configuration") for the most common way of logging an object.

**Suggestion**: Walk the args before formatting, one at a time, so the pair rule doesn't catch a two-arg tuple:
```python
if isinstance(record.args, Mapping):
    clean.args = self.walk(record.args)
elif record.args:
    clean.args = tuple(self.walk(arg) for arg in record.args)
```
ints and floats pass through, so `%d` still works. A redacted value under `%d` raises and fails closed. Add tests for a positional dict and a named mapping that holds `token`.

---

### `app/logging/redaction.py:41` / `tests/unit/test_redaction.py:336` — The unbounded PHONE redacts ordinary numbers, and nothing pins what's kept
**Severity**: major | **Confidence**: high | **Lens**: correctness, test-coverage

🟡 **Correctness**

`\d(?:[ /()-]{0,2}\d){8,}` now runs on every message and context string, with no upper bound. The round 2 probe redacted:
- `took %d ns` with 123456789, because `%d` args are text by the time the scrub runs;
- `indexed 1000000000 docs`;
- the string `"1733600000000"` under `at_ms`, while the int is kept;
- `task nodeAbc:123456789 done`, an OpenSearch task id, because `:` isn't in the lookbehind.

Spaces and `/` count as separators, so separate small numbers are joined: `listening on ports 9200 9300 5601` gives `ports [REDACTED]`, and `batch 20261207 103000` gives `batch [REDACTED]`. Durations, counts and correlation IDs disappear, and different values collapse into the same token.

🟡 **Test Coverage**

The "leaves ids and numbers alone" cases go through the message only. The only context values tested as kept are `c-1`, `r-1` and one int. If `float`, `bool`, `date` or `time` were dropped from the pass-through branch (line 85), no test would fail. The tradeoff the design documents (a digit-only string ID of 9 or more digits is redacted, the same number as an int is kept) isn't pinned.

**Suggestion**: Decide on the boundary. For example, don't join groups of 4 digits or fewer with spaces unless the number starts with `+` or `0`, and keep a bare run of 9 or more digits that is followed by a unit (`ms`, `ns`, `docs`, `bytes`). Or accept the cost and correct the docs. Either way, add a parametrised context test that reuses the false-positive strings as `extra` values, add one with `datetime`, `float`, `bool` and `None`, and add `took %d ns` and `ports 9200 9300 5601` to the message cases.

---

### `meta/plans/2026-12-07-0026-log-redaction.md:179-194` — The plan still describes the behaviour from before the review
**Severity**: major | **Confidence**: high | **Lens**: documentation, architecture

🟡 **Documentation**

The round 1 fixes reversed several plan decisions, but the plan wasn't updated, and it has no `## Changes After Review` section (0014 and 0021 have one). The old behaviour is still there in these places:
- "What We're NOT Doing" still says the pattern net doesn't run on context values and that models and dataclasses aren't walked.
- The Overview lists three API key names.
- Key Discoveries (line 142) says 9-15 digits.
- The sketch has `{8,14}` and nine default fields.
- Phase 2 change 6 specifies the README text "any run of 9 or more digits".
- Phase 2 change 7 (line 601) says "patterns run on text, not on context values".

Ticket 0027 builds on this filter and would read the plan as its record.

**Suggestion**: Add a `## Changes After Review` section that lists the reversals and points to the validation's "Review round 1 fixes" section.

---

### `app/logging/redaction.py:95-96` — Any `(str, x)` tuple is read as a key/value pair
**Severity**: minor | **Confidence**: high | **Lens**: correctness, code-quality, security, test-coverage

🔵 **Correctness**

The probe wrote `extra={"sort": ("first_name", "asc"), "fields": ("q", 10)}` as `["first_name", "[REDACTED]"]` and `["q", "[REDACTED]"]`. In the other direction, a pair held in a list, such as `[["x-api-key", "SECRETKEY"]]` (headers after a JSON round trip, or ASGI servers that use lists), is written in clear.

🔵 **Code Quality**: the rule is unnamed under the no-comments rule, and it only works because it comes before the generic sequence branch.

🔵 **Test Coverage**: only bytes pairs are tested. Str pairs, the `value[0]` guard and the `Set` member of the sequence branch aren't exercised.

**Suggestion**: Decide at the sequence level. Treat a list or tuple as headers only when every item is a 2-item list or tuple whose first element is str or bytes. Give the check a name (`is_header_pair`), and add tests for str pairs, `(1, 2)` and a set.

---

### `app/logging/redaction.py:18-31` — Credential names must match exactly
**Severity**: minor | **Confidence**: high | **Lens**: security, documentation

🔵 **Security**

The probe wrote `extra={"access_token": "SECRETKEY"}` in clear. `refresh_token`, `client_secret`, `proxy_authorization` and `passwd` fall through the same way. The README (line 113-117) and design 6.5 say these names are "always redacted", which suggests any credential-like key, but matching is exact. The test's `credentials` dict also never logs `apikey`.

**Suggestion**: Match by term (`token`, `secret`, `password`, `authorization`, `cookie`, `api_key`, a `_key` suffix), or say in the docs that matching is exact. Add `apikey` to the test.

---

### `app/logging/redaction.py:99-101` — Exceptions and unknown objects are only pattern-scanned
**Severity**: minor | **Confidence**: high | **Lens**: security, correctness

🔵 **Security**

`extra={"error": ValueError({"api_key": "SECRETKEY"})}` came out as `"ValueError: {'api_key': 'SECRETKEY'}"`. opensearch-py's `TransportError` keeps request and response bodies in its args. The `str()` fallback also turns `Decimal("1234567890")` into `[REDACTED]`, while the same int is kept, and writes an `Enum` as `Status.ACTIVE` instead of its value.

**Suggestion**: For `BaseException`, write the type name plus the walked `value.args`. Walk `value.value` for an `Enum`. Return `Decimal` and `UUID` as text without PHONE.

---

### `app/config.py:36-46` — A configured dotted name is accepted but never matches
**Severity**: minor | **Confidence**: high | **Lens**: security

🔵 **Security**

`_redact_fields` stores `national_id.raw` as given, but `field()` compares only the first part of the record key, so that entry never matches. It fails open, and nothing warns.

**Suggestion**: Reject names that contain `.`, and add a config test.

---

### `app/config.py:96-98` — `LOG_REDACT_HMAC_KEY` has no minimum length
**Severity**: minor | **Confidence**: medium | **Lens**: security

🔵 **Security**

The key `a` is accepted. With low-entropy inputs such as emails and names, a short key can be brute-forced from one known value.

**Suggestion**: Enforce a minimum length (for example 32), and have `make env` generate a key.

---

### `app/logging/redaction.py:41` — URL-encoded phone separators are still missed on the access line
**Severity**: minor | **Confidence**: high | **Lens**: correctness

🔵 **Correctness**

The probe wrote `q=%2B41%2044%20123%2045%2067` and `q=044+123+45+67` unchanged. `%20` and `+` aren't separators.

**Suggestion**: Allow `%20` and `+` as separators, or scrub an `unquote_plus` view of text that contains `%` or `+`. Add an access-line test.

---

### `app/logging/redaction.py:103-105` — Scrubbed dict keys can collide
**Severity**: minor | **Confidence**: high | **Lens**: correctness

🔵 **Correctness**

`{"jane@x.com": "sent", "john@x.com": "bounced"}` came out as `{"j***@x.com": "bounced"}`. Numeric-string keys of 9 or more digits all collapse to `"[REDACTED]"`.

**Suggestion**: When a key changes under scrubbing and collides, keep both entries (for example with a suffix). Add a test.

---

### `app/logging/redaction.py:35` — USERINFO can run past the URL
**Severity**: minor | **Confidence**: high | **Lens**: correctness

🔵 **Correctness**

`{"url":"http://ollama:11434","owner":"jane@x.com"}` came out as `{"url":"http://[REDACTED]@x.com"}`, which loses the host and the `owner` key. Nothing leaks, but the line is mangled.

**Suggestion**: Leave quotes, commas, braces and brackets out of the class: `(?<=://)[^\s/?#"'<>,;{}\[\]]+@`.

---

### `app/logging/redaction.py:40` — IBAN runs into following words and matches upper-case hex IDs
**Severity**: minor | **Confidence**: high | **Lens**: correctness

🔵 **Correctness**

`Paid from CH93 0076 2011 6238 5295 7 EUR` came out as `Paid from [REDACTED]`, losing `EUR`. Now that the net runs on context, `doc_id="AB12CDEF34567890ABCD"` is redacted too.

**Suggestion**: Only allow spaces between groups of four, and add the `EUR` case.

---

### `app/logging/redaction.py:112-118` — A set's hash still depends on `PYTHONHASHSEED` (open since round 1)
**Severity**: minor | **Confidence**: high | **Lens**: correctness, code-quality

🔵 **Correctness**

`apply` hashes the raw value with `json.dumps(default=str)`, not the walked value. A set's order changes between processes, and mixed key types make `sort_keys` raise. A model or dataclass is also hashed by its repr, not its fields.

**Suggestion**: Canonicalise before hashing: sorted lists for sets, `str` keys, and the same normalisation `walk` uses.

---

### `README.md:130` — "Numbers logged as numbers are kept" holds only for int and float in the context
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**

A `%d` message argument, a `Decimal` and an int dict key are all redacted. Design 6.5 (line 1040) makes the same claim.

**Suggestion**: Narrow it: "An `int` or `float` in the context is kept; a number formatted into the message is text." Or fix the code (see the PHONE major).

---

### `meta/plans/2026-12-07-0026-log-redaction.md:653-660` — Phase 3 expects `j***@ollama.invalid`, but the code now gives `[REDACTED]@`
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**

USERINFO now runs before EMAIL. The plan's command 3, the traceback test description (line 435-437) and the validation's Phase 3 "after" still show the email mask.

**Suggestion**: Update the expectation and re-run command 3 under "Review round 1 fixes".

---

### `tests/unit/test_asgi.py:68` — The asgi HMAC key wiring is still untested (open since round 1)
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

Only `hash` without a key is tested.

**Suggestion**: Set `email:hash` and `LOG_REDACT_HMAC_KEY=k`, import `app.asgi` fresh, and compare the token with an independently computed HMAC.

---

### `tests/unit/test_redaction.py:257-267` — The list-hash test still checks neither absence nor distinctness (open since round 1)
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

The test would pass if `apply` returned a constant.

**Suggestion**: Assert that `social.example` is absent, that a different list gives a different token, and that dict order doesn't change the token.

---

### `tests/unit/test_redaction.py:458-475` — The mask overrides can't be told from redact
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

`api_keys: mask` and `token: mask` hold values that aren't emails, so the always-redacted override isn't pinned for `mask`.

**Suggestion**: Give one of them an email-shaped value.

---

### `app/logging/redaction.py:70` — Non-str, non-dict messages are untested
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

🔵 **Test Coverage**

`logger.error(exc)` now writes `event` as `"ValueError: ..."`. A list message becomes a list, and an int message passes through. None of these is pinned.

**Suggestion**: Add a parametrised test with an exception message and an int message.

---

### `app/logging/redaction.py:41` — The 9-digit PHONE boundary isn't pinned
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

The positive cases have 10 or more digits, and the negative case has 8. Changing `{8,}` to `{9,}` would pass. `%2b` in lower case isn't exercised.

**Suggestion**: Add a 9-digit case and a `%2b` case.

---

### `app/logging/redaction.py:62-66` — The fail-closed line gives no cause (open since round 1)
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

🔵 **Architecture**

`walk` has more branches that can raise than in round 1, so this path is more likely to be taken. Once 0027 adds `request_id`, `unredactable` will drop it as well.

**Suggestion**: Add `redaction_error`, `module`, `funcName` and `lineno`, and keep `request_id`.

---

### `app/config.py:16` — Config still depends on the logging implementation (open since round 1)
**Severity**: minor | **Confidence**: high | **Lens**: architecture

🔵 **Architecture**: unchanged. Move `Strategy`, `STRATEGIES` and `field_key` into a leaf module.

---

### `app/logging/setup.py:23-27` — Redaction is still tied to one handler (open since round 1)
**Severity**: minor | **Confidence**: medium | **Lens**: architecture

🔵 **Architecture**: unchanged. Add a test that every root handler carries a `RedactionFilter`.

---

### `README.md:122` — The URL rule covers any userinfo, not only `user:password@`
**Severity**: suggestion | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**: `http://jane.doe@host` also becomes `[REDACTED]@`. Write "A URL's user info (`user@` or `user:password@`)".

---

### `app/logging/redaction.py:82-121` — `walk` does two jobs
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

🔵 **Code Quality**: `walk` turns objects into plain data and also applies the key rules, while `apply` hashes raw values. If the list of types grows, extract a `plain(value)` normaliser and use it in `apply` too.

---

### `app/logging/redaction.py:70-71` — `clean.msg` is assigned twice
**Severity**: suggestion | **Confidence**: high | **Lens**: code-quality

🔵 **Code Quality**: the walked message is stored only so that `getMessage()` can render it. A small `rendered_message(record)` helper would name that step.

---

### `app/logging/redaction.py:62-66` — Fail-closed is triggered only by a format mismatch in tests
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage

🔵 **Test Coverage**: add a cyclic `extra` and an object whose `__str__` raises.

---

### `app/logging/redaction.py:55-60` — The hash-key rule is still checked in both config and the filter (open since round 1)
**Severity**: suggestion | **Confidence**: medium | **Lens**: architecture

🔵 **Architecture**: unchanged.

---

### `app/logging/redaction.py:103-112` — The helpers are public with generic names, now including `entry` (open since round 1)
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

🔵 **Code Quality**: unchanged. Prefix them with `_` and use role names.

## Per-Lens Results

### Security

**Summary**: All round 1 security majors are resolved. One major remains: format args aren't walked, so a credential passed as `%s` leaks. The minors are exact-match credential names, exceptions that are only scanned, dotted configured names and a weak HMAC key.

**Comments**: `app/logging/redaction.py:70-71` (major, high); `app/logging/redaction.py:18-31` (minor, high); `app/logging/redaction.py:99-101` (minor, medium); `app/config.py:36-46` (minor, high); `app/config.py:96-98` (minor, medium).

**General Findings**: header pairs held in lists (suggestion); round 1 status table (merged above).

### Correctness

**Summary**: Both round 1 correctness majors are resolved. The new costs are over-redaction: the unbounded PHONE, key collisions, the pair rule, USERINFO and IBAN overruns, and the `str()` fallback. Positional args leak.

**Comments**: `app/logging/redaction.py:70-71` (major, high); `app/logging/redaction.py:41` (minor, high) unbounded PHONE, raised to major after the probe; `app/logging/redaction.py:41` (minor, high) encoded separators; `app/logging/redaction.py:103-105` (minor, high); `app/logging/redaction.py:95-96` (minor, high); `app/logging/redaction.py:35` (minor, medium); `app/logging/redaction.py:40` (minor, medium); `app/logging/redaction.py:101` (minor, medium); `app/logging/redaction.py:112-118` (minor, high).

**General Findings**: round 1 majors resolved (traced).

### Test Coverage

**Summary**: The round 1 fail-closed major is resolved with mutation evidence, and the new `walk` branches have exact assertions. No test pins that ordinary context values are kept. Four round 1 minors are open.

**Comments**: `tests/unit/test_redaction.py:195-216` (major, medium), merged with the PHONE major; `app/logging/redaction.py:95-98` (minor, high); `tests/unit/test_asgi.py:54-65` (minor, high); `tests/unit/test_redaction.py:257-267` (minor, high); `tests/unit/test_redaction.py:458-475` (minor, high); `app/logging/redaction.py:70-71` (minor, medium); `app/logging/redaction.py:41` (minor, high); `app/logging/redaction.py:62-66` (suggestion, medium).

**General Findings**: round 1 test minors deferred without a record (minor).

### Code Quality

**Summary**: The module is still small. `walk` is at its limit, with an unnamed, order-dependent pair rule.

**Comments**: `app/logging/redaction.py:95-96` (minor, medium); `app/logging/redaction.py:82-121` (suggestion); `app/logging/redaction.py:70-71` (suggestion); `app/logging/redaction.py:103-112` (suggestion).

**General Findings**: none.

### Architecture

**Summary**: The composition root is unchanged and clean. The round 1 minors are all still open, and none of them is worse.

**Comments**: `app/logging/redaction.py:62-66` (minor); `app/logging/redaction.py:55-60` (suggestion); `app/config.py:16` (minor); `app/logging/setup.py:23-27` (minor).

**General Findings**: the plan's scope section is stale (merged into the plan major).

### Documentation

**Summary**: The round 1 doc majors are fixed, and the README, design and `.env.example` match the code. The plan is stale. A few claims are broader than the code.

**Comments**: `meta/plans/2026-12-07-0026-log-redaction.md:179-194` (major, high); `meta/plans/2026-12-07-0026-log-redaction.md:653-660` (minor, high); `README.md:130` (minor, high); `README.md:113-117` (minor, medium); `README.md:122` (suggestion, high).

**General Findings**: plan status in the front matter (suggestion).
