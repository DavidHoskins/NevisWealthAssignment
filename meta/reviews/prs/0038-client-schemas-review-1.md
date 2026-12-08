---
date: "2026-12-08T12:00:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0038-client-schemas"
pr_number: 0038
pr_title: "Client Schemas"
review_number: 1
verdict: COMMENT
lenses: [security, correctness, test-coverage, code-quality, documentation, compatibility]
status: complete
---

## Code Review: 0038 - Client Schemas

**Verdict:** COMMENT (no critical findings; 2 major, 15 minor, 8 suggestions)

The module is small and follows the idioms in `app/config.py`. Every acceptance criterion has a test that would fail if it broke. The validator order is right: NFC runs before strip and length, so lengths count the composed form. Calling `email-validator` directly instead of `EmailStr` refuses `Name <address>`, `<address>`, quoted local parts, comments, domain literals, a trailing dot and special-use domains. A blank description becomes `null`, and `Client`'s serialization schema requires all six keys. There are two major problems. Social links are checked by parsers that silently drop control characters, tabs and newlines and disagree about backslashes, but the raw string is stored (finding 1). The validation record's Simplify block breaks the record's own recording rules (finding 2).

**Is `email_key` stable and safe as an `_id`?** Yes, within the pinned library. It is deterministic. Case, NFC and IDN variants share a key: `zoe@xn--bcher-kva.de`, `zoe@BÜCHER.DE` and `zoe@bücher.de` all give `zoe@bücher.de`, and the fullwidth domain `jane@ｘ.com` gives `jane@x.com`. `email-validator` 2.4.0 caps the address at 254 UTF-8 bytes (the probe refuses a 199-character CJK address as too long). `str.lower()` grows a string by at most about 1.5 times (`İ` becomes `i̇`), so the key stays well under OpenSearch's 512-byte `_id` cap. Spike 0032 shows that `/`, `?`, `#`, `%2F`, `+`, `*`, `&`, `=` and non-ASCII characters land as exactly that `_id` through opensearch-py. `a/b?c#d@x.com` passes validation and keys to itself, so it is covered. The remaining points are a look-alike fullwidth local part (finding 6) and stability across library upgrades (finding 7).

**Does any error message echo the input?** No. The two validator messages are constants, the built-in messages (`string_too_long`, `string_too_short`, `string_type`, `list_type`, `too_long`, `missing`, `extra_forbidden`, `model_type`) hold no value, and `hide_input_in_errors=True` keeps `input_value` out of `str(ValidationError)`. The 422 body sends only `loc` and `msg`. The one echo is the unknown field's key in `loc`, which design 5.4 allows (finding 19).

**OpenAPI compared with the brief.** Field names, types and `format: email` on both models match. The request's `required` is exactly `[first_name, last_name, email]`, as in the brief. The response is stricter than the brief: all six keys are required, and `description` is `anyOf [string, null]` where the brief has `type: string`. Design 5.2 states this (finding 13). The schema adds `maxLength`, `minLength`, `maxItems` and `additionalProperties: false`.

**Validation record.** Blocks 01–05 and 07–25 match their files in `scratchpad/laneA/out/`, and the trims in 05 and 16 are marked. I compared 01, 05, 08, 09, 16, 18, 22 and 25 myself, and the test-coverage lens compared all of them. The red run fails only on `ModuleNotFoundError: No module named 'app.schemas'`, with the other 510 unit tests passing. The counts reconcile (510 + 73 = 583; 583 + 113 = 696; integration 43 unchanged), and no test was lost. The Simplify block is the exception (finding 2).

Evidence: `C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\laneA\r1-probe.py`, run in the `tools` container against `33910d4` (output `r1-probe.out` in the same folder).

### Cross-Cutting Themes

