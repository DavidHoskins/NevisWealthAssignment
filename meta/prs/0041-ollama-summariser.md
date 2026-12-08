---
date: "2026-12-08T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0041"
pr_title: "Ollama Summariser"
status: complete
---

# 0041: Ollama Summariser

> **Not merged.** Review round 3 still had one major finding. The marker
> regex `<(?={GAP}/?{GAP}{WORD})` had two adjacent loops over the same
> class, so a `<` followed by a long run of whitespace or invisible
> characters backtracked in quadratic time: 2.2 s of blocked event loop for
> one 20,000-character content, outside the summary timeout. It is **fixed
> in this close-out, test first, but not re-reviewed**: the `/` is now
> grouped with its gap, `<(?={GAP}(?:/{GAP})?{WORD})`, which keeps every
> match and scans in linear time.
>
> Under the unattended rule, this branch is not merged into
> `base/after-0028`. The new base is **`base/after-0041`**:
> `base/after-0028` plus this ticket, stacked on `base/after-0028`.
> `master` is unchanged. Later tickets branch from `base/after-0041` and
> merge into it.
>
> **Recommendation: accept it.** The fix is one token, the new test fails
> at 2.2 s before it and passes after, every earlier marker case still
> passes, and `make check` passes.

Built in lane B (worktree `F:\Nevis-lanes\laneB`), from `base/after-0028`
at "Complete ticket 0037". Ticket 0038 was merged into `base/after-0028`
in lane A meanwhile. Of this branch's files, both change only the design
document and the run log.

## Summary

- **`app/summarizer/`:** a `Summarizer` protocol, `summarise(title,
  content) -> str`, and `OllamaSummarizer` on the startup context's Ollama
  client. Nothing calls it yet; 0043 wires it into uploads.
- **The 3.3 request, as 0033 measured it:** `POST /api/generate` with the
  exact system prompt, the prompt `<document>\n{title}\n\n{content}\n</document>`,
  `stream: false`, `truncate: false`, `shift: false`, and options named
  exactly `num_ctx`, `num_predict` and `temperature`.
- **Markers can't close the block early.** In the joined title and content,
  every `<` that begins `document` or `/document` is escaped as `&lt;`, in
  any case, with or without `>`, skipping whitespace and invisible
  characters. Only Unicode lookalikes remain a known limit.
- **The reply is checked:** status `200`, a JSON object, a string
  `response`, `done: true`, a non-empty summary, `done_reason` `stop` or
  `length`. A `length` reply is cut to its last full sentence (an end
  followed by whitespace) and logged at `INFO`; with no full sentence it
  is a `502`.
- **Failures map to 0037's errors:** unreachable `DependencyUnavailable`
  (`503`), timed out `DependencyTimeout` (`504`), anything else
  `DependencyFailed` (`502`). `fields` hold only Ollama's `error`,
  `status_code`, `done_reason` (strings cut to 500 characters) and
  `eval_count` (an `int` only), never document text.
- **Four new settings:** `SUMMARY_NUM_CTX` (8192), `SUMMARY_MAX_TOKENS`
  (150, below `SUMMARY_NUM_CTX`), `SUMMARY_TEMPERATURE` (0.2, 0 to 2) and
  `SUMMARY_TIMEOUT_SECONDS` (110).
- **Three review rounds,** each with majors. Rounds 1 and 2 fixed; round
  3's fixed here, not re-reviewed (above).

## Changes

### 1. The summariser

`app/summarizer/__init__.py`, `app/summarizer/protocol.py`,
`app/summarizer/ollama.py` (all new)

- **What:** `Summarizer`; `OllamaSummarizer.request_body`, `summarise` and
  `generate`; `build_prompt` and `escape_markers`; `last_full_sentence`;
  `checked`, which validates the reply; `text_field` and `count_field` for
  the error fields. `generate` runs the post under
  `asyncio.timeout(SUMMARY_TIMEOUT_SECONDS)` with `timeout=None`, so the
  shared client's 5 s default doesn't apply and the bound covers the whole
  call.
- **Why:** design 3.3, 4.1 and 6.1; ADR-0006 and ADR-0008; spike 0033.
- **Effect:** 0043 can call it on upload. The escape runs synchronously,
  now in linear time.

### 2. Settings

`app/config.py`, `.env.example`

- **What:** the four settings, validated (positive integers, a finite
  temperature from 0 to 2, a positive finite timeout);
  `SUMMARY_MAX_TOKENS` must be below `SUMMARY_NUM_CTX`, naming
  `summary_max_tokens`.
- **Why:** 3.3 and 6.7; an invalid value stops startup rather than failing
  every upload (ADR-0008).
- **Effect:** none on existing settings.

### 3. The fake

`tests/fakes.py`

- **What:** `FakeSummarizer`, which records `(title, content)` and can be
  set to raise.
- **Why:** 0043's unit and component tests.

### 4. Tests

`tests/unit/test_summarizer.py` (new), `tests/integration/test_summarizer.py`
(new), `tests/unit/test_config.py`

- **What:** unit tests for the request and option names, the timeout
  bound, `stop` and `length` replies, `last_full_sentence`, every unusable
  reply and its `fields`, the error statuses, timeout, refused connection
  and other transport errors, the marker cases (30, including two markers
  and the combining grapheme joiner), the split marker, kept brackets, the
  linear-time escape, and the fake. Config tests for the defaults, the
  environment and each invalid value. Integration: a one-page bill gives a
  non-empty summary, and digit-dense content over the context is refused
  with `400` and one of Ollama's two known messages.
- **Why:** test first (CLAUDE.md rule 3).
- **Effect:** 728 unit and component tests, coverage 100%; 45 integration
  tests.

### 5. Documentation

