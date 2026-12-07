---
ticket_id: 0029
title: "API Key Authentication"
date: "2026-12-07T19:39:42+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0024"
tags: [security, fastapi, config]
---

# 0029: API Key Authentication

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Require `X-API-Key` on business routes, checked in constant time against
`API_KEYS`. A missing or wrong key gets `401` with `WWW-Authenticate`.
Startup fails when no keys are set.

## Context

API keys protect the API in every environment, locally too (8.4,
ADR-0009). `.env.example` and `make env` already carry `API_KEYS`, but
nothing reads it yet. No business route exists, so this ticket provides the
router that step 3's routes join.

## Requirements

- `API_KEYS`: comma-separated, held as secrets; empty or missing stops
  startup, and the error names the variable without showing any value.
- A dependency in `app/api/dependencies.py` compares the header with each
  key using `hmac.compare_digest`; missing, empty or wrong → `401`
  problem+json (0028) with `WWW-Authenticate: ApiKey`.
- A business router carries the dependency; `/docs`, `/openapi.json` and
  `/health` stay open.
- OpenAPI declares an `apiKey` security scheme for the header, so
  **Authorize** works in `/docs`.
- `make up` creates `.env` first if it's missing (`up: .env`), so a fresh
  clone starts with a key. Design 6.6 and the README say so.
- The test settings fixture, `tests/unit/test_asgi.py` and the integration
  `tools` environment supply a test key.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [ ] Given no, an empty or a wrong key, a business test route returns
      `401` with `WWW-Authenticate: ApiKey` (component).
- [ ] Given either of two configured keys, it returns `200` (component).
- [ ] `/docs`, `/openapi.json` and an open route work without a key; the
      OpenAPI document has the security scheme (component).
- [ ] Given no `API_KEYS`, settings fail naming the variable, and no key
      value is in the error (unit).
- [ ] The key never appears in log output (unit, with 0026's filter).
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0028
- Blocks: 0030

## Assumptions

- None.

## Technical Notes

- As with 0026, the comma-separated value needs a string field parsed by a
  validator; `SecretStr` keeps it out of `repr` and validation errors.

## Drafting Notes

- Without `up: .env`, `make up` on a fresh clone starts an api that exits
  for lack of `API_KEYS`.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (5.1, 5.3, 6.6, 6.7, 7.2, 8.4)
- Decisions: `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0024
