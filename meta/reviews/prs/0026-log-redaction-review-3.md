---
date: "2026-12-07T22:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0026-log-redaction"
pr_number: 0026
pr_title: "Log Redaction"
review_number: 3
verdict: COMMENT
lenses: [security, correctness, test-coverage, code-quality, architecture, documentation]
status: complete
---

## Code Review: 0026 - Log Redaction (round 3)

**Verdict:** COMMENT (no critical findings; 1 major, 14 minor, 5 suggestions)

Round 2's three majors are resolved. Structured message args are walked by key. PHONE needs a `+`, `%2B` or leading `0` prefix, or a North American form. KEPT pins durations, counts, ports, epochs and task IDs, both in the message and in the context. The plan has a correct "Changes After Review" section. `make check` passes: lint, mypy, 403 tests and 100% coverage. The round 3 probe (`probe3.py`) re-ran the round 2 shapes and they all come out right: `Headers {'X-API-Key': '[REDACTED]'}`, `Login u [REDACTED]`, `Sent {'X-API-Key': '[REDACTED]'} to u`, `took 123456789 ns`, `listening on ports 9200 9300 5601`, `task nodeAbc:123456789 done`, `sort: ["first_name", "asc"]`.

The round 2 fixes bring in one new leak. The new CARD pattern takes a following expiry or CVV into its match, Luhn then fails on the longer digit string, and the card is written in clear. The round 2 PHONE pattern used to redact these. Everything else new is minor:
- false redaction from Luhn passing about 1 in 10 grouped 4-digit runs;
- walked args rendering as plain data;
- phone formats the bounded pattern misses;
- the edges of the credential-name rule;
- a few test gaps and unrecorded round 2 minors.

Standards, usability, performance, database, compatibility, portability and safety were skipped, as in rounds 1 and 2.

### Round 2 majors

| Round 2 finding | Status |
|---|---|
| Message args are never walked, so an API key passed as `%s` is written in clear | Resolved. The probe shows the positional dict, the named mapping and a dict among several args redacted. Two bare str args (`"%s: %s", name, value`) are still only pattern-scanned. Nothing in the app does this, so it is minor (below) |
| The unbounded PHONE redacts ordinary numbers, and nothing pins what's kept | Resolved, and pinned in both the message and the context. The new CARD rule brings back a smaller false-positive rate (minor, below) |
| The plan still describes the behaviour from before the review | Resolved. One sub-note in Key Discoveries is incomplete (minor, below) |

### Cross-Cutting Themes

- **CARD is greedy and checks Luhn on one window only** (flagged by: security, correctness). Both lenses traced the same mechanism. Security rated it major and correctness minor. This review rates it major: it is the leak the round 2 fixes introduced, the README promises card redaction, and a card followed by its expiry is the most common way one is written.
- **Luhn false positives** (flagged by: security, correctness). Space- or dash-separated groups of four starting with 2-6 pass Luhn about one time in ten. The probe gives `years [REDACTED]` for `years 2023 2024 2025 2026`. KEPT's `ports 2000 3000 4000 5000` passes only because its Luhn sum happens to be 19.
- **The credential-name rule cuts both ways** (flagged by: security, correctness, test-coverage). Probe: `accessToken` and `secret_key` are kept, while `password_policy` and `next_page_token` are redacted. No test pins either side of the `$` anchor.
- **Round 2 minors with no recorded decision** (flagged by: test-coverage, architecture, code-quality). The validation's "left for later" note covers only probe items. The test and structure minors from round 2 are neither fixed nor recorded.

### Tradeoff Analysis

- **Card coverage vs false positives**: a looser card rule (any 13-19 digit window inside the match) closes the expiry/CVV leak, but it also raises the Luhn false-positive rate on grouped numbers. Recommendation: allow the 1-3 digit tail only with no separator, and in `card()` check Luhn on the 16-digit window (or every window that starts on a group boundary). Pin `years 2023 2024 2025 2026` either way, as a hit or as kept.

