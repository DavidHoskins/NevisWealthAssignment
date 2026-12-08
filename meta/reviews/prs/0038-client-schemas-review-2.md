---
date: "2026-12-08T18:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0038-client-schemas"
pr_number: 0038
pr_title: "Client Schemas"
review_number: 2
verdict: COMMENT
lenses: [security, correctness, test-coverage, documentation]
status: complete
---

## Code Review: 0038 - Client Schemas (round 2)

**Verdict:** COMMENT (no critical or major findings; 11 minor, 3 suggestions)

Both of round 1's majors are fixed. Links are now checked as stored. Before parsing, a link is refused if it has a backslash or any `Cc`, `Cf` or whitespace character. `_same_host` then requires `HttpUrl`'s host to equal `urlsplit`'s host read back through `HttpUrl`. The Simplify block is now numbered block 26, run through `rec`, with its trim marked. Round 1's documentation minors 3, 4, 8, 9, 10 and 11 are fixed as suggested, and finding 12 is fixed everywhere except ADR-0007. The red run is now a real behavioural red: 30 new cases fail and 594 pass. The counts reconcile (583 + 41 = 624; 626 = 583 + 43; 739 = 626 + 113; integration 43), and no test was lost. The remaining findings are Unicode edge cases in the key, stated limits that are still missing from the design, and tests that pin parts of the link check only loosely.

**Links: what still gets past, and what is now refused.** I probed against `0188899` and found no accepted link where the two parsers disagree on the host. These are accepted, with both parsers agreeing on the host shown:
- `http://good.com;@evil.com` (`evil.com`)
- `http://%65vil.com` (`evil.com`)
- `http://evil。com` and `http://evil．com` (`evil.com`)
- `http://0x7f.1/` and `http://127.1/` (`127.0.0.1`)
- `http://x.com./`, `HTTP://X.COM`, `https://BÜCHER.de/`
- `https://ΑΣ.gr/` and `https://ẞ.de/`: the correctness lens predicted these would be refused, and the probe shows they are not.

These are refused:
- `http://evil.com%40good.com`
- fullwidth `／`, `＠` or `]` in the netloc (`urlsplit` raises `ValueError`, which is caught)
- `http:x.com` and `https:/x.com` (no netloc for `urlsplit`)
- `https://x.com:99999/`
- `[::1]` and `[2001:db8::1]` (on purpose, as design 3.1 states)

Valid links that are now refused, beyond IPv6:
- any path with a backslash or an inner NBSP (intended)
- emoji ZWJ sequences in a path (`https://x.com/👨‍👩`), and IDN labels that need ZWJ or ZWNJ (finding 12)

Two kinds of link pass the check but still mislead:
- links with userinfo, such as `https://good.com%2F@evil.com/`, `https://good.com⁄@evil.com/` and `https://good.com:443@evil.com/`, all go to `evil.com`
- raw HTML metacharacters (`https://x.com/"><svg/onload=alert(1)>`) are stored (finding 5)

**Names and description.**
- An inner `\t`, `\n`, NUL or DEL in a name is refused with the constant message.
- A value made only of whitespace and `Cf` characters is blank (`\u2028` and `\x1c` count as whitespace too).
- `Cf` and `Zl` characters inside or at the edge of a non-blank name are kept: `John\u202eeod`, `John\u2028Doe`, `\ufeffJohn` and `\u200bJohn\u200b` are all accepted.
- The description has no character check, so `\x00` and `A\x1bB` are stored.
- The design doesn't state either of the last two points (finding 4).

