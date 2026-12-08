---
date: "2026-12-08T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0042"
pr_title: "Document Schemas and Repository"
status: complete
---

# 0042: Document Schemas and Repository

**Stacked branch.** `ticket/0042-document-schemas-and-repository` is based
on `base/after-0041` and merges into it, not `master`. Built in lane B of
an `/orchestrate` run (lean mode), in the worktree `F:\Nevis-lanes\laneB`.

## Summary

- **`DocumentCreate` and `Document`** (design 5.2). `title` 1–200 and
  `content` 1–`DOCUMENT_CONTENT_MAX_CHARS` (default 20000), trimmed, NFC,
  not blank, unknown fields refused, no input in errors. The cap is counted
  on the text as sent and again after NFC. `document_create_model(cap)`
  builds the model for a given cap.
- **`DOCUMENT_CONTENT_MAX_CHARS`**, checked at startup: the largest compact
  body must fit `REQUEST_BODY_MAX_BYTES`, and `200 + cap` tokens must fit
  the `documents` mapping's `index.analyze.max_token_count`.
- **`Documents.save`** creates through the `documents` alias with
  `refresh=wait_for`; every failure raises `DependencyUnavailable` with no
  document text in `reason` or `fields`. `FakeDocuments` for tests.
- **Review fix:** the `Dependency error` handler logs an opensearch-py
  `TransportError` cause as `Type: status_code error` (`error` cut to 100
  characters, `None` unless a string), so OpenSearch's reason text, which
  can quote field values, no longer reaches the log.

## Changes

- `app/schemas/documents.py` (new), `app/schemas/text.py` (new: the text
  helpers moved from `clients.py`, verbatim), `app/schemas/clients.py`.
- `app/repositories/` (new): `Documents` and `OpenSearchDocuments`.
- `app/config.py`, `.env.example`: the setting and its startup checks.
- `app/bootstrap/resources/mappings/documents.v1.json`:
  `index.analyze.max_token_count: 25000`.
- `app/api/errors.py`: the cause format (review fix).
- `tests/fakes.py`: `FakeDocuments`.
- Docs: README, the design (2.2, 2.4, 5.2, 6.7 and 8.7; 5.4's `cause` in
  the review fix), ticket 0031.

## Probe findings

- **Token limit raised to 25000.** CJK and emoji give one token per
  character, so a document at the cap can be 20,200 tokens; 20000 refused
  CJK at the cap. Existing dev stacks need `make clean` or the README's
  `PUT _settings`.
- **REVIEW: the chunk fold is kept as a known limitation.** `text_chunking`'s
  `max_chunk_limit` (100) folds everything past about 12,030 tokens into
  the last chunk, so about 40% of a dense document at the cap is invisible
  to semantic search. Lifting the limit (`-1`) pushed the heap to 84% on one
  document and tripped ML Commons' memory breaker (`429` on every
  embedding). Design 2.4 and 8.7.

## Tests

Written first and run red through `make`. Unit 751 → 810, component 113 →
117 (the review fix), integration 45 → 51. `make check` 927 passed, 100%;
`make test-integration` 51 passed. Record:
`meta/validations/2026-12-08-0042-document-schemas-and-repository.md`.

## Review

One round, lean: REQUEST_CHANGES, 1 blocker, 5 minors
(`meta/reviews/prs/0042-document-schemas-and-repository-review-1.md`). The
blocker (OpenSearch's reason text logged through `cause`) was fixed test
first in the shared error handler, and not re-reviewed. The minors are left
as comments.

## Commits on the branch

Base: `base/after-0041`.

| Commit | Message |
|---|---|
| `85e19a1` | Add approved plan for ticket 0042 |
| `5a7d572` | Add document schemas and repository (ticket 0042) |
| `e723cc4` | Document the document schemas, token and chunk limits, tick 0042 plan |
| `6eff27c` | Add review of ticket 0042 |

The closing commit makes the review fix, records it in the validation, adds
this document and the run log entry, and closes the ticket and the plan.
