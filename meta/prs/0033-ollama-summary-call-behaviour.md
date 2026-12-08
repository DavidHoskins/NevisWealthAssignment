---
date: "2026-12-08T00:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0033"
pr_title: "Ollama Summary Call Behaviour"
status: complete
---

# 0033: Ollama Summary Call Behaviour

## Summary

A spike, run by hand with curl against the dev stack's Ollama 0.40.19 and
`qwen2.5:1.5b` on CPU, using the summary call design 3.3 describes. It
answers six questions before 0041 writes the summariser. All documents
are synthetic.

| # | Question | Answer |
|---|---|---|
| 1 | The reply's fields | `response`, `done`, `done_reason`, `context`, `prompt_eval_count` (which includes cached tokens), `prompt_eval_cached_count`, `eval_count` and four durations in ns |
| 2 | Time and memory | bill 7.5–8.0 s cold, 4.5–6.8 s warm; English at the cap 29.5–32.1 s; Ollama 325 MiB idle, 1.6–3.6 GiB loaded at 8192 |
| 3 | Input past `num_ctx` | **cut off silently**: `200`; keeps the first 4 tokens and the **end**, shortened to `num_ctx/2+2`; the system prompt is lost. `truncate: false` turns it into a `400`. Largest fit: about 32,600 characters of English, 9,687 of digits |
| 4 | Reaching `num_predict` | `done_reason` `length`, cut mid-word; 7 of 15 summaries hit 150 tokens, because the model doesn't keep to 2–3 sentences |
| 5 | Errors | unknown model `404`; malformed JSON `400`; no model `404`; wrongly typed option `500`; misspelt option `200` and ignored; a client timeout makes Ollama stop the work |
| 6 | Prompt injection | **followed in 6 of 6 runs**, with or without an early `</document>` |

Recommended: `SUMMARY_TIMEOUT_SECONDS` **110** (the slowest allowed
summary is 50.9 s cold, ×2); `SUMMARY_NUM_CTX` 8192 and
`DOCUMENT_CONTENT_MAX_CHARS` 20,000 stay; the call sends `truncate:
false` and `shift: false`.

**Decisions for review** (the recommended option each time, taken by the
orchestrator):

1. **`done_reason` `length`:** keep the summary up to its last full
   sentence and log it; `502` if nothing is left.
2. **Dense content that doesn't fit 8192:** fails loudly with `502` (not
   `422`). The context and the cap stay.
3. **`SUMMARY_TIMEOUT_SECONDS`:** 110.
4. **ADR-0006:** amended with `truncate: false`, as a factual fix.
5. **Prompt injection works** and the summary can be fully replaced by
   text the uploader controls. The markers are escaped and the reply
   checked; the rest is a known limitation (8.7).
6. **Memory:** Ollama reached 3.6 GiB, so the stack used 6.1–6.7 GiB, at
   or over design 1.5's "about 6 GB".

No app code changes: every file on the branch is under `meta/`.

## Changes

### 1. Plan

`meta/plans/2026-12-08-0033-ollama-summary-call-behaviour.md` (new)

- **What:** eight phases: before state; the reply, time and memory;
  input past `num_ctx`; `num_predict`; errors; prompt injection;
  clean-up, after state and notes; the design edits. The request builder,
  documents, filters and recommendation rules are fixed in it, before
  anything is measured.
- **Why:** the spike's method and controls, set in advance.
- **Effect:** none outside this ticket. This commit sets it to `complete`.

### 2. Notes

`meta/notes/2026-12-08-0033-ollama-summary-call-behaviour.md` (new)

- **What:** the six answers; a measurements table per document shape
  (characters, tokens, tokens per character, times cold and warm, memory);
  whether "nothing is silently cut off" holds (only for English, and with
  `truncate: false` for everything); an errors table with the status each
  maps to; the recommendation from the plan's rules; every command and
  output as run; every helper in full.
- **Why:** the ticket asks for the answers, with proof, under
  `meta/notes/`.
- **Effect:** 0041, 0042 and 0043 build on it.

### 3. Validation

`meta/validations/2026-12-08-0033-ollama-summary-call-behaviour.md` (new)

- **What:** the ollama container before and after (version, model, digest,
  size, `modified_at`, the volume's files and bytes, `/api/ps`, memory,
  `make ps`), a comparison table, and the Phase 8 checks.
- **Why:** rule 3: work with no code is checked by commands, before and
  after.
- **Effect:** shows the model is unchanged, none is loaded, and nothing
  was pulled or reconfigured.

### 4. Design

`meta/research/2026-12-01-search-api-architecture.md`

- **What:**
  - **Summary:** "nothing is silently cut off" now names `truncate:
    false`.
  - **1.5:** the measured Ollama memory and the stack total.
  - **3.3 When:** the measured times replace "3–15 s".
  - **3.3 Call:** the exact system prompt and prompt layout, and
    `truncate: false` and `shift: false`.
  - **3.3 Why `num_ctx`:** the real default (4096), what happens past the
    limit (the end is kept), and that the cap fits only English.
  - **3.3 Checking the output:** the reply checks and the `length`
    decision.
  - **3.3 Failures:** Ollama's real statuses, the timeout behaviour and
    110 s.
  - **4.1, prompt injection row:** the 6 of 6 result.
  - **6.7:** `DOCUMENT_CONTENT_MAX_CHARS` no longer claims to fit
    `SUMMARY_NUM_CTX`.
  - **8.7:** the injection result, and dense content failing with `502`.