**The email key.** The key is `validate_email(...).normalized`, then NFKC, then `casefold()`, and it is refused when over 512 UTF-8 bytes.
- **Stable within the pin.** It is deterministic and pinned by golden cases for case, NFC, fullwidth local part and domain, `ß`/`SS` and IDN.
- **Safe as an `_id`.** The cap is measured on the final key. The probe puts the boundary between 15 copies of U+FDFA (key 501 bytes, accepted) and 16 copies (534 bytes, refused). Every key reaches OpenSearch through opensearch-py's percent-encoding (spike 0032).
- **Trade-offs.** The design states the local-part folding. It doesn't state these:
  - **The domain is folded too.** `a@straße.de` and `a@strasse.de` share a key, and so do `σοφίας.gr` and `σοφίασ.gr`, because final sigma folds (finding 3).
  - **The key is not always an address.** `a＠b@x.com` keys to `a@b@x.com`, `a¨@x.com` keys to a key with a space, and `a‥b@x.com` keys to `a..b@x.com`. `email_key` raises on such a key (finding 2).
  - **The key isn't re-normalised after `casefold()`.** As a result, `ΐ@x.com` and `Ϊ́@x.com` are canonically equivalent but key differently, and `email_key` isn't idempotent on the second (finding 1).

  All three are contrived, but the key's definition becomes a stored format once 0039 writes `_id`s.

**Error messages.** They are still constants, and `hide_input_in_errors=True` is still set. The new message, "must not contain control characters", holds no value.

**Validation record, blocks 26–40.**
- I compared blocks 28, 38 and the 35–37 group byte for byte, and they are identical to their files.
- The `$` lines, summary lines and exit codes of blocks 26, 29, 31, 32, 39 and 40 match their files.
- Block 29 has 30 `FAILED` lines and `30 failed, 594 passed`. Block 32 is `736 passed`. Blocks 33 and 39 are `739 passed` with 995 statements at 100%.
- The test-coverage lens compared all of 26–40 against the files and the `c1`–`c10` scripts and found them consistent, apart from a wording point in block 29's trim note (finding 13).

Evidence: `C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\laneA\r2-probe.py`, run in the `tools` container (`r2-probe.sh`, output `r2-probe.out` in the same folder). The output's first line is a `git` error from WSL, which can't read the worktree's `.git` file. The probe ran against the working tree, which is clean at `0188899`.

### Cross-Cutting Themes

- **Stated limits still missing from 3.1** (flagged by: security, correctness, documentation). The code makes deliberate choices that a reader of 3.1 can only infer:
  - format and separator characters are kept inside names
  - the description accepts control characters
  - surrounding whitespace on links is trimmed
  - the domain is folded
  - the key is an opaque string

  These are findings 2, 3, 4 and 6. One short paragraph would cover them.
- **The key's definition is the stored format** (flagged by: security, correctness, documentation). Re-normalising after `casefold()` (finding 1) has to be settled before 0039 writes an `_id`. 3.1 should say that changing the key means re-keying `client-emails` (finding 3).
- **Parts of the link check aren't pinned on their own** (flagged by: test-coverage, security). The backslash case is also caught by `_same_host`, and there is no IPv6 case (finding 7).

### Tradeoff Analysis

- **Strict links vs valid links.** Refusing every `Cf` and whitespace character fails closed. It refuses emoji ZWJ paths and ZWNJ IDN labels, which is rare and the safe direction. Stating it is enough.
- **Refuse vs state.** The security lens would refuse bidi controls in names, refuse userinfo in links and refuse `Cc` other than `\n` and `\t` in descriptions. Each is a small code change with a new constant message. Stating the limits in 3.1 and in the design's security table, and leaving output encoding to consumers, is also defensible. Links and names are never fetched or executed server-side.

### Strengths

- ✅ Round 1 finding 1 is fixed at the root: what is checked is what is stored. All of round 1's probe cases are refused, and they are now in `INVALID_LINKS`.
- ✅ `_same_host` compares hosts after the same WHATWG and IDNA normalisation on both sides. Every error from either parser is a `ValueError` and is caught, so a malformed link is a `422`, never a `500`.
- ✅ The 512-byte cap is checked on the final key, and it is backed by the record's measured NFKC growth table (block 28).
- ✅ Round 1 finding 2 is fixed. Block 26 is traceable, the record says plainly what the old block got wrong, and the red run is now a behavioural red rather than a collection error.
- ✅ The golden key cases catch the main mutations: NFKC to NFC, `casefold` to `lower`, and dropping the `HttpUrl` read-back.
- ✅ The coverage gap in block 32 was closed with `test_text_must_be_a_string` rather than a `no cover`.
- ✅ The design's key and links sentences now match the code, and the 4.1 row reads `{email key}` (3.1).