- **What is validated is not what is stored** (flagged by: security, correctness, test-coverage, documentation). `HttpUrl` and `urlsplit` both clean a URL before parsing it, but the raw string is kept. As a result, `\x00https://x.com/`, `ht\ttps://x.com/`, `https://x.com/a\nb` and `https://evil.com\@good.com/` are stored. In the last one, `HttpUrl` reads the host as `evil.com` and `urlsplit` reads it as `good.com` (finding 1). Design 3.1's links sentence hides this (finding 9).
- **"Blank" means whitespace only** (flagged by: security, correctness, test-coverage, documentation). A name made only of a zero-width space, a NUL, or a name containing a newline is accepted, and a zero-width-only description is kept rather than becoming `null` (finding 5).
- **The key's definition becomes a stored format** (flagged by: security, correctness, compatibility, documentation, test-coverage). Whether to use `lower()` or `casefold()`, and NFKC or not on the local part, has to be settled before 0039 writes any `_id`, and golden cases should pin the choice (findings 6, 7, 8).
- **The Simplify run can't be traced** (flagged by: test-coverage, documentation). It is the only run on the code that ships (findings 2, 3).

### Tradeoff Analysis

- **Kept as sent vs strict.** The design keeps links as sent so that clients read back what they wrote. That only holds if the accepted set is limited to strings that are literally http(s) URLs. Refusing control characters, whitespace and backslashes before parsing keeps "as sent" without letting through anything the parsers silently rewrite.
- **Consistent nulls vs the brief.** `description: null` in the response gives a consistent shape (5.2), but strict validators built from the brief expect a string. `social_links: null` is refused in the request while `description: null` is accepted. Either accept `null` as `[]` or state the asymmetry (finding 14).

### Strengths

- ✅ One `_normalised` helper serves both the email check and `email_key`, so they can't disagree. `email_key` is a pure function that 0039 and 0040 can call without a model.
- ✅ Using `email-validator` directly refuses display names, which `EmailStr` would silently drop. The probe confirms comments, domain literals, a trailing dot, `.local` and `.test` are refused.
- ✅ Constant messages, `hide_input_in_errors=True` and the `loc`/`msg`-only 422 body together keep submitted values out of responses and logs.
- ✅ The tests pin `(loc, type)` or the exact `msg` for every limit and every invalid case. Limits are tested at the maximum and one over, with exact 254-character and 2,048-character values. `test_length_is_counted_after_composition` would fail if NFC were moved after the constraints.
- ✅ The kept-as-sent tests use mixed case, so returning `email-validator`'s or `HttpUrl`'s normalised form would fail them.
- ✅ The validation record is honest about the unplanned 2.3 edit, the `I001` artefact of the red state and the missed 4.1 grep.

### General Findings

- 🔵 **Documentation**: ADR-0007 and tickets 0039 and 0031 still describe the reservation `_id` as the lower-cased email (finding 12).
- 🔵 **Compatibility**: Inputs the brief allows are refused, and the limits aren't in the published schema (finding 15).
- 🔵 **Security**: Links to private hosts and links with credentials are accepted (finding 17).
- 🔵 **Security**: The unknown field's key is echoed in `loc` (finding 19).
- 🔵 **Correctness**: `email_key` works only on an already validated email (finding 24).
- 🔵 **Test Coverage**: The red run is a collection error (finding 25).

---
*Review generated by /review-pr*

## Inline Comments

### 1. `app/schemas/clients.py:46-54` and `tests/unit/test_client_schemas.py:27-34` — Links are validated after the parsers clean them, but stored raw
**Severity**: major | **Confidence**: high | **Lens**: security, correctness, test-coverage

`_check_link` validates through `HttpUrl`, which follows WHATWG and strips leading and trailing C0 controls and removes tabs and newlines anywhere. It also validates through `urlsplit`, which strips them too. It then returns the raw string. The probe accepts and stores these unchanged:
- `'\x00https://x.com/'` and `'\x01https://x.com/'`
- `'ht\ttps://x.com/'`
- `'https://x.com/a\nb'`
- `'https://x.com/\u200b'`
- `'https://evil.com\\@good.com/'`, where `HttpUrl` sees the host `evil.com` and `urlsplit` sees `good.com`; each finds a host, so the check passes.

As a string, `ht<TAB>tps://…` is not an http(s) URL. That breaks the acceptance criterion "a non-http(s) … link fails" and the design's claim in 3.1 and 5.2 that every stored link is an http(s) URL with a host. Any JSON client can reach this. 0040 will return these links, and a UI that renders them may go to a different host than the one checked. `INVALID_LINKS` covers only well-formed bad links, so no test pins either behaviour. The inputs are unusual, so this is a judgement call at major, but it is reachable and it contradicts a stated guarantee. **Suggestion:** before parsing, refuse any link that contains a character the parsers drop or reinterpret, with the same constant message. That is any `Cc`/`Cf` character, any whitespace, or a backslash. Add the probe's cases to `INVALID_LINKS`.