- **Why:** the plan's "in every case" edits, plus each contradiction.
- **Effect:** 0041 builds the call from 3.3. The 6.7 default for
  `SUMMARY_TIMEOUT_SECONDS` is still 60 until 0041 changes it.

### 5. ADR-0006

`meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`

- **What:** the context-window bullet adds `truncate: false`, and a dated
  "Later changes" line records why.
- **Why:** "input is never silently cut off" holds only with it (0033).
- **Effect:** none on code until 0041.

### 6. Tickets 0041, 0042, 0043

- **What:**
  - **0041:** the exact prompt and layout with escaped markers;
    `truncate: false` and `shift: false`; the reply checks; the `length`
    handling; the 110 s default; a test pinning the option names;
    Ollama's statuses mapped to `502`/`503`/`504`.
  - **0042:** dense content under the cap can fail with `502`.
  - **0043:** the same, the timings, and prompt injection: what is in
    scope and what is a known limitation.
- **Why:** each ticket said it would follow 0033's notes.
- **Effect:** none until those tickets are planned.

### 7. Ticket 0033 and plan: closed

This commit sets ticket 0033 to `done`, with its four acceptance criteria
ticked, and the plan to `complete`, with its user-review item ticked for
the unattended run.

## Tests and validation

There's no production code, so there are no tests (rule 3 applies to
code). The proof is the recorded output, checked against controls:

- **Cold against warm:** the model is unloaded before each cold run;
  `/api/ps` reads `none` and `load_duration` is non-zero only when cold.
- **Cut or not:** token counts measured on text that fits predict the
  count past the limit; past it, every count read 4,098. `prose40`'s two
  halves show the model read only the second.
- **The cache:** an identical request against uniquely tagged ones.
- **The queue after a timeout:** the next request took its usual warm
  time.
- **Memory:** sampled every 0.2 s by the same measure `docker stats` uses.
- **The state is restored:** the After output matches the Before.
- **The record:** a script checked that every output line pasted into the
  notes and validation appears in the raw output; it found two copying
  errors, since fixed.

**Unexpected findings:**

- **Ollama keeps the end of an over-long prompt**, not the start, and
  drops the system prompt with it, so the summary ignores the
  instructions.
- **`truncate: false` refuses only a prompt over `num_ctx`**, not one that
  leaves less than `num_predict`; `shift: false` covers that case.
- **A misspelt option is accepted and ignored**, so `num_ctx` falls back
  to 4096 without an error.
- **A wrongly typed option is a `500`.**
- **Memory rises over consecutive calls** (1.6 to 3.6 GiB) and falls back
  when the model is unloaded.

**`make check` is unaffected:** 558 passed, coverage 100%, `(exit 0)`.
Only files under `meta/` changed.

## Spike check

This is a spike, so the simplify and review stages were skipped. Instead,
the orchestrator checked that every check the plan calls for was run and
recorded, each with its command, output and exit code:

| Plan check | Recorded in | Result |
|---|---|---|
| Phase 1: before state | validation, Before | pass |
| Phase 2: questions 1 and 2, twelve timed runs, cache, default context | notes, 1 and 2 | pass |
| Phase 3: 3a–3c, 3e | notes, 3 | pass |
| Phase 3: 3d, the largest fit | notes, 3d | pass on the rerun (`p3b.sh`); the first run is recorded and unused |
| Phase 4: question 4 | notes, 4 | pass, plus the extra `p4b.sh` |
| Phase 5: question 5, errors and timeout | notes, 5 | pass |
| Phase 6: question 6, six injection runs | notes, 6 | pass (6 of 6 followed) |
| Phase 7: clean-up, after state, notes | validation, Clean-up and After | pass (After re-run after `p4b.sh`) |
| Phase 8: grep, `make check`, `git status`, `make ps` | validation, Phase 8 | pass |

- **The 3d rerun:** the planned bisection didn't measure the fit. Ollama
  cut every over-long probe to 4,098 tokens, so each "fit". The guard
  meant to catch that was broken: its `awk` looked for `numbers chars
  5000` while `ratio.py` prints `numbers:5000`, so the prediction was
  empty and the check always passed. The counts didn't rise with N, so by
  the plan's rule the result wasn't used. `p3b.sh` reran it with
  `fit2.py` (`fit.py` plus `truncate=false`), which gave 9,687 characters
  and the 50.9 s cold time the timeout rule uses.
- **The extra check, `p4b.sh`:** six runs with `num_predict` 400, outside
  the plan, to see how long summaries are when not cut (157–381 tokens).
  It informs the `length` decision. The After state was taken again after
  it.

## Commits on the branch

| Commit | Message |
|---|---|
| `d80a585` | Add approved plan for spike 0033 |
| `3f5e531` | Record spike 0033: Ollama summary call behaviour |

This walkthrough's commit adds this document, carries the findings into
tickets 0041–0043, amends ADR-0006, and closes the ticket and the plan.