### General Findings

- 🔵 **Documentation**: ADR-0007 still describes the `_id` as the lower-cased email (finding 9).
- 🔵 **Test Coverage**: Round 1 minor 16 (the `str(error)` check) is still open (finding 11).
- 🔵 **Security**: The `Cf` ban also refuses some valid IDN and emoji links (finding 12).
- 🔵 **Test Coverage**: `Client`'s `extra="forbid"` is still untested (finding 14).

### Round 1 Findings

| Round 1 | Status |
|---|---|
| 1 (major) links stored raw | Fixed |
| 2 (major) Simplify block | Fixed (block 26) |
| 3, 4 | Fixed |
| 5 zero-width names | Fixed for blank-only values. Inner and edge `Cf` characters are still kept (finding 4) |
| 6 look-alike local parts | Fixed (NFKC and `casefold`). New edge cases in findings 1 and 2 |
| 7 golden key cases | Fixed. The re-keying note is still missing (finding 3) |
| 8, 9, 10, 11 | Fixed |
| 12 stale `_id` description | Fixed in 0031 and 0039. ADR-0007 is open (finding 9) |
| 13, 14, 15, 19, 20–25 | Not addressed. They were minor or suggestions, and this round raises nothing new about them |
| 16 | Open (finding 11) |
| 17 private hosts and credentials | Open. Now part of finding 5 |
| 18 | Open (finding 14) |

---
*Review generated by /review-pr*

## Inline Comments

### 1. `app/schemas/clients.py:77` — The key isn't re-normalised after `casefold()`, so it isn't canonical or idempotent
**Severity**: minor | **Confidence**: high (probed) | **Lens**: correctness, security

`casefold()` can return text that isn't normalised. The probe shows this:
- `ΐ@x.com` (U+0390) keys to `ΐ@x.com` (U+03B9 U+0308 U+0301).
- `Ϊ́@x.com` (U+03AA U+0301, which has no precomposed form) keys to `\u03ca\u0301@x.com`.

The two addresses are canonically equivalent but get different keys, so the `409` misses the duplicate. `email_key(key) != key` for the second, and neither key is NFKC-stable. Unicode's NFKC_Casefold normalises again after folding. **Suggestion:** settle this before 0039 writes any `_id`. Use `unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", normalised).casefold())` and add the pair as a golden case. Otherwise, state the limit in 3.1.

---

### 2. `app/schemas/clients.py:75-77` — The key is not always an email address
**Severity**: minor | **Confidence**: high (probed) | **Lens**: security

`email-validator` accepts compatibility forms in an internationalised local part, and NFKC turns them into ASCII that no valid address can contain. The probe shows these keys:

| Address | Key |
|---|---|
| `a＠b@x.com` | `a@b@x.com` |
| `a／b@x.com` | `a/b@x.com` |
| `a¨@x.com` | a key with a space |
| `a‥b@x.com` | `a..b@x.com` |

`email_key` raises `EmailSyntaxError` on these keys. Today this is safe:
- A domain can't contain `@`, so the last `@` still separates local part from domain.
- opensearch-py percent-encodes every key to exactly that `_id` (0032).