---

### 2. `meta/validations/2026-12-08-0038-client-schemas.md:426-452` — The Simplify block breaks the record's "pasted unchanged from the named file" rule
**Severity**: major | **Confidence**: high | **Lens**: test-coverage, documentation

Lines 19-27 say each WSL command ran through `rec` into `$S/out/NN-<name>.txt`, and that "every block below is pasted from the file named above it, unchanged unless marked *trimmed*". The Simplify block breaks this in four ways:
- It names no file. Its source is `$S/simplify_check.out`, written by `simplify_check.sh` as `make check > "$OUT" 2>&1`, outside the helper. It has no number and no noclobber protection.
- Its first line, `$ make check`, is not in that file, and it leaves out the `2>&1` the script used.
- The `...` drops about 45 lines (the pytest header and every progress line) with no *trimmed* mark.

The lines it does show match the file (`TOTAL 977 0 192 0 100%`, `696 passed … in 30.47s`, `(exit 0)`), so the result is real. But this is the only run on the code that ships, the version of `_check_link` that catches `ValueError` alone, and it is the one block a reader can't trace. **Suggestion:** rerun it through `rec` as `26-make-check` and paste that. Otherwise, name the file, say it was run outside the helper, mark the `$ make check` line as added and mark the block *trimmed*.

---

### 3. `meta/validations/2026-12-08-0038-client-schemas.md:289-291` — Block 18 is called "the final run", but the code changed after it
**Severity**: minor | **Confidence**: high | **Lens**: documentation

After block 18, the Simplify step changed `_check_link` and removed an import, then ran `make check` again. Blocks 16–21 therefore ran against code that is not what ships. **Suggestion:** call it "the final run before simplify" and point to the Simplify run as the last one.

---

### 4. `meta/validations/2026-12-08-0038-client-schemas.md:96` — Output number 06 is missing, and the record doesn't say why
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

The record's blocks and `$S/out/` both jump from `05-make-check.txt` to `07-make-test-unit.txt`. `b1-baseline.sh` stops at 05, and `b2-red.sh` starts at 07. The rule "a rerun gets a new number" makes a gap look like a discarded run. It is probably just a skipped number. **Suggestion:** add one sentence saying 06 was never written.

---

### 5. `app/schemas/clients.py:65-72` (and design `:481-486`) — Zero-width and control-only names pass "can't be blank"
**Severity**: minor | **Confidence**: high | **Lens**: security, correctness, test-coverage, documentation

`strip_whitespace` removes only Unicode whitespace. NBSP and U+3000 are stripped correctly. But `first_name` set to `'\u200b'`, to `'\x00'` or to `'Jo\nhn'` is accepted, and a `description` of `'\u200b'` is kept rather than becoming `null`. The plan rules out a control-character check on purpose ("What We're NOT Doing"). But design 3.1 says "can't be blank" without that limit, and no test records the choice. **Suggestion:** either refuse values with no character outside `Cc`/`Cf`/`Z*` (and map such a description to `null`), or state the limit in 3.1 ("blank means whitespace only; zero-width and control characters aren't rejected, unlike `q`") and add a test that pins it.

---

### 6. `app/schemas/clients.py:61-62` — `email_key` doesn't fold look-alike local parts
**Severity**: minor | **Confidence**: medium | **Lens**: security, correctness

The domain goes through IDNA/UTS-46 (`jane@ｘ.com` becomes `jane@x.com`), but the local part only gets NFC and then `lower()`. As a result, `ｊａｎｅ@x.com` has a key distinct from `jane@x.com`, and `straße@x.com` has a key distinct from `STRASSE@x.com` (`lower()`, not `casefold()`). Strictly, these are different mailboxes. Still, the same-looking address can be reserved twice, so the 409 doesn't catch it. **Suggestion:** decide before 0039 writes any `_id`, because changing the key later means re-keying `client-emails`. Either keep this behaviour and state it in 3.1, or refuse local parts that change under NFKC and use `casefold()`.