### Strengths

- ✅ Message-arg redaction reuses `walk`/`entry`/`field`, so args, context and dict messages share one path. Scalars pass through, so `%d` and `%.3f` still work.
- ✅ `is_header_pair` and `is_credential` give the pair and credential decisions a name and a single home. `("first_name", "asc")` is kept and `[["x-api-key", k]]` is redacted.
- ✅ CARD and PHONE are bounded, with fixed-width lookarounds, so the patterns can't be made to backtrack without limit. The Luhn implementation is correct.
- ✅ uvicorn's access record is unaffected by arg walking: `get_client_addr` returns a formatted string, and the other args are str or int.
- ✅ KEPT runs as message text and as context values, and test_ordinary_values_in_the_context_are_kept asserts the types of the values. The Luhn check, the `(?=0\d)` prefix, the `{8,14}` bounds and the `is_structured` guard each have a test that kills their removal.
- ✅ README, design 6.5/6.7, the plan sketch, `.env.example` and `DEFAULT_REDACT_FIELDS` agree with the code. Every worked example in the docs behaves as stated.

### General Findings

- 🔵 **Correctness** (minor): two bare str args still bypass the key rules. With `logger.debug("%s: %s", name, value)` over headers, the rendered `x-api-key: SECRET` matches no pattern. No call site in the app does this.
- 🔵 **Correctness** (minor): the leading-0 and North American branches still catch some non-phones. The probe gives `GET /exports/[REDACTED]` for `000123456`. `indexed 1 000 000 000 docs` loses its tail, and `delta +123456789` and any `ddd-ddd-dddd` ID are redacted. Add these as KEPT or hit cases to record the choice.
- 🔵 **Test Coverage / Architecture / Code Quality** (minor): round 2 minors were neither fixed nor recorded as accepted:
  - the asgi HMAC wiring;
  - the list-hash assertions;
  - the mask overrides that a test can't tell from redact;
  - non-str messages;
  - the `Set` arm;
  - other fail-closed triggers;
  - the fail-closed line dropping 0027's `request_id`;
  - config depending on the logging implementation;
  - the one-handler filter;
  - the double hash-key check;
  - `walk` doing two jobs;
  - public generic helper names.

  Add a short "Accepted / left for later" list to the validation record or the PR doc.
- 🔵 **Documentation** (suggestion): the plan front matter still says `status: approved` (`meta/plans/2026-12-07-0026-log-redaction.md:6`). This is unchanged from round 2.
- 🔵 **Security** (suggestion): walking `Mapping` args expands a Starlette `Request` into its whole scope, `query_string` included, where there used to be an opaque repr. No call does this today. For 0027, log chosen fields, or walk only plain dicts, dataclasses and models.

---
*Review generated by /review-pr*

## Inline Comments

### `app/logging/redaction.py:41` — CARD's optional tail takes in a following expiry or CVV, Luhn fails, and the card is written in clear
**Severity**: major | **Confidence**: high | **Lens**: security, correctness

🟡 **Security / Correctness**

