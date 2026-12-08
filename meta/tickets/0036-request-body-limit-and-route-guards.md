---
ticket_id: 0036
title: "Request Body Limit and Route Guards"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0031"
tags: [security, fastapi, config]
---

# 0036: Request Body Limit and Route Guards

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Refuse a request body over `REQUEST_BODY_MAX_BYTES` with `413` before it is
parsed, test that every route outside an allowlist needs a key, and make the
API key setting reject empty keys however it is set. These are 0029's three
follow-ups, all about the routes with bodies that step 3 adds.

## Context

FastAPI reads and parses a body before it checks the key, so today an
unauthenticated caller can make the server parse a body of any size (0029
review; 5.3, 8.4). A business router joins the keyed router only through
`BUSINESS_ROUTERS`; a router added with `app.include_router` is public, and
nothing guards the real app against that. `_parse_api_keys` checks only
string input, so `Settings(api_keys=())` or an empty `SecretStr` passed
directly is accepted, and an empty key would let a request with no header
through. The environment can't reach that path today.

## Requirements

- **Body limit:** a request whose `Content-Length`, or whose streamed body,
  exceeds `REQUEST_BODY_MAX_BYTES` gets `413` problem+json, before the body
  is parsed and before the key is checked; the request line logs `413`.
  The title is RFC 9110's `Content Too Large` (Python 3.12's phrase is
  `Request Entity Too Large`).
- `REQUEST_BODY_MAX_BYTES`: a positive integer, default 262144 (256 KiB),
  above a compact body (no padding whitespace) at the document limits,
  about 242 KB (0042 adds the check that it stays so).
- OpenAPI documents the `413` on every operation with a body.
- **Allowlist:** a component test over the real app's OpenAPI: every
  operation except `GET /health` declares the `ApiKey` security.
- **API keys:** settings reject an empty tuple and an empty or non-visible
  ASCII key however they are passed, with the same message.
- Design 5.1, 5.3, 6.7 and 8.4, `.env.example` and the README record the
  limit and the `413`.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [x] Given a body one byte over the limit, with or without
      `Content-Length` (chunked), a test route returns `413` problem+json,
      without and with a key, and the route never runs (component).
- [x] Given a body exactly at the limit, it is accepted (component).
- [x] A router added with `app.include_router` outside `BUSINESS_ROUTERS`
      makes the allowlist test fail (shown once, recorded in
      `meta/validations/`).
- [x] Given `api_keys=()` or an empty key passed directly, settings fail
      naming the field, not the value (unit).
- [x] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0035
- Blocks: 0037

## Assumptions

- uvicorn has no body size limit of its own; the plan confirms it.

## Technical Notes

- The limit belongs in the outermost middleware (`RequestIdMiddleware` or
  one next to it), wrapping `receive`, so it runs before routing, parsing
  and dependencies. A `413` must still carry `X-Request-ID`.
- The `413` sits before the `415` and `400` rules: a large body isn't
  parsed to find out it's malformed.
- Worst case for 256 KiB: a compact body (no padding whitespace) with a
  200-character title and 20,000 characters of content, each written as a
  JSON `\uXXXX` surrogate pair (12 bytes), is about 242 KB (design 6.7).

## Drafting Notes

- **REVIEW:** the `413` and `REQUEST_BODY_MAX_BYTES` are additions to the
  design's contract (5.1, 5.3, 6.7). 0029's review left the body limit to
  this step; the setting is chosen over a value derived from
  `DOCUMENT_CONTENT_MAX_CHARS` so that the limit is visible and set
  deliberately (ADR-0008).
- The three 0029 follow-ups share a ticket because they all guard the
  routes that take bodies.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (5.1, 5.3, 5.4, 6.5, 6.7, 7.2, 8.4)
- PRs: `meta/prs/0029-api-key-authentication.md`
- Notes: `meta/notes/unattended-run-log.md` (0029)
- Decisions: `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0031