A later caller that splits the key on the first `@`, builds the `_create` path by hand, or calls `email_key` on a stored key would break. **Suggestion:** state in 3.1 and ticket 0039 that the key is an opaque string, which may contain `@`, `/`, `?`, `#`, `%`, `\` and spaces. It must be passed only as a path parameter through opensearch-py and never re-validated. Add `a＠b@x.com` → `a@b@x.com` as a golden case.

---

### 3. `meta/research/2026-12-01-search-api-architecture.md:508-516` — Domain folding and the cost of changing the key aren't stated
**Severity**: minor | **Confidence**: high (probed) | **Lens**: documentation, correctness

NFKC and `casefold()` run on the whole address, but every example in 3.1 is a local part.

IDNA 2008 keeps `ß` and `ς`, so `a@straße.de` and `a@strasse.de` are different registrable domains. Both key to `a@strasse.de`, and `a@σοφίας.gr` keys to `a@σοφίασ.gr`. The second registrant of the pair gets a `409`.

Round 1 finding 7 also asked for a line saying the key is a stored format. Changing NFKC, `casefold()` or the `email-validator` version means re-keying `client-emails`, and neither 3.1 nor 2.3 says so. **Suggestion:** add one sentence: "The folding applies to the domain too (`straße.de` and `strasse.de` share a key). The key is the `client-emails` `_id`, so changing its definition or upgrading `email-validator` needs `client-emails` re-keyed."

---

### 4. `meta/research/2026-12-01-search-api-architecture.md:481-486` and `app/schemas/clients.py:30-40` — Format and separator characters are kept in names, and descriptions keep control characters; neither is stated or tested
**Severity**: minor | **Confidence**: high (probed) | **Lens**: security, correctness, documentation

`_check_name` refuses only `Cc`, and `_text` turns a value into blank only when every character is whitespace or `Cf`. The probe accepts these names unchanged:
- `John\u202eeod` (RIGHT-TO-LEFT OVERRIDE)
- `John\u2028Doe` (LINE SEPARATOR)
- `\ufeffJohn` (a leading BOM from pasted text)
- `\u200bJohn\u200b`

`Description` has no character check, so `\x00` and `A\x1bB` are stored as they are. 3.1 says names have "no control characters", which a reader would take to include bidi controls. It says nothing about the description.

Bidi overrides allow visual spoofing in any UI. ESC in a description can inject into a terminal or log viewer outside the redacting logger. A leading BOM or ZWSP stays in the `name_text` token, so an exact term match can miss it. **Suggestion:** either strip edge `Cf` in `_text`, refuse U+202A–U+202E, U+2066–U+2069 and `Zl`/`Zp` in names, and refuse `Cc` other than `\n` and `\t` in the description; or state in 3.1 that only blank-only values are refused for `Cf`, `Zl` and `Zp`, and that the description accepts control characters. Pin whichever is chosen with a test.

---

### 5. `app/schemas/clients.py:64-68` — Accepted links can read as one host but go to another, and they store raw HTML metacharacters
**Severity**: minor | **Confidence**: high (probed) | **Lens**: security

The parsers now agree on the host, but the stored string doesn't have to read as that host. These all pass with the host `evil.com`:
- `https://good.com%2F@evil.com/`
- `https://good.com⁄@evil.com/` (FRACTION SLASH)
- `https://good.com:443@evil.com/`

`https://x.com/"><svg/onload=alert(1)>` is stored raw. The scheme is always http(s), so `javascript:` is impossible, but a UI that renders the link without encoding it is open to phishing or stored XSS. Round 1 finding 17 asked for a note that links are untrusted, and the design still has none. **Suggestion:** refuse userinfo (`HTTP_URL.validate_python(value).username is not None`, with the same message). Add one row or sentence to the design's security table: social links are untrusted, never fetched server-side, and consumers must encode them on output.

---

### 6. `meta/research/2026-12-01-search-api-architecture.md:523-528` — "A link with … whitespace … is refused", but surrounding whitespace is trimmed and the link accepted
**Severity**: minor | **Confidence**: high (probed) | **Lens**: documentation

`Link` strips before `_check_link`, so `' https://x.com/ '` is accepted and stored as `https://x.com/`, and `test_strings_are_trimmed` pins this. Step 1's `social_links` bullet (line 487) says "kept as sent", but unlike the other fields it doesn't say "trimmed". 5.2's "Trimmed" does cover links. **Suggestion:** step 1: "optional, trimmed, at most 10 http(s) URLs …". Links sentence: "after trimming, a link with a control, format or whitespace character or a backslash is refused".

