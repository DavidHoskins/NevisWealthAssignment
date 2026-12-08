---
date: "2026-12-08"
type: pr
ticket: "0050"
branch: ticket/0050-per-phrase-uses-chunks
---

# 0050: Per-Phrase Uses Chunks

## Summary

Each phrase of a document's generated uses line is now embedded as its own
chunk, so one use such as "proof of address" is no longer diluted by the
others: seeded with 0049's line, "address proof" scores the bill 0.948
instead of 0.396 and returns it. After the evaluation the user raised
`SEARCH_DOCUMENT_MIN_SIMILARITY` from 0.45 to 0.56. The API response, the
summariser, the service and the index mapping are unchanged.

## Changes

- **`uses_phrases` and `save`** (`app/repositories/documents.py`). The uses
  line is split at commas; each phrase is trimmed, a trailing full stop is
  dropped, empty and case-insensitive duplicate phrases are dropped (the
  first spelling kept), and at most 5 are kept (`USES_MAX_PHRASES`). `save`
  stores the list as `uses`. Why: a single chunk averaged every use
  together. Effect: `uses` in the index is now a list of strings; it is
  still never returned (the search `_source` allowlist). `save`'s signature
  is unchanged, so the service, the fakes and the summariser are untouched.
- **Ingest pipeline v3** (`app/bootstrap/resources/pipelines/documents-ingest.v3.json`,
  replacing v2; `INGEST_PIPELINE` version 3 in `app/bootstrap/pipelines.py`).
  The script appends each phrase with `addAll` instead of the whole line
  with `add`. Effect: a document has its content chunks plus 1–5 phrase
  chunks; the `neural` query already takes each document's best chunk. The
  mapping (`text`, `index: false`) takes a list, so its version is
  unchanged. The start-up check stops a stack that still has v2.
- **Threshold 0.56** (`app/config.py`, `.env.example`). The user's decision
  after the evaluation: with per-phrase chunks, short "proof of …" phrases
  match each other, and 0.45 nearly doubled the errors.
- **Docs.** README (Documents, Search, Example queries re-run, Startup check
  upgrade note, Known limitations); design 2.x, 4.4, 6.6, 6.7, 7.x, 8.7,
  Future Work, open question 2 and build step 5, and the Makefile table;
  ADR-0003 and ADR-0004; the evaluation note and the validation record.

## Tests and validation

- Tests first. Unit: `uses_phrases` (7 cases: trailing full stop, spaces,
  one phrase, gaps, duplicates, at most five, nothing left); `save` sends
  the list; the pipeline file is v3 with `addAll`. Integration: the
  simulated pipeline gives one chunk per phrase; a saved document's chunks
  are its content plus each phrase; seeded with 0049's line, "address
  proof" returns the bill and "NevisWealth" no documents, at 0.45 and at
  0.56; a real upload's phrases are its last chunks; pipeline logs at v3.
- Red runs: `make check` 10 failed, `make test-integration` 6 failed, for
  the intended reasons. Green: `make check` 1249 passed (100% coverage),
  `make test-integration` 81 passed.
- Threshold: the three default tests moved to 0.56 first and ran red (4
  failed, including the `.env.example` check); then green, 1249 and 81
  passed.
- Smoke test on a fresh dev stack with 0049's data and the four README
  searches, at 0.56 (same results at 0.45).
- Everything is in `meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md`.

## Evaluation

Three `make eval DOCUMENT_USES_EXPANSION=true` runs
(`meta/evaluation/0050/`) against 0047's MiniLM uses-on runs, same set (25
documents, 22 queries, 526 pairs). Detail in
`meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md`.

| Measure (three runs each) | 0047, whole line | 0050, per phrase |
|---|---|---|
| Errors at 0.45 (of 526), missed / false | 34 (16/18), 33 (24/9), 34 (24/10) | 62 (10/52), 66 (11/55), 60 (10/50) |
| Errors at 0.50 | 33, 34, 36 | 47, 52, 49 |
| Errors at 0.55 | 40, 39, 41 | 40, 42, 42 |
| Tuned threshold (errors, margin) | 0.4653 (28, 0.0084), 0.4642 (32, 0.011), 0.464 (32, 0.0108) | 0.564 (33, 0.0053), 0.564 (36, 0.0053), 0.569 (35, 0.0003) |
| address proof → electricity bill | 0.4783, 0.5579, 0.6099 | 0.9476, 0.2766, 0.9476 |
| address proof → council tax bill | 0.6375 × 3 | 0.9476 × 3 |
| utility bill → electricity / gas bill | 0.5787 / 0.4772 × 3 | same |
| Negatives returning a document at 0.45 | none | none |
| Upload wall median, warm `/search` median | 6.0 s, 23.9–25.1 ms | 6.0 s, 24.5–25.2 ms |

**The user's decision:** keep per-phrase chunks and set
`SEARCH_DOCUMENT_MIN_SIMILARITY` to 0.56 (option 1 of the note), accepting
that a wrongly generated use matches in full, that "utility bill" no longer
reaches the gas bill (0.4772), and that the brief's "address proof" example
depends on the model naming the use.

## Review

One round (lean mode), five lenses: correctness, test coverage,
documentation, code quality, compatibility. Verdict COMMENT
(`meta/reviews/prs/0050-per-phrase-uses-chunks-review-1.md`).

- Fixed: the one major finding. The README upgrade note didn't say that an
  existing `.env` keeps `SEARCH_DOCUMENT_MIN_SIMILARITY=0.45`; it now does.
  Also fixed as a clear factual error: the README gave 0.45–0.55 for how
  "proof of …" phrases match each other; the note measures 0.45–0.65.
- Left as comments (minor and suggestions): a punctuation-only uses line is
  stored as `uses: []` without a log or a test through `save` and the
  pipeline; the uses-line format lives in both the summariser and the
  repository; the evaluation report prints a list `uses` as a Python repr;
  a real-upload test searches by a generic first phrase that can tie at
  1.0; no test of cap-before-dedup order or of the precision gain behind
  0.56; the "utility bill" test's margin is about 0.02; the Configuration
  section doesn't warn that `make env` pins every default; small wording
  points in the design and the note.

## Upgrade notes

- **Existing stacks need `make clean`.** A stack started before 0050 has
  `documents-ingest` version 2, so the api stops at start-up. `make clean`
  deletes all data, and every document is then embedded with one chunk per
  phrase.
- **A `.env` that sets `SEARCH_DOCUMENT_MIN_SIMILARITY` keeps its old
  value.** `make env` copies `.env.example`, so a `.env` made before 0050
  sets 0.45, overriding the new 0.56 default, and `make clean` keeps it.
  Change it to 0.56 or delete the line. The README's Startup check note
  says both.

## Commits on the branch

- `8821c2b` Per-phrase uses chunks with evaluation and smoke test (ticket 0050, not yet accepted)
- `47dba11` Set search threshold to 0.56 for per-phrase uses chunks (ticket 0050)
- Uncommitted, for the orchestrator: the review, the two README fixes, this
  PR doc, and the ticket and plan status changes.