The tail `(?:[ -]?\d{1,3})?` is greedy and may come after a separator, so a 16-digit card followed by a space and a short number matches as 17-19 digits. `card()` checks Luhn over all of them, fails, and returns the match unchanged. `re.sub` then carries on after the match, so the valid card inside it is never tried, and PHONE skips it because it has no prefix. The round 3 probe wrote all of these unchanged:
- `Card 4111 1111 1111 1111 12/27`
- `Paid 4242 4242 4242 4242 123`
- `Card 4111111111111111 06/28`
- `Paid 2026 4111 1111 1111 1111` (a preceding 4-digit group consumes the card's first group)

`Card 4111 1111 1111 1111` on its own gives `Card [REDACTED]`. Nine in ten such tails fail Luhn. README lines 132-134 and design 6.5 say a card in groups of four becomes `[REDACTED]`. Round 2's unbounded PHONE redacted all four lines, so this is a regression from the round 2 fix.

**Suggestion**: Allow the 1-3 digit tail only with no separator (`(?:\d{1,3})?`). In `card()`, also check Luhn on each 13-19 digit window that starts on a group boundary, and redact only the window that passes, keeping the rest. Add the four lines above to the hit cases.

---

### `app/logging/redaction.py:69-72` — Grouped 4-digit runs starting with 2-6 are redacted about 10% of the time
**Severity**: minor | **Confidence**: high | **Lens**: correctness, security

🔵 **Correctness / Security**

Luhn passes about one random digit string in ten. The probe gives `years [REDACTED]` for `years 2023 2024 2025 2026`. A 13-19 digit `%d` value starting with 2-6 is affected the same way, for example a `monotonic_ns()` reading or a large byte count. KEPT's `ports 2000 3000 4000 5000` is kept only because its Luhn sum is 19. Nothing in `app/` logs such a line today, and the README states the "groups of four" rule.

**Suggestion**: Pin `years 2023 2024 2025 2026` as an expected hit and mention the cost in the README. Or join groups only with `-`.

---

### `app/logging/redaction.py:69-72` — Amex and Diners in their printed 4-6-5 / 4-6-4 grouping are no longer redacted
**Severity**: minor | **Confidence**: high | **Lens**: security

🔵 **Security**

The probe wrote `Card 3782 822463 10005` unchanged. CARD only accepts groups of four, and PHONE needs a prefix. Round 2 caught these. The contiguous form is still redacted and is tested. The README says "groups of four", so this is a stated limit, but it is a regression the round 2 change didn't record.

**Suggestion**: Also accept `\d{4}[ -]?\d{6}[ -]?\d{4,5}` (still checked by Luhn), or name the gap in the README card bullet.

---

### `app/logging/redaction.py:42-47` — Phones with a bracketed leading area code, after `Tel.`, or after `%20` are missed
**Severity**: minor | **Confidence**: high | **Lens**: security, correctness

🔵 **Security / Correctness**

The probe wrote these unchanged:
- `Call (044) 123 45 67`: the first alternative must start with the prefix itself, and `(0dd)` isn't allowed at the start;
- `Tel.+41 44 123 45 67`: the lookbehind blocks `.`;
- `GET /search?q=call%20%2B41441234567`: the lookbehind blocks the `0` of `%20` and a form-encoded `+`.

`(020) 7946 0958` and `(0)44 123 45 67` are missed in the same way. The README lists the lookbehind characters, but not the bracketed national form. Round 2's encoded-separator minor carries over.

**Suggestion**: Allow an optional `\(` before the `0` or `+` prefix. Let the lookbehind accept `%20` and a `+` that follows a word character. Add `(044) 123 45 67` and an access line with `q=call%20%2B41441234567` to the tests, or list the gaps in the README.

---

### `app/logging/redaction.py:48` — The credential-name rule misses camelCase and `_key` names, and catches `password_policy` and `next_page_token`
**Severity**: minor | **Confidence**: high | **Lens**: security, correctness, test-coverage

🔵 **Security / Correctness / Test Coverage**

Probe: `accessToken` and `secret_key` are written in clear, while `password_policy` and `next_page_token` become `[REDACTED]`. These are also missed: `clientSecret`, `xApiKey`, `private_key`, `access_key`, `aws_secret_access_key`, `passwd` and `proxy_authorization`. The README states the exact rule, and none of these keys is logged in `app/`. Every CREDENTIAL test is positive: dropping the `$` anchor would pass the suite.

**Suggestion**: Widen the rule to camelCase and `_key` endings, for example by matching on the name with `_` removed, and add a kept-keys case (`token_count`, `secret_name`). Or record the misses.

---

### `app/logging/redaction.py:116-119` — Walked message args change type, which changes the rendered text and can make a record fail closed
**Severity**: minor | **Confidence**: high | **Lens**: correctness, documentation

🔵 **Correctness / Documentation**

The probe gives `Bounds [1, 2]` for `logger.info("Bounds %s", (1, 2))`. A NamedTuple loses its field names, a set renders as a list, `{1: "a"}` renders as `{'1': 'a'}`, and `%r` of a dataclass gives a dict. `logger.info("Paid %(amount).2f", {"amount": Decimal("1.50")})` gives `Log record could not be redacted`, because `walk` turns the Decimal into text. Nothing in `app/` or the configured libraries logs structured args today. The README doesn't say that walked args render as plain data.

**Suggestion**: Pass `Decimal` and `UUID` through `walk` unchanged, as `int` and `float` already are. Add half a sentence to the README and design 6.5 saying structured args render as plain dicts and lists.

---

### `tests/unit/test_redaction.py:624` — The "positional-dict" case runs through the Mapping branch, so a dict among several args is untested
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

`LogRecord` unwraps a single Mapping arg, so "positional-dict" takes the same branch as "named-mapping". If `Mapping` were removed from `is_structured`, every test would still pass, but `logger.info("Sent %s to %s", {"X-API-Key": k}, url)` would leak. The probe confirms this call is redacted today.

**Suggestion**: Add a case `("Sent %s to %s", ({"X-API-Key": "key-1"}, EMAIL), ...)`.

---

### `app/logging/redaction.py:72` — The 13-digit card minimum isn't pinned by a kept case
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

CARD can match 12 digits, and only `len(digits) >= 13` keeps a 12-digit run that passes Luhn. No KEPT entry is one, so changing the check to `>= 12` or removing it passes every test.

**Suggestion**: Add a 12-digit Luhn-valid value that starts with 2-6 to KEPT.

---

### `tests/unit/test_redaction.py:293` — The list-hash test still passes if `apply` returns a constant (open since round 1, not recorded)
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

🔵 **Test Coverage**

The test asserts only that two equal lists give the same token and that the token has the prefix. Assert that the raw links are absent and that a different list gives a different token, or record the gap as accepted.

---

### `app/logging/redaction.py:84-87` — `is_structured` repeats `walk`'s list of types
**Severity**: minor | **Confidence**: medium | **Lens**: code-quality

🔵 **Code Quality**

If a later change teaches `walk` a new structured type and `is_structured` isn't updated too, that type passed as a `%s` arg skips the key rules without any error. Use one `STRUCTURED` tuple for both functions, or add a test that ties the two together.

---

### `app/config.py:16` — Config validates names with `field_key`, but the filter matches with `lookup_key`
**Severity**: minor | **Confidence**: high | **Lens**: architecture

🔵 **Architecture**

Config still imports the naming contract from the filter module (open since round 1). A configured dotted name such as `national_id.raw` passes validation and never matches. Move `Strategy`, `STRATEGIES`, `field_key` and `lookup_key` into a leaf module, and reject names where `lookup_key(name) != field_key(name)`. Or record it as accepted.

---

### `meta/plans/2026-12-07-0026-log-redaction.md:190-206` — Key Discoveries' "final patterns differ" note lists only some of the phone pattern changes
**Severity**: minor | **Confidence**: high | **Lens**: documentation

🔵 **Documentation**

The note names the bare-digit-run change and the separate card pattern. It doesn't name the other changes: `/` is no longer a separator or a boundary (so `GET /clients/0441234567/documents` is redacted, and a test pins it), there is now a single separator, and the North American forms were added. Point the note at Implementation Approach, or list the rest.

---

### `app/logging/redaction.py:69-72` — The Luhn check is a dense one-liner inside a callback named like a noun
**Severity**: suggestion | **Confidence**: high | **Lens**: code-quality

🔵 **Code Quality**

Pull out `passes_luhn(digits)` and rename the callback to `redact_card`, so the code names the rule without a comment.

---

### `app/logging/redaction.py:75-77` — The pattern order in `scrub` is hidden in nested calls
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

🔵 **Code Quality**

USERINFO must run before EMAIL, IBAN before CARD, and CARD before PHONE. An ordered tuple of `(pattern, replacement)` pairs and a loop would make the order read top to bottom.

---

### `app/logging/redaction.py:113-120` — `redacted()` assigns `msg` and `args` twice (round 2 suggestion, still open)
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

🔵 **Code Quality**

Pull out `rendered_message(record)`, or record it as accepted.

---

## Per-Lens Results

### Security

**Summary**: All three round 2 majors are resolved. One new major leak comes from the round 2 CARD pattern (expiry/CVV tail). The rest are minor gaps in the bounded patterns and the credential rule.

**Strengths**: arg walking reuses `walk` item by item; `is_header_pair` needs a credential name; the patterns are bounded and can't be made to backtrack without limit; the PHONE prefix rule removes round 2's false redaction; the Luhn check is correct.

**Comments**: CARD tail leak (major, line 41); Amex/Diners grouping (minor, 69-72); bracketed, `Tel.` and encoded phones (minor, 42-47); camelCase and `_key` credential names (minor, 48); Luhn false positives (minor, 41).

**General Findings**: Starlette `Request` expanded when walked (suggestion); round 2 majors' status (all resolved).

### Correctness

**Summary**: All three round 2 majors are resolved. The main new defect is the greedy CARD match checked by Luhn on one window, which this lens rated minor because cards aren't in the ACs. The other new behaviours are edge cases.

**Strengths**: arg walking keeps `%d`/`%.3f` working; KEPT pins the round 2 strings on both paths; the uvicorn access line is unaffected; the Luhn check is correct; the plan matches the code.

**Comments**: CARD greedy match (minor, 41); grouped 4-digit false positives (minor, 69-72); walked args change type and Decimal fails closed (minor, 116-119); the lookbehind blocks encoded query values (minor, 43-45); CREDENTIAL both broader and narrower than it should be (minor, 48).

**General Findings**: two bare str args bypass the key rules (minor); the leading-0 and North American branches catch some non-phones (minor).

### Test Coverage

**Summary**: Round 2's test major is fixed, and mutation checks on the new patterns mostly fail as they should. The gaps: a dict among several args, the 13-digit minimum, the CREDENTIAL anchor, and five round 2 test minors not recorded.

**Strengths**: KEPT runs on both paths; Luhn, the prefix and the bounds are pinned; the `exception` case kills the removal of the `is_structured` guard; the pair-rule tests cover str, list, non-credential and int pairs; the context types are asserted.

**Comments**: positional-dict case (minor, test 624); 13-digit minimum (minor, 72); CREDENTIAL anchor (minor, 48); list-hash test (minor, test 293).

**General Findings**: round 2 test minors neither fixed nor recorded (minor).

### Code Quality

**Summary**: The round 2 changes are well factored and the module is still small. What's left is minor or a suggestion.

**Strengths**: `is_header_pair`, `is_credential`, a single walking path, and a card callback kept apart from the regex that finds candidates.

**Comments**: `is_structured` repeats `walk`'s type list (minor); Luhn one-liner (suggestion); `scrub` order (suggestion); double assignment in `redacted()` (suggestion).

### Architecture

**Summary**: No new module dependencies. The filter stays a record-to-record transform with no I/O.

**Comments**: config uses `field_key` while the filter uses `lookup_key` (minor, config 16).

**General Findings**: round 2 structure minors have no recorded decision (minor).

### Documentation

**Summary**: Round 2's documentation major is fixed. The plan, README, design 6.5/6.7, `.env.example` and the validation agree with the code, and every worked example behaves as stated.

**Comments**: Key Discoveries note incomplete (minor, plan 190-206); walked args render as plain data, which the README doesn't say (suggestion, README 120-123, merged into the args-type finding above).
