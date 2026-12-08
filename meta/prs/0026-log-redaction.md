---
date: "2026-12-07T22:30:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0026"
pr_title: "Log Redaction"
status: complete
---

# 0026: Log Redaction

> **Not merged.** Review round 3 still has one major finding: a card
> number followed by its expiry date or CVV is written in clear
> (`Card 4111 1111 1111 1111 12/27`, `Paid 4242 4242 4242 4242 123`). The
> card pattern's optional 1-3 digit tail takes in the expiry or CVV, Luhn
> fails on the longer string, and the card inside it is never tried.
> Under the unattended rule, this branch is not merged into `master`
> (which stays at "Complete ticket 0025"). The new base is
> **`base/after-0026`**, created from this branch. Later tickets branch
> from it and merge into it until the user decides what to do with 0026.
>
> **Suggested fix (from review 3):** allow the card pattern's digit tail
> only with no separator (`(?:\d{1,3})?`), and in the card callback check
> Luhn on each 13-19 digit window that starts on a group boundary,
> redacting only the window that passes. Add the four probe lines from
> review 3 as hit cases, and pin `years 2023 2024 2025 2026` as a hit or
> as kept.

## Summary

- **One `RedactionFilter` on the root handler** cleans every record,
  ours, uvicorn's and the libraries', before it is written. It renders the
  message, exception and stack text itself and returns a redacted copy of
  the record, so the formatter only sees clean text and caplog still gets
  the original. If redaction fails it writes the fixed line
  `Log record could not be redacted` and never raises.
- **By key:** the record's context fields and the message's structured
  arguments are walked, nested dicts, lists, tuples, sets, dataclasses and
  pydantic models included, and each listed key gets its strategy: `mask`
  (`j***@neviswealth.com`), `redact` (`[REDACTED]`) or `hash`
  (`hmac-sha256:<hex>`). Credential names are always redacted, whatever
  the setting says.
- **By pattern:** URL user info, emails (with `@` or `%40`), upper-case
  IBANs, Luhn-valid cards and prefixed phone numbers are replaced in the
  message, tracebacks, stack text and every context string.
- **Two new settings:** `LOG_REDACT_FIELDS` (`name[:strategy]`,
  comma-separated) and `LOG_REDACT_HMAC_KEY` (a secret, required when any
  field uses `hash`). `Settings` uses `hide_input_in_errors=True`, so a
  settings error names the variable but never shows the value.
- **Three review rounds:** round 1 had 9 majors and round 2 had 3, all
  fixed. Round 3 has 1 major, open (above).

## Changes

### 1. The filter

`app/logging/redaction.py` (new)

- **What:** `RedactionFilter(fields, hmac_key)`. `filter()` returns
  `redacted(record)`, or `unredactable(record)` on any exception.
  `redacted` copies the record without its context, walks a non-str
  message and any structured arguments by key, renders the message with
  `getMessage()` and scrubs it, renders and scrubs the traceback into
  `exc_text`, scrubs the stack, then puts the walked context back.
  `walk` turns everything into JSON-safe data: dicts with str keys, lists,
  str, numbers, dates and `None`; exceptions and other objects become
  their text and go through the patterns. `scrub` applies, in order,
  `USERINFO`, `EMAIL`, `IBAN`, `CARD` (with a Luhn check) and `PHONE`.
  `is_credential` matches `ALWAYS_REDACTED` and the `CREDENTIAL` pattern
  (`password`, or ending in `_token`, `_secret` or `_api_key`).
  `is_header_pair` reads a two-item list or tuple as a name and value only
  when the first item is a credential name.
- **Why:** design 6.5 and the OWASP Logging Cheat Sheet: sanitise
  centrally, not at each call site; secrets are never logged (ADR-0009).
  The formatter renders the message and the exception after the filters
  have run, so the filter must render them itself (plan, Key
  Discoveries). A filter that raises propagates to the logging call, so it
  catches its own errors and fails closed.
- **Effect:** every logger that reaches the root handler is covered,
  including uvicorn's startup and shutdown tracebacks, which arrive as
  text in the message. Walked message arguments render as plain data (a
  tuple as a list, a dataclass as a dict).