---

### 7. `app/schemas/clients.py:61-62` and `tests/unit/test_client_schemas.py:178-197` — The key's output is a stored format, but only ASCII case and NFC are pinned
**Severity**: minor | **Confidence**: medium | **Lens**: compatibility, test-coverage

The key depends on `email-validator`'s normalisation, which has changed between releases before, and on Python's Unicode case tables. `~=2.4.0` limits this to patch releases. Nothing pins IDN equivalence (`zoe@XN--BCHER-KVA.DE` → `zoe@bücher.de`), the fullwidth domain, or a non-ASCII upper-case local part. The kept-as-sent tests use ASCII only, so adding `BeforeValidator(_nfc)` to `Email` or `Link` would pass every test. **Suggestion:** add golden key cases for IDN and the fullwidth domain. Add a test that a decomposed `José@NevisWealth.COM` is stored unchanged. Add one line to 2.3 or 3.1 saying that changing the key's definition needs `client-emails` re-keyed.

---

### 8. `meta/research/2026-12-01-search-api-architecture.md:508-511` — The key description leaves out IDNA mapping
**Severity**: minor | **Confidence**: high | **Lens**: documentation

"(domain lower-cased, NFC)" understates the normalisation. The domain is IDNA/UTS-46 normalised to lower-case Unicode, so punycode and Unicode spellings share a key, and a fullwidth domain is folded. The local part is not folded. **Suggestion:** "(local part NFC; domain IDNA-normalised to lower-case Unicode, so punycode and Unicode spellings share a key)".

---

### 9. `meta/research/2026-12-01-search-api-architecture.md:518-519` — The links sentence reads as if links pass through `HttpUrl`, and it leaves out `urlsplit`
**Severity**: minor | **Confidence**: high | **Lens**: documentation

"social links are stored as sent: `HttpUrl`, which checks them, adds a trailing slash and lower-cases the host" reads as if the stored value went through `HttpUrl`. The intent is that `HttpUrl`'s normalised form is thrown away. The check is also `HttpUrl` together with `urlsplit(...).hostname`, not `HttpUrl` alone. **Suggestion:** "social links are checked with `HttpUrl` and `urlsplit` and stored as sent (`HttpUrl`'s own form adds a trailing slash and lower-cases the host)". Also state the outcome of finding 1.

---

### 10. `meta/research/2026-12-01-search-api-architecture.md:658` — The 4.1 row still says `{email}` and cites 5.2
**Severity**: minor | **Confidence**: high | **Lens**: correctness, documentation

This PR edited the row, but it still reads `client-emails/_create/{email}`, while 2.3 and 3.1 step 3 now say `{email key}`. It also cites "`email-validator`'s check (5.2)", but 5.2 only says "a valid address", and the `email-validator` rule is in 3.1. **Suggestion:** `client-emails/_create/{email key}` and "(3.1)".

---

### 11. `meta/research/2026-12-01-search-api-architecture.md:520-522` — "NFC is lossless" is overstated, and lengths are counted after NFC
**Severity**: minor | **Confidence**: medium | **Lens**: documentation

NFC keeps canonical equivalence but changes code points: singletons such as U+212B and U+2126, and composition exclusions. It can also lengthen text. A 100-character name made of U+0958 becomes 200 code points and is refused with "String should have at most 100 characters". Neither 3.1 nor 5.2 says the limits apply after NFC. **Suggestion:** "NFC keeps canonical equivalence (no visible change)", and add "lengths are counted after NFC".

---

### 12. General — ADR-0007 and tickets 0039 and 0031 still describe the reservation `_id` as the lower-cased email
**Severity**: minor | **Confidence**: high | **Lens**: documentation

- `meta/decisions/ADR-0007-opensearch-single-store.md:77` says "lowercased email as the record `_id`", and line 85 says `{email}`.
- `meta/tickets/0039-client-and-email-repositories.md:32-33` says "keyed by the lower-cased email (2.3, 3.1)".
- `meta/tickets/0031-step-3-write-flows.md:136-147` frames the check around `EmailStr` and calls NFC lossless.

