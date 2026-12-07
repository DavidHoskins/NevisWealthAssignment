---
ticket_id: 0027
title: "Request IDs and the Request Log Line"
date: "2026-12-07T19:39:42+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0024"
tags: [logging, fastapi, middleware]
---

# 0027: Request IDs and the Request Log Line

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Add middleware that accepts or generates `X-Request-ID`, returns it on every
response and attaches it to every log line in the request. Replace uvicorn's
access log with one request line that never contains the query string.

## Context

The request ID links the log lines of one request (6.5). uvicorn's access
log writes the full request line, including the query string, and
`GET /search?q=` carries names and emails that the regex net can't all
catch (only emails match a pattern).

## Requirements

- `app/api/middleware.py`: an incoming `X-Request-ID` is kept if it's a UUID
  or a short token (letters, digits, `-`, `_`, at most 64 characters);
  otherwise a new UUID is generated. The ID is returned on every response,
  errors included.
- The ID is held in a `contextvars` variable, and the JSON formatter (0025)
  writes it as `request_id`.
- uvicorn's access log is turned off. The middleware logs one line per
  request: method, path (no query string), status and duration in ms.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [x] Given a valid `X-Request-ID`, the response carries the same value and
      the request's log lines show it (component).
- [x] Given a missing or invalid one, the response carries a new UUID
      (component).
- [x] Given `GET /no-such-path?q=secret`, the request line has the path and
      `404`, and `secret` appears in no log line (component).
- [x] After `make up`, a `curl` with a query string leaves no query text in
      `make logs` (checked with `docker compose logs` without `-f`; see the
      validation, Phase 3).
- [x] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0026
- Blocks: 0028

## Assumptions

- None.

## Technical Notes

- A pure ASGI middleware sets the header on responses produced by exception
  handlers too; check that a `500` (0028) still carries it.
- `--no-access-log` goes in the `Dockerfile`'s `CMD`, or in the log config
  from 0025.

## Drafting Notes

- Turning off uvicorn's access log and logging the path without the query
  was added to design 6.5 with these tickets.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.5, 7.2)
- Decisions: `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`
- Parent: 0024
