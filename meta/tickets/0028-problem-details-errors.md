---
ticket_id: 0028
title: "Problem Details Errors"
date: "2026-12-07T19:39:42+00:00"
author: DavidHoskins
type: task
status: review
priority: high
parent: "0024"
tags: [fastapi, errors, rest]
---

# 0028: Problem Details Errors

**Type**: Task
**Status**: Review
**Priority**: High
**Author**: DavidHoskins

## Summary

Return every error as RFC 9457 `application/problem+json`, with standard
REST status codes in place of FastAPI's defaults for malformed JSON and the
wrong content type.

## Context

Errors follow standard HTTP meaning and one body format (5.3, 5.4), and
never include personal data, stack traces or other records' IDs
(principle 6). ADR-0001's later changes record the `400` and `415`
overrides. Step 3's routes then only raise errors; this ticket formats them.

## Requirements

- `app/api/errors.py` installs handlers so that every error body is
  `{"type": "about:blank", "title", "status", "detail"}` with
  `Content-Type: application/problem+json`:
  - body isn't valid JSON → `400`
  - `Content-Type` isn't `application/json` on a JSON body → `415`
  - validation failure → `422` with `errors: [{"loc", "msg"}]`; no `input`
    or `ctx`, so submitted values are never echoed
  - unknown path → `404`; wrong method → `405` (with `Allow`)
  - unhandled exception → `500` with a generic detail; the exception is
    logged in full with the request ID
- The overridden codes are documented in the OpenAPI schema and the README.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [x] Each case above returns its status with a problem+json body
      (component, through a test route with a JSON body model).
- [x] A `422` for a body holding an email doesn't contain the email
      (component).
- [x] A `500` body holds no exception text; the log line has it, with the
      request ID (component).
- [x] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0027
- Blocks: 0029

## Assumptions

- None.

## Technical Notes

- FastAPI reports malformed JSON as a `json_invalid` validation error;
  the handler maps that case to `400`. What FastAPI 0.165 does with a wrong
  `Content-Type` is checked by the failing test first.
- Later tickets add the `409` and the `502`/`503`/`504` dependency errors
  through the same helper.

## Drafting Notes

- The test route lives in the tests; the app gains no route here.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (5.3, 5.4, 5.5, 7.2)
- Decisions: `meta/decisions/ADR-0001-python-fastapi-stack.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0024
