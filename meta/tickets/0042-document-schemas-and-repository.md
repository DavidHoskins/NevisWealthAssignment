---
ticket_id: 0042
title: "Document Schemas and Repository"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0031"
tags: [schemas, opensearch, repositories, documents]
---

# 0042: Document Schemas and Repository

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add `DocumentCreate` and `Document` (5.2), with the content cap
`DOCUMENT_CONTENT_MAX_CHARS`, and the documents repository, which saves a
document through the `documents` alias with `refresh=wait_for` so the
ingest pipeline chunks and embeds it.

## Context

Document content is capped so a summary never sees cut-off input; longer
content is refused, not cut (3.2, 3.3, ADR-0006). `summary` is the one
extension to the brief's Document (3.2, ADR-0005). The API saves a plain
document and the index's default pipeline adds chunks and vectors (2.2,
2.4). 0032 found what OpenSearch answers when that pipeline fails.

## Requirements

- `app/schemas/documents.py`:
  - `DocumentCreate`, `extra="forbid"`: `title` (1–200), `content`
    (1–`DOCUMENT_CONTENT_MAX_CHARS`), trimmed, NFC-normalised, not blank.
    The cap's message names the limit, not the content.
  - `Document`: `id`, `client_id`, `title`, `content`, `created_at` (UTC,
    ISO 8601), `summary`.
- `DOCUMENT_CONTENT_MAX_CHARS`: a positive integer, default 20000 unless
  0033 changed it. Settings fail if `REQUEST_BODY_MAX_BYTES` (0036) can't
  hold a compact body (no padding whitespace) at the limits.
- `Documents.save(document)`: `documents/_create/{id}` with
  `refresh=wait_for`, sending only the 2.2 source fields. Failures,
  including a failed ingest pipeline, raise `DependencyUnavailable`
  (`503`, 3.2), following 0032's notes. An in-memory fake as in 0039.
- Every document at the cap can be saved (0032, design 2.4): the
  `documents` mapping sets `index.analyze.max_token_count` high enough for
  `title` + `content` at their maximums (e.g. 20000), or the content cap
  comes down. Today a worst-case document at the cap (one-letter words,
  about 10,100 tokens) is rejected with `500` `illegal_state_exception`.
- `.env.example`, the README and design 5.2 and 6.7 list the setting.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [ ] Each limit is accepted at its maximum and refused one over; blank
      fields and unknown fields fail; no message holds the input (unit).
- [ ] Given a `DOCUMENT_CONTENT_MAX_CHARS` whose largest body exceeds
      `REQUEST_BODY_MAX_BYTES`, settings fail naming both (unit).
- [ ] On `nevis-test`, a saved document has chunks and vectors and is
      found by a search straight after `save` returns (integration).
- [ ] Given the ingest failure 0032 found, `save` raises
      `DependencyUnavailable` and nothing is stored (unit with the
      recorded answer; integration if 0032 found a cheap way to cause it).
- [ ] On `nevis-test`, a document with `title` and `content` at their
      maximums, made of one-letter words, is stored with its chunks
      (integration).
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0041
- Blocks: 0043

## Assumptions

- None.

## Technical Notes

- The search model without `content` (`DocumentSummary`) is step 4's, with
  the search results.
- `index.analyze.max_token_count` is dynamic: a `PUT _settings` on the
  open index takes it with no close or reindex (0032's validation). But the
  startup check creates a missing index from its mapping file and checks an
  existing one only for its alias and `_meta.schema_version`, never its
  settings. So adding the setting to `documents.v1.json` reaches only a
  new index; an existing `documents-v1` (any dev stack) needs `make clean`,
  a hand-run `PUT _settings`, or the bootstrap applying it. The plan picks
  one; with no migrations yet (1.2), `make clean` in development is the
  existing rule for a mapping change.
- The ingest failures 0032 found: an undeployed model is `400`
  `illegal_argument_exception` ("Model not ready yet", `RequestError`);
  just after a restart, `500` then that `400`; the token limit is `500`.
  All map to `503`, and nothing is stored on any of them. A timeout can
  still store the document.
- The cap stays 20,000 and `SUMMARY_NUM_CTX` 8192 (0033, decided). The
  cap fits 8192 tokens for English (about 4,900), but dense content under
  the cap can exceed it: about 9,700 characters of digits, 8,900 of Greek
  or 6,800 of emoji. Such an upload passes validation here and then fails
  loudly with `502` in the summariser (`truncate: false`, 0041), by
  design (8.7).
- The body to fit: a compact body (no padding whitespace, since JSON
  allows any amount) with `title` and `content` at their maximums and
  every character a JSON `\uXXXX` surrogate pair (12 bytes), plus the
  keys; about 242 KB for the defaults (design 6.7).

## Drafting Notes

- Schemas and the repository share a ticket: both are small, and the
  repository saves what the schema describes.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (2.2, 2.4, 3.2, 3.3, 5.2, 6.7, 7.1, 7.3)
- Notes: 0032's and 0033's notes
- Decisions: `meta/decisions/ADR-0005-unified-search-response.md`,
  `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0007-opensearch-single-store.md`
- Parent: 0031
