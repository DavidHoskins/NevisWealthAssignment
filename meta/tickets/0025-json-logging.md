---
ticket_id: 0025
title: "JSON Logging"
date: "2026-12-07T19:39:42+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0024"
tags: [logging, fastapi]
---

# 0025: JSON Logging

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Replace `basicConfig` in `app/asgi.py` with one logging setup that writes
every record, ours and third-party, as a JSON line to stdout, at
`LOG_LEVEL`.

## Context

Logs are structured JSON lines (`python-json-logger`, 6.5) so that
redaction can work by key (0026) and request IDs can be attached (0027).
Today `asgi.py` calls `basicConfig` at `INFO`, which lets opensearch-py's
logs through (0015 review, finding 12) and writes plain text.

## Requirements

- `app/logging/` sets up the root logger with one stdout handler and a JSON
  formatter: `timestamp`, `level`, `logger`, `event` (the message), and the
  record's context fields (`extra`). `request_id` is in every line, `null`
  until 0027 sets it.
- `LOG_LEVEL` (default `INFO`) is validated against the standard level
  names; an invalid value stops startup.
- uvicorn's loggers go through the same handler (no second format).
- Loggers that log request bodies are capped at `WARNING`:
  `opensearch`, `opensearchpy.trace`, `httpx`, `httpcore`. (`opensearch`
  added in the plan as a fix of fact: it is the opensearch-py logger that
  writes request and response bodies; design 6.5 updated.)
- Exceptions are logged as fields of the same JSON line. (Met for records
  logged with an exception; a failed startup or shutdown is logged by
  uvicorn with its traceback as text in `event`, as the README and design
  6.5 say.)
- `.env.example` and the README list `LOG_LEVEL`.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [x] Given a record with context fields, the output is one JSON line with
      the fields above and the context as top-level keys (unit).
- [x] Given `LOG_LEVEL=DEBUG`, `opensearchpy.trace`, `httpx` and `httpcore`
      DEBUG records are still dropped (unit). (`opensearch` too. On the
      real process, a `DEBUG` start writes no `DEBUG` line, since nothing
      logs at `DEBUG` yet; the levels were shown by a probe in the
      `runtime` image.)
- [x] Given an invalid `LOG_LEVEL`, loading the settings fails naming the
      variable (unit).
- [x] After `make up`, every line of the api's `make logs` output parses as
      JSON, uvicorn's lines included, and the startup check lines are there.
- [x] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0011
- Blocks: 0026

## Assumptions

- `python-json-logger` 4.2 is already locked (6.4).

## Technical Notes

- uvicorn applies its own logging config at start; either pass it one
  (`--log-config`) or have `create_app`'s setup override it. The plan
  checks which works with `CMD` in the `Dockerfile`.
- The startup check's messages stay as they are: they hold resource names
  and states, not personal data (6.5). Their tests can tighten the
  ready-status and timeout-message checks that the 0015 review left until
  6.5 settled the format (findings 6–8).

## Drafting Notes

- The JSON format comes before redaction so that 0026 can work on parsed
  fields.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.5, 6.7)
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0024
