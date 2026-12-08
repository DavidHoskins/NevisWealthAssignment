---
ticket_id: 0043
title: "Create Document Endpoint"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0031"
tags: [fastapi, documents, summaries, services]
---

# 0043: Create Document Endpoint

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Add `POST /clients/{id}/documents`: check the client exists, summarise the
content, then save the document with its summary. A non-UUID or unknown
client ID gets `404`; any summary or save failure ends the request with
nothing stored.

## Context

3.2 sets the flow: validate, check the client with a real-time `GET`,
summarise during the request (3.3), then save; the `201` returns the
Document with `summary`. The spec types `id` as any string, so a non-UUID
ID is `404`, checked before any OpenSearch call (4.1, 5.5). Without a
delete endpoint, a document can't end up pointing at a missing client
(ADR-0007).

## Requirements

- `app/services/documents.py`:
  - a non-UUID client ID raises `NotFound("Client not found")` with no
    OpenSearch call; an unknown one raises it after `exists`;
  - summarise, then save with a new UUID, `created_at` (UTC) and the
    summary; a summary failure saves nothing.
- `app/api/routes/documents.py`: `POST /clients/{id}/documents`, `201` +
  `Document`, joined to `BUSINESS_ROUTERS`; it declares `404`, `502`,
  `503` and `504`.
- Logs hold the client and document IDs and timings, never the title,
  content or summary as text (6.5).
- Design 3.2, 7.2 and the README document the endpoint with an example
  request and response, and say uploads take seconds (3.3).
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [x] With the fakes: a non-UUID ID reaches no repository; an unknown
      client raises not found; a summary failure saves nothing; a save
      failure after a summary raises `503` (unit).
- [x] `POST /clients/{id}/documents` returns `201` with every `Document`
      key; `404`, `422`, `502`, `503` and `504` come back as problem+json
      with no content, title or summary in the body (component).
- [x] On `nevis-test`, an in-process app creates a client and a document;
      the `201` has a non-empty `summary`, and the document is found by a
      search at once (integration).
- [x] On `nevis-test`, an app pointed at an unreachable Ollama returns
      `503`, and the document isn't stored (integration, 7.3).
- [ ] After `make up`, a `curl` upload returns `201` with a summary, and
      `make logs` shows no part of the content. Not run (lean mode, the dev
      stack is shared); it moves to the orchestrator's final pass after the
      merge. The component tests check the logs for the title, content and
      summary.
- [x] `make check` and `make test-integration` pass.

Skipped: the `make up` check above, and the example request and response in
design 7.2 (Requirements); the README carries the example.

## Open Questions

- None.

## Dependencies

- Blocked by: 0042
- Blocks: the README pass

## Assumptions

- None.

## Technical Notes

- The unreachable-Ollama test needs the lifespan's startup check to pass
  first; the plan picks how (e.g. swap the context's Ollama client for one
  pointed at an unreachable URL after startup).
- No `Location` header (5.7).
- A timed-out save answers `503`, but OpenSearch may still store the
  document (0032), so a retried upload can store it twice (3.2, 8.7).
- OpenSearch answers an undeployed model with `400` "Model not ready yet"
  and, just after a restart, with `500` then that `400` (0032). The
  endpoint answers `503` for all of them, never `400`.
- Concurrent uploads queue in Ollama (`OLLAMA_NUM_PARALLEL`, 3.3); no test
  depends on their order. A summary takes 5–8 s for a bill and up to
  about 50 s at the context limit (0033); `SUMMARY_TIMEOUT_SECONDS` is
  110.
- Dense content under the 20,000 cap (digits, non-Latin scripts, emoji)
  can exceed the 8192-token context and fails with `502`, nothing stored
  (0033, 8.7). The README says so.
- Prompt injection works (0033: 6 of 6 runs): content that tells the model
  what to reply replaces the stored summary with text the uploader
  controls. In scope: the summariser escapes the markers and checks the
  reply (0041), and the summary is stored and returned as plain text,
  never executed. The rest is a known limitation (design 8.7) that the
  README names.

## Drafting Notes

- This ticket finishes step 3; its last acceptance criteria overlap epic
  0031's.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (3.2, 3.3, 4.1, 5.1, 5.2, 5.5, 5.7, 6.5, 7.1–7.3)
- Decisions: `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`,
  `meta/decisions/ADR-0005-unified-search-response.md`
- Parent: 0031