### 2. The handler

`app/logging/setup.py`

- **What:** `json_handler(redaction)` builds the stdout handler with the
  formatter and the filter. `configure_logging(level, redaction)` puts it
  alone on the root. `RESERVED_ATTRS` (python-json-logger's plus
  `color_message`) moves to module level so the filter can tell context
  fields from the record's own.
- **Why:** 0025's single root handler is the one place the filter plugs
  in.
- **Effect:** `configure_logging` takes a second argument. Its callers are
  `app/asgi.py` and the tests.

### 3. Settings

`app/config.py`, `.env.example`

- **What:** `log_redact_fields` (a `dict[str, Strategy]`, parsed from the
  comma-separated string with `NoDecode`; blank names, unknown strategies
  and duplicates are rejected) defaults to
  `email:mask,first_name,last_name,full_name,description,social_links,title,content,summary,embedding_chunks,q,query,query_text`.
  `log_redact_hmac_key` is a `SecretStr | None`; a blank value counts as
  unset, and a field validator requires it when `hash` is used.
  `model_config = SettingsConfigDict(hide_input_in_errors=True)`.
- **Why:** ticket requirements and ADR-0008: an invalid value stops
  startup and names the variable. A settings error happens before logging
  is set up, so the filter can't catch an echoed value (0025 review).
- **Effect:** existing `.env` files keep working (both settings are
  optional). `app/config.py` imports `Strategy`, `STRATEGIES` and
  `field_key` from the filter module (an open review minor).

### 4. The entry point

`app/asgi.py`

- **What:** builds `RedactionFilter(settings.log_redact_fields,
  settings.log_redact_hmac_key)` and passes it to `configure_logging`.
- **Why:** the process-wide setup stays at the entry point, as in 0025.
- **Effect:** none on `create_app`.

### 5. Tests

`tests/unit/test_redaction.py` (new), `tests/unit/test_logging.py`,
`tests/unit/test_config.py`, `tests/unit/test_asgi.py`

- **What:** `test_redaction.py` covers the default fields nested in
  dicts, lists and objects, the three strategies, the always-redacted
  names and header pairs, message arguments, each pattern's hits and a
  `KEPT` list (durations, counts, ports, epochs, task IDs, IPs, UUIDs,
  hashes) on both the message and the context paths, third-party loggers,
  and the fail-closed line with an exception and a stack.
  `test_config.py` covers the two settings' accepted and rejected values
  and that a settings error doesn't show the value. `test_logging.py` and
  `test_asgi.py` cover the handler and the wiring.
- **Why:** test first (CLAUDE.md rule 3).
- **Effect:** 403 unit and component tests, coverage 100%.

### 6. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:** the README's "Configuration" describes both variables, the
  strategies, the always-redacted names, the pair rule, each pattern and
  what it keeps, and the fixed line. Design 6.5 describes the filter, with
  the IBAN and phone patterns now required, and the card pattern; 6.7 has
  the two variables' rows, the default list now with `full_name`,
  `embedding_chunks`, `query` and `query_text`.
- **Why:** the docs match the code.
- **Effect:** none on code.

### 7. Ticket, plan and validation

- **Ticket** 0026: `review`, not `done`, since it isn't merged. All
  criteria ticked. AC3 and AC5 have notes saying where they are met only
  in part.
- **Plan** `meta/plans/2026-12-07-0026-log-redaction.md`: a "Changes After
  Review" section for rounds 1 and 2; the Key Discoveries note on how the
  final patterns differ now lists every change (round 3 minor);
  `complete`.
- **Validation** `meta/validations/2026-12-07-0026-log-redaction.md`:
  every command and its output, with the review fixes and three simplify
  passes.

## Tests and validation

All commands ran in WSL Ubuntu through `make` or `docker compose`; the
validation file records each with its exit code.