`README.md`, `meta/research/2026-12-01-search-api-architecture.md`

- **What:** the README's "Summaries" paragraph: settings, the cut, and
  which failure is `502`, `503` or `504`. Design 3.3 (the call, the
  escaping and its known limit, the checks, the cut, the log line, the
  timeout and queue time, the errors' `fields`), 6.1, 6.7 and 7.1.
- **Why:** the docs match the code.

### 6. Ticket, plan and validation

- **Ticket** 0041: `review`, not `done`, since it isn't merged. All seven
  criteria ticked.
- **Plan** `meta/plans/2026-12-08-0041-ollama-summariser.md`: "Changes
  After Review" for each round and the close-out; its sketch matches
  `ollama.py`; `complete`.
- **Validation** `meta/validations/2026-12-08-0041-ollama-summariser.md`:
  every command and its output, each round's fixes and the close-out red
  run and `make check`.

## Tests and validation

All commands ran in WSL Ubuntu through `make`; the validation file records
each with its exit code.

**Red run (Phase 1).** With nothing under `app/` changed: 27 unit tests
failed (24 new config cases and 3 changed tests), every other passed; lint
and mypy failed only on the missing module and settings. The summariser
test modules failed at collection.

**Green runs.**

| When | Result |
|---|---|
| Before | `make check`: 623 passed, exit 0 |
| Phase 2 | `make check`: 690 passed, 100%, exit 0; `make test-integration`: 44 passed, 1 failed (below) |
| Integration fix | `make check`: 690 passed; `make test-integration`: 45 passed |
| Round 1 fixes | red 23 failed; `make check`: 706 passed, 100%; `make test-integration`: 45 passed |
| Round 2 fixes | red 13 failed; `make check`: 722 passed, 100%, exit 0 |
| Close-out | red 4 failed (the long gap at 2.26 s and 2.19 s, and the joiner); `make check`: 728 passed, 100%, exit 0 |

The first integration run failed on wording only: Ollama 0.40.19 refused
the over-long prompt with `400` and "the prompt is longer than the context
length currently available to the model", not 0033's "exceeds the
available context size". The test now accepts exactly those two messages.
The integration test hasn't changed since round 1, so it wasn't rerun.

## Review

Three rounds. No separate simplify pass ran; round 2 stood in for it.

### Round 1: COMMENT, 1 major, 16 minor, 3 suggestions

`meta/reviews/prs/0041-ollama-summariser-review-1.md`

- **A `length` reply cut right after a decimal point was kept as a full
  sentence** (major). A sentence end now counts only if whitespace follows
  it. Fixed.
- **Fixed minors:** the marker regex (partial and `<`-containing tags),
  a hanging connect documented as `504`, the timeout and integration test
  assertions, the unusable-reply `fields`, sentence-end cases, the decode
  error kept as cause, capped string `fields`, the validation record, and
  the README's cut.
- **Left:** time queued in Ollama counts against the timeout (to 0043);
  the `Summarizer`/`summarise` spelling; module layout.

### Round 2: COMMENT, 2 major, 7 minor, 8 suggestions

`meta/reviews/prs/0041-ollama-summariser-review-2.md`

- **Design 3.3's "exactly one ASCII `<document`" was false** (major).
  The escape no longer stops at a word boundary and skips `Cf` characters.
  Fixed.
- **The plan described the pre-round-1 code** (major). Fixed.
- **Fixed minors and suggestions:** a marker split across the
  title/content join (escape the joined body once), a timeout test that
  failed slowly or hung, the README's one-sentence `502` and unresolvable
  host, `eval_count` `true` (`count_field`), ASCII `'` and `]` tested.

### Round 3: COMMENT, 1 major, 3 minor, 6 suggestions

`meta/reviews/prs/0041-ollama-summariser-review-3.md`

Both round 2 majors were found resolved.

- **Quadratic backtracking in `MARKER`** (major): see the note at the top.
  Fixed in this close-out, test first, not re-reviewed.
- **Invisible characters outside `Cf`** (minor): the class now also holds
  U+034F, U+115F, U+1160, U+180B–U+180F, U+2800, U+3164 and
  U+FE00–U+FE0F, with a test case. Design 3.3 says only lookalikes remain
  a known limit. Fixed.
- **Every marker case held one marker** (minor): a two-marker case now
  fails `count=1`. Fixed.
- **The plan's escapes were shown as literal characters** (minor): now
  written as `\u` escapes. Fixed.

### Left open (minors and suggestions)

- **Lookalike letters** (a full-width `<`, a Cyrillic letter in
  `document`) can still form a marker; plain-text injection works anyway
  (4.1).
- **Abbreviations count as sentence ends** ("Dr. Smith"): the summary is
  shorter, never wrong. Markdown or CJK sentence ends aren't recognised.
- **Time queued in Ollama counts against the timeout**; left to 0043.
- The test's own marker regex can't see `Cf` markers (round 3, 5); the
  timeout test proves a bound under 1 s, not the setting itself (7).

## Commits on the branch

| Commit | Message |
|---|---|
| `df26323` | Add approved plan for ticket 0041 |
| `c7be56e` | Add the Ollama summariser (ticket 0041) |
| `b2c6966` | Document the summariser and its settings, tick 0041 plan |
| `ffe3c4e` | Add round 1 review of ticket 0041 |
| `52c6124` | Address round 1 review of ticket 0041 |
| `6c70be0` | Add round 2 review of ticket 0041 |
| `fe15b8f` | Address round 2 review of ticket 0041 |
| `3e63c3f` | Add round 3 review of ticket 0041 |

The closing commit adds this document and the run log entry, fixes round
3's major and minors 2–4, closes the plan, and sets the ticket to
`review`. It is not merged; `base/after-0041` is created from it.
