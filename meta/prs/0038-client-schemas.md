---
date: "2026-12-08T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0038"
pr_title: "Client Schemas"
status: complete
---

# 0038: Client Schemas

**Stacked branch.** `ticket/0038-client-schemas` is based on
`base/after-0028`, not `master`, and merges into `base/after-0028`.
Tickets 0026 and 0028 are unmerged pending the user (see
`meta/notes/unattended-run-log.md`). Step 3 of epic 0031, after 0037. Built
in lane A of an `/orchestrate` run, in the worktree
`F:\Nevis-lanes\laneA`.

## Summary

- **`ClientCreate`**, the request body of `POST /clients` (0040), in the
  new `app/schemas/clients.py`. Unknown fields are refused, and no error
  message or error text holds a submitted value.
  - `first_name`, `last_name`: trimmed, NFC, 1–100 characters, no control
    characters. Text made only of whitespace and format characters is
    blank.
  - `email`: trimmed, at most 254 characters, a valid address by
    `email-validator` (no display name), **kept as sent**.
  - `description`: trimmed, NFC, at most 2,000 characters; blank is `null`.
  - `social_links`: at most 10, each trimmed, at most 2,048 characters, an
    http(s) URL, **kept as sent**.
- **`Client`**, the response: every key always present, `description`
  `null` and `social_links` `[]` when unset, all six required in the
  OpenAPI schema.
- **`email_key(email)`**, the uniqueness key and the future
  `client-emails` `_id` (0039): `email-validator`'s normalised address, then
  NFKC, `casefold()` and NFKC again.
  - Look-alike, case and `ß`/`ss` variants share a key, the domain included.
  - A key over 512 UTF-8 bytes (OpenSearch's `_id` limit) is refused as an
    invalid email.
  - The key is opaque: passed only as the `_id`, never parsed or validated
    again.
- **Links** are refused, with one constant message, if they hold a
  control, format or whitespace character or a backslash after trimming, or
  if `HttpUrl` and `urlsplit` find different hosts (so IPv6 literals are
  refused too). Userinfo is accepted; link text is untrusted.
- **Deviation from the ticket:** `email-validator` is called directly
  instead of `EmailStr`, which accepts and drops a display name. The plan
  recorded this from a probe.

## Changes

### 1. The schemas

`app/schemas/__init__.py` (new, empty), `app/schemas/clients.py` (new)

- **What:** `ClientCreate`, `Client` and `email_key`, with the helpers
  `_text` (NFC, invisible-only text as blank), `_check_name`,
  `_check_email`, `_same_host`, `_check_link` and `_blank_as_none`. Each
  field is an `Annotated` type: the constraints first, `BeforeValidator(_text)`
  last, so NFC runs before trimming and length. `hide_input_in_errors=True`
  on `ClientCreate`.
- **Why:** the ticket's edge validation (principle 5, ADR-0008). The review
  rounds added the link pre-checks and host comparison (round 1, finding 1:
  what was checked was not what was stored), the invisible and control
  rules for text (round 1, finding 5), the NFKC and `casefold()` key with
  its 512-byte cap (round 1, findings 6 and 7), and the second NFKC (round
  2, finding 1).
- **Effect:** nothing uses the models yet. 0039 keys `client-emails` with
  `email_key`, and 0040 validates `POST /clients` with `ClientCreate` and
  answers with `Client`. Changing `email_key` after 0039 has stored keys
  means re-keying `client-emails` (design 3.1).

### 2. Tests

`tests/unit/test_client_schemas.py` (new, 136 cases)

- **What:** every limit at its maximum and one over; blank, invisible and
  control-character names; missing fields; invalid emails; invalid links
  (each part of the link check pinned on its own); wrong types; an unknown
  field; trimming; the email and links kept as sent; the key's golden
  cases (case, NFC, fullwidth local part and domain, `ß`/`SS`, IDN, the
  Greek iota pair) and its idempotence; the 512-byte key boundary (512
  accepted, 513 refused); NFC and length after NFC; a blank description as
  `null`; no message holding the input; `Client`'s dump and both models'
  schemas.
- **Why:** the acceptance criteria and the review rounds' findings, each
  written first and run red.
- **Effect:** unit 510 → 646; component 113 and integration 43 unchanged.

### 3. Documentation

`meta/research/2026-12-01-search-api-architecture.md`,
`meta/tickets/0031-step-3-write-flows.md`,
`meta/tickets/0039-client-and-email-repositories.md`, this ticket

- **What:** design 3.1 step 1 lists each field's rules; "Email case" gives
  the key's definition, domain folding (a false `409` for `straße.de` and
  `strasse.de`, or a final sigma), the 512-byte refusal, the opaque key and
  the re-keying cost; "Links and text" gives the link checks, trimming,
  ZWJ/ZWNJ, userinfo and output encoding, NFC, blank text, and the known
  limit on format characters inside names and control characters in a
  description. 2.3, 3.1 step 3 and the 4.1 row say `{email key}`; 5.2's
  `ClientCreate` and `Client` rows. Tickets 0031 and 0039 name the email key
  instead of the lower-cased email; 0039 says the key is opaque.