**Red run (Phase 1).** With no change under `app/` or to `.env.example`:
`make lint` failed only on ruff's `I001` for the missing names;
`make typecheck` only on the names this ticket adds; `make test-unit`
stopped at collection, exit 2 (on `DEFAULT_REDACT_FIELDS` from
`app.config`, hit before `app.logging.redaction`). Two tests passed that
should have failed; they were fixed, and the second red run had 23
planned failures and 232 passes.

**Green runs.**

| When | Result |
|---|---|
| Phase 2 | `make check`: 316 passed, 100%, exit 0; `make test-integration`: 41 passed |
| First simplify | `make check`: 316 passed, 100%, exit 0 |
| Round 1 fixes | red: 24 failed; green: `make check` 338 passed, 100%; integration 41 passed |
| Second simplify | `make check`: 338 passed, 100%, exit 0 |
| Round 2 fixes | red: 37 failed; green: `make check` 403 passed, 100%; integration 41 passed |
| Third simplify (`b0954f8`) | `make check`: 403 passed, 100%, exit 0 |

**Command checks on the dev stack (Phase 3), before and after.**

1. A normal start: every line JSON, `Startup check passed`, no
   `[REDACTED]` or `***@`, so the patterns catch nothing ordinary.
2. uvicorn's access line with an email in the query: `jane.doe` before,
   `j***@neviswealth.com` after. (AC4 on the real process)
3. A failed start with `OLLAMA_URL=http://jane.doe@ollama.invalid:11434`:
   the text traceback in `uvicorn.error`'s `event` held the address before,
   and holds `http://[REDACTED]@ollama.invalid:11434` after round 1.
4. `hash` without `LOG_REDACT_HMAC_KEY`: before, the setting was ignored;
   after, startup fails at once in plain text naming
   `log_redact_hmac_key`. (AC2)
5. An invalid `OPENSEARCH_URL`: before, the error showed `input_value`;
   after, it names `opensearch_url` and `grep` finds no value. (AC6)

**Dev stack.** The stack stopped several times. The validation record
traced it to WSL's default `vmIdleTimeout` of 60 s: the VM shuts down
about a minute after the last `wsl` call. The fix is a host setting, not
part of the repo (see the run log).

## Review

Three rounds, over the security, correctness, test-coverage,
code-quality, architecture and documentation lenses.

### Round 1: COMMENT, 9 major, 11 minor, 6 suggestions

`meta/reviews/prs/0026-log-redaction-review-1.md`

A probe with the default fields leaked data in 15 of 16 shapes. Fixed:

- **Objects in the context** (major): dataclasses and pydantic models are
  walked by their fields; exceptions, bytes and other objects become text
  and go through the patterns.
- **Context strings weren't scanned** (minor): the patterns now run on
  every context string.
- **Default fields** (major): `full_name`, `embedding_chunks`, `query` and
  `query_text` added; a dotted key (`email.parts`) matches by its first
  part. Design 6.7 updated.
- **URL user info with a dotless host** (major): any `user@` after `://`
  becomes `[REDACTED]@`, before the email pattern runs.
- **`%40` emails** (major): masked.
- **Card length and `tel:+`** (major): 16+ digit runs and `tel:+` caught
  (the unbounded pattern was replaced in round 2).
- **README and design 6.5 promised "any run of 9 or more digits"**
  (2 majors), plus the `api_key` and opening-sentence README minors:
  rewritten.
- **API keys and headers** (major): `apikey`, `authorization`, `cookie`,
  `set_cookie`, `password`, `token` and `secret` always redacted; bytes
  keys and ASGI header tuples read by name; a dict message walked by key.
- **Fail-closed tests** (major): tested with an exception and a stack,
  with a mutation check.

### Round 2: COMMENT, 3 major, 22 minor, 7 suggestions

`meta/reviews/prs/0026-log-redaction-review-2.md`

Round 1's majors were found resolved. Fixed:

- **Format args** (major): an API key passed as `%s` or `%(token)s` was
  written in clear. Structured arguments are now walked by key before
  rendering.
- **Over-eager phone pattern** (major): the unbounded pattern redacted
  durations, counts, ports and epochs. It is replaced by a bounded phone
  pattern (a `+`, `%2B` or leading `0`, 9-15 digits, or a North American
  form) and a card pattern (13-19 digits starting 2-6, Luhn). A `KEPT`
  list pins ordinary values on both paths.