**Suggestion:** "the email key (design 3.1)" and `{email key}`. Under `/orchestrate`, list these fixes in the end summary.

---

### 13. `app/schemas/clients.py:101` — The response `description` is nullable where the brief's `Client` types it as a string
**Severity**: minor | **Confidence**: high | **Lens**: compatibility

Design 5.2 states this choice (an unset `description` is `null`), so it is a known limit. A consumer that validates responses against the brief's schema sees `null` where it expects a string or an absent key. **Suggestion:** no code change. Note it in 0040's README as a documented difference from the brief.

---

### 14. `app/schemas/clients.py:91` — `social_links: null` is refused while `description: null` is accepted
**Severity**: minor | **Confidence**: medium | **Lens**: compatibility

Generated clients that send explicit `null`s for unset fields get a `422 list_type` for a client with no links. That follows the brief (`type: array`), but the two optional fields behave differently. **Suggestion:** accept `null` as `[]`, or state the asymmetry in 5.2.

---

### 15. General — Inputs the brief allows are refused, and the published schema doesn't show the limits
**Severity**: minor | **Confidence**: medium | **Lens**: compatibility

The following are all `422`, and none of it appears in the OpenAPI:
- quoted local parts, domain literals, and special-use or dotless domains (`.test`, `.local`, `localhost`)
- a trailing-dot domain
- scheme-less links

`maxLength: 254` counts characters, while `email-validator` counts UTF-8 bytes, so a 199-character CJK address passes the schema but is refused. **Suggestion:** list the email refusals in 5.2 and the 0040 README. Optionally add `format: uri` or a `^https?://` pattern to the link items.

---

### 16. `tests/unit/test_client_schemas.py:219-225` — The `str(error)` check proves little for the long values
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

Pydantic already truncates long `input_value`s in `str()`, so the 6 over-long cases would pass even without `hide_input_in_errors`. A whole-value substring check also misses a partial echo. The exact-`msg` tests carry the real guarantee. **Suggestion:** `assert "input_value" not in str(error)`. Optionally, check each `msg` against a known set of messages.

---

### 17. General — Links to private hosts and links with credentials are accepted
**Severity**: minor | **Confidence**: medium | **Lens**: security

The probe accepts `http://localhost`, `https://1.2.3.4/`, `https://x.com:0/` and `https://user:pass@x.com/`. Links are never fetched, so there is no SSRF today, and the plan states this choice. **Suggestion:** note in 5.5 that `social_links` are untrusted and never fetched server-side.

---

### 18. `app/schemas/clients.py:95` — `Client`'s `extra="forbid"` is untested, and it publishes `additionalProperties: false`
**Severity**: suggestion | **Confidence**: medium | **Lens**: test-coverage, compatibility

Removing `extra="forbid"` passes every test. Publishing `additionalProperties: false` on a response makes every later field a breaking change for strict clients. **Suggestion:** add a test (`additionalProperties is False`, or `Client(..., extra=1)` raises), and consider keeping `forbid` without publishing it on the response schema.

---

### 19. General — The unknown field's key is echoed in `loc`
**Severity**: suggestion | **Confidence**: medium | **Lens**: security

Design 5.4 allows this, and the body size is capped. **Suggestion:** record it next to "no error message holds a value" in 5.2.

---

### 20. `app/schemas/clients.py:46-54` — `_check_link` folds two checks into one `try` with a sentinel
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

Without a comment, a reader may think the `urlsplit` step is redundant. Only `https:///johndoe` shows why it is needed. **Suggestion:** a `_has_host(value) -> bool` helper, which finding 1's pre-check can also use.

---

### 21. `app/schemas/clients.py:57-58` — `_blank_as_none` has the same name as a different function in `config.py`
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

In `config.py` it is a `BeforeValidator` that strips the value itself. Here it is an `AfterValidator` that relies on stripping having already happened. **Suggestion:** `_empty_as_none`.

---

### 22. `app/schemas/clients.py:65-72` — `BeforeValidator(_nfc)` is listed last but runs first
**Severity**: suggestion | **Confidence**: low | **Lens**: code-quality

A test pins the order. **Suggestion:** optionally use one `_text(max_length, min_length=0)` factory, so the order is written in one place.

---

