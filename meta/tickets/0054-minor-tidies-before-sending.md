---
ticket_id: 0054
title: "Minor Tidies: Radial Test Threshold, Ollama Port, Swagger Metadata"
date: "2026-12-08T23:30:00+00:00"
author: DavidHoskins
type: task
status: draft
priority: low
parent: "0051"
tags: [tests, docker, openapi]
---

# 0054: Minor Tidies: Radial Test Threshold, Ollama Port, Swagger Metadata

**Type**: Task
**Status**: Draft (optional: the user decides whether to include it)
**Priority**: Low
**Author**: DavidHoskins

## Summary

Three small fixes from the review's minor list that a reviewer is likely to
see: the radial-search integration test checks the production query at
the production threshold, Ollama's port is no longer published, and
`/docs` has a title, a description and parameter docs. Added from 0052's
review: a dependency error's logged cause no longer quotes a
non-OpenSearch exception's text.

## Context

- `tests/integration/test_radial_search.py:9-73` copies the document query
  and runs it at a stale 0.35, so it doesn't test `document_query` or the
  0.56 default (review minor; explainer item 6).
- `docker-compose.yml:62-63` publishes Ollama on `127.0.0.1:11434`. Nothing
  needs it, and the README's local-only warning doesn't mention it.
- `/docs` reads "FastAPI 0.1.0", with no description and no docs for `q` or
  `client_id` (`app/main.py:60-64`).

## Requirements

- The radial test builds its query with `document_query`, at the
  `Settings` default and at values above and below the bill's score; it
  keeps its keyword-only check (the bill doesn't match "utility bill" by
  keywords).
- Ollama has no published port; the api still reaches it on the `llm`
  network.
- OpenAPI: title "Nevis Search API", a version, a one-paragraph
  description, a summary for each operation, and descriptions for `q`
  and `client_id`.
- A dependency error whose cause isn't an OpenSearch `TransportError` logs
  only the cause's type name, never its text: a `SerializationError`'s
  text can hold the request body, and with it document text (from 0052's
  review).
- Tests first for the OpenAPI metadata, the radial test and the logged
  cause; the port by commands.

## Acceptance Criteria

- [ ] The radial test calls `document_query` and brackets the default
      threshold (integration).
- [ ] A component test reads the title, description, operation summaries
      and parameter descriptions from `/openapi.json`.
- [ ] A component test raises a dependency error from a non-OpenSearch
      cause with a marker in its message; no log line holds the marker and
      the logged cause is the type name.
- [ ] `docker compose config` shows no ports for `ollama` (before and
      after); the stack starts and `/health` is `200` in the integration
      run.
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: none
- Blocks: 0056 (the README's service table), 0058 (design 7.3 and 8.2)

## Drafting Notes

- Lane A. Lean `/orchestrate` mode. Runs after 0052 in the lane, since both
  edit `app/api/routes/documents.py`.

## References

- Review: minor findings (threshold test, Ollama port, Swagger)
- 0052's review: the logged text of a non-`TransportError` cause
- Explainer: section 12, item 6
- Design: 7.3, 8.2
