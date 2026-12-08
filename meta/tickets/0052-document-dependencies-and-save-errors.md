---
ticket_id: 0052
title: "Document Dependencies and Save Errors"
date: "2026-12-08T23:30:00+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0051"
tags: [api, repositories, opensearch, errors]
---

# 0052: Document Dependencies and Save Errors

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Keep one `get_documents` and move `get_summarizer` next to it in
`app/api/dependencies.py`. Route the document save through
`opensearch_errors(write=True)` with the `result == "created"` check, as the
client save does.

## Context

- `get_documents` is defined twice, in `app/api/routes/documents.py:17` and
  `app/api/dependencies.py:36`. FastAPI overrides a dependency by the
  function's identity, so `tests/component/test_documents.py` and
  `tests/component/test_search.py` override different functions.
  `get_summarizer` (`routes/documents.py:21`) is outside `dependencies.py`,
  contrary to design 6.2. (Review major 5; explainer item 8.)
- `OpenSearchDocuments.save` (`app/repositories/documents.py:28-46`)
  catches `ConnectionTimeout` and `TransportError` itself. So a timed-out
  or dropped write is a plain `DependencyUnavailable`, where the client
  path raises `WriteOutcomeUnknown`; a dropped connection reads as a
  definite failure; the answer's `result` isn't checked; and any other
  `OpenSearchException` (for example a `SerializationError`) escapes as a
  `500`, where design 5.4 says every OpenSearch failure is a `503`.
  (Review major 6; explainer item 10.)

## Requirements

- `app/api/dependencies.py` holds `get_documents` and `get_summarizer`;
  `app/api/routes/documents.py` defines neither and imports both.
- `save` runs inside `opensearch_errors(write=True)` and calls
  `unexpected()` unless the answer's `result` is `created`.
- A timed-out write, or one whose connection dropped after it was sent, is
  `WriteOutcomeUnknown`. A refused connection, an error answer, and any
  other `OpenSearchException` are `DependencyUnavailable`. Every case is
  still answered `503`.
- The document service logs `Document save outcome unknown; it may be
  stored` at `ERROR` with the client and document IDs on
  `WriteOutcomeUnknown`, and `Document not saved` on any other failure.
- The repository's own `OPENSEARCH` constant and its `fields` and
  `type_of` helpers go. The `Dependency error` line still gives the
  cause's status and error type (`describe` in `app/api/errors.py`).
- No document text reaches an error or a log line.
- Tests first; `make check` and `make test-integration` pass.

## Acceptance Criteria

- [ ] A component test overriding `app.api.dependencies.get_documents`
      and `get_summarizer` takes effect for `POST
      /clients/{client_id}/documents` (unit, component).
- [ ] A timed-out and a dropped document save are `WriteOutcomeUnknown`;
      a refused connection, `400`, `429`, `500` and `503` answers are
      `DependencyUnavailable` and not `WriteOutcomeUnknown`; a
      `SerializationError` is `DependencyUnavailable` (unit, loopback).
- [ ] A `200` answer without `result: created` is `DependencyUnavailable`
      with reason `unexpected response` (unit).
- [ ] The service logs the outcome-unknown line for `WriteOutcomeUnknown`
      and `Document not saved` otherwise; both answer `503` (unit,
      component).
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- **For the user.** The review also asks that "a 4xx from the ingest
  pipeline isn't reported as 503". `opensearch_errors` maps every error
  answer, 4xx included, to `503`, and design 3.2 chose `503` for all of
  them on purpose: the commonest 4xx is `400` "Model not ready yet" while
  the embedding model redeploys after a restart (0032), which is transient.
  Options:
  1. **Keep `503` for every error answer (recommended).** Consistent with
     clients, emails and search, and with design 3.2.
  2. Map a `4xx` other than "Model not ready yet" to `502`
     (`DependencyFailed`) in `opensearch_errors`. This changes every
     repository, needs a rule for telling the transient `400` apart by its
     reason text, and changes design 3.2 and 5.4.

## Dependencies

- Blocked by: none
- Blocks: 0058 (documents the log line and design 6.2)

## Assumptions

- The README and design text for the new log line are written in 0056
  (`docs/`) and 0058 (design 3.2, 5.4, 6.2), so this ticket touches no
  shared document.

## Drafting Notes

- Lane A. Lean `/orchestrate` mode.

## References

- Review: major findings 5 and 6
- Explainer: section 12, items 8 and 10
- Design: 3.2, 5.4, 6.2
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
