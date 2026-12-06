---
ticket_id: 0015
title: "OpenSearch Connection and Startup Check Hook"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0011"
tags: [bootstrap, opensearch, fastapi]
---

# 0015: OpenSearch Connection and Startup Check Hook

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the lifespan hook that creates the `AsyncOpenSearch` client and runs the
startup check, with its first step: wait for OpenSearch to report `yellow` or
`green`, with a bounded retry, or stop startup.

## Context

The startup check runs before the service accepts traffic (1.2, row 1).
Clients are created once in the lifespan hook and closed on shutdown (6.2).
Retries must be bounded and logged (ADR-0008).

## Requirements

- `app/bootstrap/` with the startup check as an ordered list of steps; later
  tickets add steps.
- The lifespan hook in `create_app()` creates `AsyncOpenSearch` from
  `OPENSEARCH_URL`, runs the check, and closes the client on shutdown.
- Step 1: poll cluster health with backoff until `yellow` or `green`, up to
  `OPENSEARCH_STARTUP_TIMEOUT_SECONDS`. Every attempt is logged; on timeout,
  startup fails with an error naming OpenSearch.
- Each step logs what it found and what it did, using standard `logging`.
- Tests are written first: unit tests against a fake cluster, and an
  integration test against `nevis-test`.

## Acceptance Criteria

- [ ] Given a healthy cluster, the check passes (integration).
- [ ] Given a cluster that is unreachable or `red` until the timeout, startup
      fails after bounded, logged retries (unit, short timeout).
- [ ] On shutdown, the client is closed (unit).
- [ ] Component tests still run without a stack.
- [ ] With the dev stack, `make up` starts the api and its logs show the
      check passed.
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0014
- Blocks: 0016, 0020

## Assumptions

- `httpx.ASGITransport` doesn't send lifespan events, so component tests
  don't run the startup check.

## Technical Notes

- TLS and authentication failures (deployment, 1.2 row 1) are out of scope.
- `make up --wait` returns once `api` is running, because `api` has no health
  check until `/health` (step 2). A later step can still fail after it
  returns. The README says to watch `make logs` on first start.

## Drafting Notes

- None.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 6.1, 6.2)
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0011