- **Out-of-date plan** (major): the plan has a "Changes After Review"
  section and its Phase 3 expectations match the code.
- **Minors:** any `(str, x)` tuple was read as a pair (now only with a
  credential name); credential names had to match exactly (now also
  `password` anywhere and `_token`, `_secret`, `_api_key` endings); the
  README's "numbers logged as numbers" sentence.

### Round 3: COMMENT, 1 major, 14 minor, 5 suggestions

`meta/reviews/prs/0026-log-redaction-review-3.md`

Round 2's majors were found resolved. Fixed in this close-out
(documentation only): the plan's Key Discoveries note now lists every way
the final patterns differ, and the plan is `complete`.

Open, and the reason the ticket isn't merged:

- **Card plus expiry or CVV leaks** (major): see the note at the top.

Left as comments (minors and suggestions):

- **Luhn false positives** on runs of 4-digit groups starting 2-6, about
  one in ten (`years 2023 2024 2025 2026` gives `years [REDACTED]`).
- **Amex and Diners in 4-6-5 / 4-6-4 grouping** aren't caught (the
  contiguous form is).
- **Phones** with a bracketed leading area code, after `Tel.`, or after
  `%20` are missed; the leading-0 and North American branches catch some
  non-phones.
- **The credential-name rule** misses camelCase and `_key` names
  (`accessToken`, `secret_key`) and catches `password_policy` and
  `next_page_token`; no test pins the `$` anchor.
- **Walked args change type** (a tuple renders as a list); a `Decimal`
  under `%(amount).2f` fails closed. Nothing in `app/` logs structured
  args yet.
- **Two bare str args** (`"%s: %s", name, value`) bypass the key rules. No
  call site does this.
- **Walking a mapping expands a Starlette `Request`** into its whole
  scope, `query_string` included. Relevant for 0027: log chosen fields, or
  walk only plain dicts, dataclasses and models.
- **Test gaps:** a dict among several args, the 13-digit card minimum, the
  list-hash test's absence and distinctness checks.
- **Structure:** `is_structured` repeats `walk`'s type list; config
  imports the naming contract from the filter module and validates with
  `field_key` while the filter matches with `lookup_key`; Luhn as a
  one-liner; `scrub`'s order hidden in nested calls; `redacted()` assigns
  `msg` and `args` twice.
- **Round 2 minors not otherwise recorded**, accepted for now: the asgi
  HMAC wiring test, mask overrides a test can't tell from redact,
  non-str messages, the `Set` arm, other fail-closed triggers, the
  fail-closed line dropping 0027's `request_id`, the one-handler filter,
  the double hash-key check, `walk` doing two jobs, public generic helper
  names, lower-case IBANs and non-ASCII emails, encoded phone separators,
  colliding scrubbed keys, USERINFO running past the URL, IBAN running
  into following words, a set's hash depending on `PYTHONHASHSEED`, and
  no minimum length for `LOG_REDACT_HMAC_KEY`.

## Commits on the branch

| Commit | Message |
|---|---|
| `dfcb398` | Add approved plan for ticket 0026 |
| `14b2898` | Redact personal data and secrets from every log record (ticket 0026) |
| `f2ec4af` | Document log redaction settings, tick 0026 plan |
| `b44a781` | Simplify redaction strategy names and field parsing (ticket 0026) |
| `176bd51` | Add round 1 review of ticket 0026 |
| `e253a7e` | Address round 1 review of ticket 0026 |
| `5087c2e` | Render redacted messages with getMessage (ticket 0026) |
| `bb2c09d` | Add round 2 review of ticket 0026 |
| `f5cce8c` | Address round 2 review of ticket 0026 |
| `b0954f8` | Tidy redaction helpers (ticket 0026) |
| `17b39bd` | Add round 3 review of ticket 0026 |

The closing commit adds this document and the run log entry, completes
the plan's Key Discoveries note, closes the plan, and sets the ticket to
`review`. It is not merged; `base/after-0026` is created from it.
