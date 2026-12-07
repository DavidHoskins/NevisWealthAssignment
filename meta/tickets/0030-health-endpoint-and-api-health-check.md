---
ticket_id: 0030
title: "Health Endpoint and API Health Check"
date: "2026-12-07T19:39:42+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0024"
tags: [operations, health, docker]
---

# 0030: Health Endpoint and API Health Check

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add `GET /health`, which reports each dependency as up or down without an
API key, and use it as the api's compose health check, so `make up` waits
until the startup check has passed.

## Context

Health checks report each dependency's status explicitly (1.3, ADR-0008).
`/health` is open and returns only up/down, with no versions, hosts or
errors (8.4). It is the first request-time user of the OpenSearch and
Ollama clients, and the lifespan doesn't keep them yet (0015 review,
finding 22). Today `make up` returns before the startup check finishes, and
the README warns not to re-run it during a first start (1.2).

## Requirements

- The lifespan keeps the startup context (clients and embedding model ID)
  on the app for request handlers, and still closes the clients on
  shutdown.
- `GET /health`, tagged `operations`, no key (5.1):
  - OpenSearch up: cluster `yellow` or `green`, and the embedding model
    `DEPLOYED`
  - Ollama up: reachable, and the summary model listed (as in startup step 7)
  - all up → `200` `{"status": "up", "dependencies": {"opensearch": "up",
    "ollama": "up"}}`
  - any down → `503` problem+json with the same `dependencies` member
  - each check is bounded by `HEALTH_CHECK_TIMEOUT_SECONDS` (default 5), so
    a hung dependency reads as down
- The `api` service gets a compose health check running a short Python
  call to `/health` (the image has no curl). Its `start_period` covers a
  first start; `make up`'s `--wait` then waits for the api.
- README and design 6.6: `make up` waits for the api; the warning about
  re-running it during a first start is updated.
- `.env.example` and the README list `HEALTH_CHECK_TIMEOUT_SECONDS`.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [ ] Given fakes reporting each combination of up and down, `/health`
      returns the body and status above (component).
- [ ] Given a dependency that hangs, it reads as down within the timeout
      (component).
- [ ] Against `nevis-test`, after the startup check, an in-process app
      reports both up (integration).
- [ ] After `make up`, `make ps` shows the api healthy. With
      `docker compose stop ollama`, `/health` returns `503` with `ollama`
      down, and after a start, `200`.
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0029
- Blocks: step 3

## Assumptions

- None.

## Technical Notes

- `httpx.ASGITransport` doesn't run the lifespan; the integration test
  enters `app.router.lifespan_context(app)` itself.
- opensearch-py's default retries and timeout still apply elsewhere; the
  request-time policy for repositories is step 3's (0015 review, findings 10
  and 13).
- 8.7: for a few seconds after an OpenSearch restart, the model reads
  `DEPLOYED` before it is redeployed, so `/health` can report up then.

## Drafting Notes

- 1.3 said the exact shape is in section 5, but 5.1 only said "up/down per
  dependency". The shape above and `HEALTH_CHECK_TIMEOUT_SECONDS` were added
  to 5.1 and 6.7 with these tickets. The `503` keeps 5.4's problem+json
  format, with `dependencies` as an RFC 9457 extension member.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 1.3, 5.1, 5.4, 6.6, 6.7, 8.3, 8.4, 8.7)
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`,
  `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`
- Parent: 0024