- **Why:** the ticket's documentation requirement and both review rounds.
- **Effect:** 0039 and 0040 take the key and the rules from 3.1.

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`, using
only the `tools` container; `meta/validations/2026-12-08-0038-client-schemas.md`
records each with its exit code. Every block is pasted from its own
never-overwritten output file (`$S/out/NN-*.txt`, files 01–46; 06 was never
written). `git status` ran on the host, read-only, because git doesn't work
inside WSL in the worktree.

| When | Result |
|---|---|
| Before | unit 510, component 113, integration 43; `make check` passed |
| Phase 1 red | `make test-unit` exit 2 on `ModuleNotFoundError: app.schemas`; the other 510 unit tests pass; red-state `I001` only; mypy fails only on the missing module; `app/` unchanged |
| Phase 2 | `make check` 696 passed, 100%; unit 583 |
| Simplify | `_check_link` catches `ValueError` alone; `make check` 696 passed, 100% (block 26, rerun through the helper in round 1) |
| Round 1 fixes | red run: 30 of 41 new cases fail; green: `make check` 739 passed, 100%; unit 626; the reviewer's probe before and after differs only on the fixed cases |
| Close-out (round 2 minors 1, 7, 8) | red run: 3 of 20 new cases fail (the iota key cases); green: `make check` 759 passed, 100%, exit 0; unit 646 |

No integration run: nothing here touches OpenSearch or Ollama. `.env` was
neither read nor changed.

## Review

Two rounds, plus fixes after round 2 without another review.

### Round 1: COMMENT, no critical, 2 major, 15 minor, 8 suggestions

`meta/reviews/prs/0038-client-schemas-review-1.md`

The module was found small and in the project's idioms, and the
`email-validator` choice sound. Fixed in `0188899`:

- **Links were checked after the parsers cleaned them, but stored raw**
  (major, finding 1): a link with a control, format or whitespace
  character or a backslash is refused before parsing, and the two parsers
  must agree on the host.
- **The Simplify block broke the recording rules** (major, finding 2):
  rerun through the helper as block 26, and the record says what the old
  block got wrong.
- **Zero-width and control-only names passed "can't be blank"** (5):
  invisible-only text is blank; control characters in names are refused.
- **Look-alike local parts, and the key as a stored format** (6, 7): NFKC
  and `casefold()`, golden cases, and a 512-byte cap.
- **Record and design wording** (3, 4, 8, 9, 10, 11) and **the lower-cased
  `_id`** in tickets 0031 and 0039 (12): fixed; ADR-0007 left (see below).

Left as comments: the nullable `description` against the brief (13);
`social_links: null` refused while `description: null` is accepted (14);
inputs the brief allows that are refused (15); the `str(error)` check (16);
private hosts and credentials in links (17, now part of round 2's 5);
`Client`'s `extra="forbid"` untested (18); the unknown key in `loc` (19);
and suggestions 20–25.

### Round 2: COMMENT, no critical or major, 11 minor, 3 suggestions

`meta/reviews/prs/0038-client-schemas-review-2.md`

Both majors were confirmed fixed, no accepted link was found where the
parsers disagree on the host, and blocks 26–40 match their files.

**Fixed after round 2, without another review.** The email key becomes a
stored format when 0039 writes `_id`s, so the key and the link tests were
settled now, tests first (validation, "Close-out"):

- **The key wasn't re-normalised after `casefold()`** (finding 1):
  `email_key` applies NFKC again; `ΐ@x.com` and `Ϊ́@x.com` share a key, and
  `email_key(email_key(x)) == email_key(x)` is tested for every golden
  case.
- **Parts of the link check weren't pinned on their own** (7):
  `https://x.com/a\\b`, an inner no-break space and `https://[::1]/` are
  refused cases.
- **The 512-byte cap was pinned loosely** (8): keys of exactly 512 and 513
  bytes, built from U+FDFA and ASCII padding.

Fixed in the documentation:

- **The key is opaque** (2): design 3.1 and ticket 0039.
- **Domain folding and the re-keying cost** (3): design 3.1.
- **Format characters in names, control characters in a description** (4):
  stated in 3.1 as a known limit.
- **Userinfo and untrusted link text** (5): stated in 3.1.
- **Links are trimmed first; only inner whitespace is refused** (6), and
  **ZWJ/ZWNJ are refused** (12): stated in 3.1.
- **The "stored exactly as entered" quote** (10): tickets 0031 and 0038.
- **Block 29's trim note** (13): corrected.

Left as comments: the `str(error)` check (11) and `Client`'s
`extra="forbid"` untested (14).

**For the user: ADR-0007 (finding 9).** It is left as it is, because it
records a past decision, but two lines describe the old key:

- line 77: "lowercased email as the record `_id`"
- line 85: ``save to `client-emails/_create/{email}` first``

Every live document now says "the email key" (design 3.1). Accept leaving
the ADR, or ask for the two lines to read "the email key (design 3.1)" and
`{email key}`.

## Commits on the branch

Base: `base/after-0028`.

| Commit | Message |
|---|---|
| `347a812` | Add approved plan for ticket 0038 |
| `ae648ed` | Add client schemas and the email key (ticket 0038) |
| `a1ea89d` | Document client validation and the email key, tick 0038 plan |
| `33910d4` | Catch ValueError once in the link check (ticket 0038) |
| `6778b17` | Add round 1 review of ticket 0038 |
| `0188899` | Address round 1 review of ticket 0038 |
| `de74e58` | Add round 2 review of ticket 0038 |

The closing commit makes the round 2 fixes (the key's second NFKC and the
new tests), the documentation fixes, records the red run and `make check`
in the validation, adds this document and the run log entry, and closes
the ticket and the plan.