---

### 7. `tests/unit/test_client_schemas.py:30-42` — The backslash and whitespace pre-checks and the host comparison aren't pinned on their own, and there is no IPv6 case
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

`https://evil.com\@good.com/` is refused by both the backslash pre-check and `_same_host`. So any one of these changes would pass every test:
- deleting `char == "\\"`
- replacing `== host` with `True`
- dropping the non-`Cc` whitespace check (`http://nevis wealth.com` is already refused by `HttpUrl`)

Design 3.1 says IPv6 literals are refused on purpose, but no test uses one. **Suggestion:** add three cases to `INVALID_LINKS`, each of which the probe refuses:
- `https://x.com/a\\b` (backslash only, the hosts agree)
- `https://x.com/a\u00a0b` (inner non-`Cc` whitespace)
- `https://[::1]/` (the hosts disagree, with no backslash)

---

### 8. `tests/unit/test_client_schemas.py:252-260` — The 512-byte cap is pinned only loosely
**Severity**: minor | **Confidence**: high (probed) | **Lens**: test-coverage

The only case is 64 × U+FDFA, whose key is 2,118 bytes. Any `MAX_KEY_BYTES` between 198 and 2,117 would pass, as would `<`, or counting characters instead of bytes. Its local part is 192 octets, over RFC 5321's 64. If a later `email-validator` patch counts octets, the test passes on the validator's own refusal, which has the same constant message, and never reaches the cap. **Suggestion:** test the boundary: an address whose key is exactly 512 bytes (accepted) and one at 513 (refused), using U+FDFA with ASCII filler. The probe puts 15 copies at 501 bytes and 16 at 534. Assert the precondition that `validate_email` accepts the address.

---

### 9. General — ADR-0007 still describes the `_id` as the lower-cased email
**Severity**: minor | **Confidence**: high | **Lens**: documentation

`meta/decisions/ADR-0007-opensearch-single-store.md:77` reads "lowercased email as the record `_id`", and line 85 reads `client-emails/_create/{email}`. The record (line 768) leaves this unchanged on purpose because "it records a past decision". But the ADR is `accepted`, not superseded, and these lines describe how the system works. Every other live document now says "email key". **Suggestion:** change the two lines to "the email key (design 3.1)" and `{email key}`; the decision itself is unchanged. Otherwise, list the choice in the `/orchestrate` end summary for the user to accept or reject.

---

### 10. `meta/tickets/0031-step-3-write-flows.md:140` (and `meta/tickets/0038-client-schemas.md:32`) — Quotes 3.1's "stored exactly as entered", which 3.1 no longer says
**Severity**: minor | **Confidence**: high | **Lens**: documentation

3.1 now says "stored as sent, trimmed only". Because the email is trimmed, "exactly" is also no longer accurate. **Suggestion:** in 0031, write `3.1's "stored as sent, trimmed only"`. In 0038, write "stores the email as sent (trimmed only)".

---

### 11. General — Round 1 minor 16 (the `str(error)` check) is still open, and the new link cases add nothing to it
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

`test_no_message_holds_the_input` (line 302) still asserts `value not in str(error)`. For the new `\x00`, `\t`, `\n` and `\u200b` link cases, `repr()` escapes the character, so the raw value could never appear even without `hide_input_in_errors`. The short invalid-email cases still pin the setting, so the guarantee holds. **Suggestion:** `assert "input_value" not in str(error)`.

---

### 12. General — The `Cf` ban also refuses some valid links
**Severity**: suggestion | **Confidence**: high (probed) | **Lens**: security

The probe refuses `https://x.com/👨‍👩`. ZWNJ and ZWJ are also allowed in some Persian and Indic IDN labels (CONTEXTJ), and those links are refused too. This is the safe direction. **Suggestion:** one clause in 3.1: "including ZWJ and ZWNJ".

---