### 23. `tests/unit/test_client_schemas.py:35-47` — The over-limit cases are listed twice
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

They appear in `INVALID` and in the parameters of `test_each_limit_is_refused_one_over`. **Suggestion:** one table that both tests draw from.

---

### 24. General — `email_key` works only on an already validated email
**Severity**: suggestion | **Confidence**: medium | **Lens**: correctness

On an untrimmed or invalid string it raises `EmailNotValidError`, which would be a `500`. **Suggestion:** say in the 0040 plan that it is always called with `ClientCreate.email`.

---

### 25. General — The red run is a collection error
**Severity**: suggestion | **Confidence**: high | **Lens**: test-coverage

That is acceptable for a new module, and the record gives the right reason. It does mean the gaps in findings 7 and 16 were never shown to be able to fail.

## Per-Lens Results

### Security

**Summary**: Length caps run before the parsers, the messages are constants, and `email_key` stays well under the 512-byte `_id` cap. Display names, quoted local parts, IP literals and special-use domains are refused. The gap is links stored raw after lenient parsing.

**Strengths**: bounded input before parsing; constant messages and `hide_input_in_errors`; `_check_link` catches `ValueError`, so a bad IPv6 literal is a `422`, not a `500`; IDN, fullwidth domains and A-labels share one key; `extra="forbid"`.

**Comments**: finding 1 (major, merged), finding 5 (minor, merged), finding 6 (minor, merged).

**General Findings**: finding 19 (suggestion), finding 17 (minor).

### Correctness

**Summary**: Validator order, the handling of blank descriptions, the response schema and the key's equivalence classes are correct. The real gap is links: what is validated is not what is stored.

**Strengths**: NFC runs before strip and length; the key is deterministic and within the cap; direct `email-validator` closes the display-name hole; non-strings fail with `string_type`; the 73 cases match the record.

**Comments**: finding 1 (major, merged), finding 5 (minor, merged), finding 6 (minor, merged), finding 10 (minor, merged).

**General Findings**: finding 24 (suggestion).

### Test Coverage

**Summary**: The 19 tests and 73 cases match the plan, and every acceptance criterion would fail if broken. Uncovered link inputs and the untraceable Simplify block are the two major gaps. The counts reconcile, the red run fails for the stated reason, and no test was lost.

**Strengths**: maximum and one-over cases with `loc`/`type` pinned; the timing of composition is tested; exact constant `msg`s; mixed-case kept-as-sent tests; numbered blocks match their files, and the coverage change (928 → 977 statements) matches the new module.

**Comments**: finding 1 (major, merged), finding 2 (major, merged), finding 16 (minor), finding 5 (minor, merged), finding 7 (minor, merged), finding 18 (suggestion, merged).

**General Findings**: finding 25 (suggestion). The reviewer added finding 4 (minor).

### Code Quality

**Summary**: Small, focused and consistent with `app/config.py`. Only readability points remain.

**Strengths**: the shared `_normalised` helper; Annotated aliases with constant messages; `email_key` as a pure function; descriptive test names and helpers; separate request and response models.

**Comments**: finding 20, finding 21, finding 22, finding 23 (all suggestions).

**General Findings**: none.

### Documentation

**Summary**: 3.1 and 5.2 mostly match the code and the probe. The Simplify block breaks the record's rules, and several design sentences are imprecise or stale.

**Strengths**: the explanation of why `EmailStr` isn't used is accurate; the 5.2 row matches the OpenAPI exactly; the numbered blocks match their files; the unplanned 2.3 edit and the missed grep are disclosed; no code comments.

**Comments**: finding 2 (major, merged), finding 3, finding 9, finding 8, finding 10 (merged), finding 11, finding 5 (merged) (minor).

**General Findings**: finding 12 (minor).

### Compatibility

**Summary**: No breaking mismatch with the brief. The response is only stricter. The remaining issues are interop edges and the long-term stability of the key.

**Strengths**: `format: email` on both models; the request's `required` matches the brief; every response key is required; the email and links are returned as sent; the pin limits key drift to patch releases; `description: null` is accepted.

**Comments**: finding 7 (minor, merged), finding 14 (minor), finding 13 (minor), finding 18 (suggestion, merged).

**General Findings**: finding 15 (minor).
