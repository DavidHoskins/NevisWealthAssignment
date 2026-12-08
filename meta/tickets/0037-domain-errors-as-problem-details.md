---
ticket_id: 0037
title: "Domain Errors as Problem Details"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0031"
tags: [errors, fastapi, rest]
---

# 0037: Domain Errors as Problem Details

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the errors services and repositories raise (not found, conflict, and a
dependency that is unavailable, times out or fails) and the handlers that
turn them into `404`, `409`, `503`, `504` and `502` problem+json responses.

## Context

Every error body is built by `problem_response` (5.4). The 0028 review
asked to decide before step 3 how services signal `502`/`503`/`504`, and
recommended domain exceptions with handlers in `ERROR_HANDLERS`, so
services stay free of `HTTPException` and HTTP. 1.3 and ADR-0008 require
the error logged with context and nothing half saved; principle 6 keeps
hosts, exception text and other records' IDs out of the body.

## Requirements

- Domain errors in one module, with no FastAPI imports, e.g.
  `app/services/errors.py`:
  - `NotFound(detail)` → `404`
  - `Conflict(detail)` → `409`
  - `DependencyUnavailable(dependency)` → `503`
  - `DependencyTimeout(dependency)` → `504`
  - `DependencyFailed(dependency)` → `502`
- Handlers in `ERROR_HANDLERS` build each response with
  `problem_response`. The dependency errors' detail is generic (no host,
  URL, status or exception text). The dependency errors are logged once,
  at `ERROR`, with the dependency's name and the cause (`Type: message`),
  through the redaction filter.
- Design 5.4 says how services signal errors.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [ ] Given a test route raising each error, the response has its status
      and a problem+json body (component).
- [ ] Given a dependency error caused by an exception whose text holds a
      host and an email, the body holds neither, and the log line holds
      the host and a masked email (component).
- [ ] The services module imports nothing from `fastapi` or `starlette`
      (unit, or a `grep` recorded in `meta/validations/`).
- [ ] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0036
- Blocks: 0038

## Assumptions

- None.

## Technical Notes

- Which statuses a route can return is declared on the route (`responses`),
  so `document_problems` documents them as problem+json (0030).
- 0041 decides which Ollama failures map to which error (3.3); 0039 maps
  OpenSearch failures to `DependencyUnavailable` (1.3).
- An OpenSearch status is never passed through (0032): its `400`
  "Model not ready yet" (`RequestError`) and its `500` just after a restart
  are `DependencyUnavailable`, so `503`, not `400` or `500`.

## Drafting Notes

- The details' wording is the plan's; 5.4 and 5.6 fix two of them:
  `Client not found` and `A client with this email already exists`.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.3, 3.3, 5.3, 5.4, 5.6, 6.2, 6.5)
- Reviews: `meta/reviews/prs/0028-problem-details-errors-review-1.md`
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`,
  `meta/decisions/ADR-0001-python-fastapi-stack.md`
- Parent: 0031