### 13. `meta/validations/2026-12-08-0038-client-schemas.md:552-555` — Block 29's trim note says the `E` lines are kept, but some are cut
**Severity**: suggestion | **Confidence**: high | **Lens**: test-coverage

Some `E` lines are cut under bare `[... trimmed ...]` markers: the diff lines under the `ｊａｎｅ` and `straße` assertions, and the `DID NOT RAISE` lines for the key-limit test and the message tests. Every cut is marked and the `FAILED` list is complete. **Suggestion:** "one `E` line per kind of failure, cut where marked".

---

### 14. General — `Client`'s `extra="forbid"` is still untested (round 1 finding 18)
**Severity**: suggestion | **Confidence**: high | **Lens**: test-coverage

Removing it still passes every test. This is noted for the record.

## Per-Lens Results

### Security

**Summary**: Round 1's finding 1 is resolved. The pre-parse refusals and the host comparison after the same normalisation leave no accepted link whose hosts differ. The probe confirms this for percent-encoded, IDNA-mapped, IPv4-shorthand, trailing-dot and `;@` hosts, and confirms that fullwidth delimiters fail closed. What remains is what is stored or shown rather than what is checked: look-alike userinfo, raw HTML metacharacters, bidi controls in names, control characters in the description, and a key that can hold `@`, `/` and spaces.

**Strengths**: the host agreement is sound, and every parser error fails closed; the netloc-less forms are refused, so the accepted set is narrower than WHATWG's; messages are constants; the cap is measured after NFKC, using the worst expansion.

**Comments**: findings 1, 2, 4, 5 (minor), 12 (suggestion).

**General Findings**: a probe list, all run (see the summary).

### Correctness

**Summary**: Validator order, blank and `Cf` handling, the 512-byte cap and the count reconciliation are correct. Both kinds of `ValueError` are caught. The remaining issues are Unicode edge cases.

**Strengths**: the outer `BeforeValidator` runs before strip and length, and `_check_name` sees the stripped value; a `Cf`-only description becomes `null`; `MAX_KEY_BYTES` counts UTF-8 bytes; every ids list matches its params.

**Comments**: finding 1 (merged), finding 4 (merged). The lens also predicted that `_same_host` would refuse upper-case Greek and capital-ẞ IDN links, because `str.lower()` differs from UTS-46. **The probe refutes this**: `https://ΑΣ.gr/` and `https://ẞ.de/` are both accepted. The finding was dropped.

**General Findings**: an extra `@` after NFKC can't reach the domain; the counts reconcile.

### Test Coverage

**Summary**: Round 1's finding 2 is resolved, and blocks 26–40 match their files and scripts. The red run fails only on 30 new cases, each for its intended reason. Nothing was lost: the one dropped case, `https://x.com/johndoe`, is still covered. The backslash and whitespace pre-checks, the host comparison, IPv6 and the exact cap are not pinned on their own.

**Strengths**: block 26 is traceable; the red run is behavioural; several mutations are caught (NFKC to NFC, `casefold` to `lower`, no `HttpUrl` read-back, no `Cc` or `Cf` check in links, `all` to `any`); the coverage gap was closed with a test.

**Comments**: findings 7, 8 (minor), 13 (suggestion).

**General Findings**: findings 11 (minor), 14 (suggestion).

### Documentation

**Summary**: Round 1's finding 2 and minors 3, 4, 8, 9, 10 and 11 are fixed accurately. 3.1's new claims match the code and the tests. Still missing: link trimming, which characters each text field allows, domain folding and the re-keying cost, two stale quotes, and ADR-0007.

**Strengths**: the record explains the old Simplify block honestly; the counts reconcile; the key and links sentences match the code; no code comments.

**Comments**: findings 3, 4 (merged), 6, 10 (minor).

**General Findings**: finding 9 (minor). Apart from that, a grep for stale "lowercased email", "NFC is lossless" and `_create/{email}` finds only historical mentions (ticket 0032, the 0032 validation, plan 0038, and grep output in this record).
