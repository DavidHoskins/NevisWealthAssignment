---
ticket_id: 0050
title: "Per-Phrase Uses Chunks"
date: "2026-12-08T22:00:00+00:00"
author: DavidHoskins
type: task
status: ready
priority: medium
parent: ""
tags: [search, embeddings, opensearch, ingest]
---

# 0050: Per-Phrase Uses Chunks

**Type**: Task
**Status**: Ready
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Embed each comma-separated phrase of a document's uses line as its own
chunk, instead of the whole line as one chunk, so a single use such as
"proof of address" isn't diluted by the others.

## Context

0045 embeds the uses line as one extra chunk. In 0049's smoke test the bill's
line was "Record of payment, proof of address, billing information, utility
usage." It reached a cosine of 0.396 against "address proof", under the 0.45
threshold (0047), while "proof of address" alone scores 0.948. The nested
`neural` query already takes each document's best chunk (`score_mode: max`),
so one chunk per phrase lets the matching phrase count on its own. The user
approved this change.

## Requirements

- The uses line is split in Python: phrases are trimmed, a trailing full
  stop is dropped, empty and duplicate (case-insensitive) phrases are
  dropped, and at most 5 are kept (the prompt asks for 2 to 5).
- `uses` is stored as the list of phrases and is still never returned by
  the API. The summariser, the service and the API response are unchanged.
- The ingest pipeline moves to version 3 and appends each phrase to
  `embedding_chunks`. The mapping is unchanged (`text` takes a list).
  Existing stacks need `make clean`; the README says so.
- Tests first; `make check` and `make test-integration` pass.
- Evaluation: three `make eval DOCUMENT_USES_EXPANSION=true` runs into
  `meta/evaluation/0050/`, compared with 0047's MiniLM uses-on runs at
  0.45. A recommendation is reported; the user sets the threshold.
- Smoke test on a fresh dev stack with 0049's data and four searches; the
  README's Example queries and Known limitations are updated.
- Added after the evaluation (user's decision): `SEARCH_DOCUMENT_MIN_SIMILARITY`
  0.45 → 0.56, test first, with the docs and the README searches redone.

## Acceptance Criteria

- [x] The phrase split: trims, drops a trailing full stop, drops empty and
      duplicate phrases, keeps at most 5 (unit).
- [x] The repository stores `uses` as the list of phrases (unit,
      integration).
- [x] The ingest pipeline version 3 adds one chunk per phrase (unit,
      integration).
- [x] Seeded with 0049's uses line, "address proof" returns the bill and
      "NevisWealth" returns no documents (integration), at 0.45 and again
      at 0.56.
- [x] A real upload stores its phrases as its last chunks (integration).
- [x] `make check` and `make test-integration` pass.
- [x] Three evaluation runs and the comparison with 0047 are in
      `meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md`.
- [x] The smoke test and every command are in
      `meta/validations/2026-12-08-0050-per-phrase-uses-chunks.md`; the
      README matches the results.
- [x] The default threshold is 0.56 in `app/config.py` and `.env.example`
      (test first), and the README and design give it with its reason.

## Open Questions

- None.

## Dependencies

- Blocked by: 0047, 0049
- Blocks: none

## Assumptions

- `SEARCH_DOCUMENT_MIN_SIMILARITY` stays 0.45 unless the user changes it
  after the evaluation. The user set it to 0.56.
- Existing dev stacks are rebuilt with `make clean` (no migrations).

## Drafting Notes

- Lean `/orchestrate` mode. No parent: epic 0048 is closed.

## References

- Notes: `meta/notes/2026-12-08-0045-uses-expansion-probe.md`,
  `meta/notes/2026-12-08-0047-evaluation.md`
- Validations: `meta/validations/2026-12-08-0049-readme-examples-and-smoke.md`
- Tickets: 0045, 0047, 0049
- Decisions: `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`
