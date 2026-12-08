---
ticket_id: 0040
title: "Create Client Endpoint"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: done
priority: high
parent: "0031"
tags: [fastapi, clients, services]
---

# 0040: Create Client Endpoint

**Type**: Task
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Add `POST /clients`: reserve the email, save the client, and on a failed
save delete the reservation again with a bounded retry. A duplicate email
gets `409` with a generic message. It is the first business route.

## Context

3.1 and 3.4 set the flow: reserve first (atomic, no check-then-write race),
then save; if the save fails, compensate. If the compensating delete also
fails, the email stays blocked until someone removes the reservation, and
the ERROR log holds what's needed to do it (3.4, option a). The `409`
reveals no email or ID (5.6). It is the first route on the keyed business
router, so the `ApiKey` scheme appears in `/docs` with it (8.4).

## Requirements

- `app/services/clients.py`: generate a UUID, reserve the email's key,
  save the client, return it.
  - A taken email raises `Conflict("A client with this email already
    exists")`, logged with the masked email (5.6).
  - A failed save: delete the reservation, retrying a fixed few times with
    backoff, each try logged, then raise the save's error (`503`).
  - If the delete still fails: log at `ERROR` with the email (masked by
    the redaction filter) and the client ID, and how to find the
    reservation by that client ID and delete it, then raise the save's
    error. The full email is never logged, so the client ID is what finds
    the reservation (`client-emails` holds `client_id`, 2.3).
- `app/api/routes/clients.py`: `POST /clients`, `201` + `Client`, joined
  to `BUSINESS_ROUTERS`; it declares `409` and `503` so OpenAPI documents
  them (`400`, `401`, `413`, `415` and `422` are added already).
- Design 3.1, 7.2 and the README document the endpoint with an example
  request and response.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [x] With the fakes: a duplicate email raises the conflict; a failed save
      deletes the reservation and raises; a failed delete logs one `ERROR`
      line with the client ID and a masked email, and no full email (unit).
- [x] `POST /clients` returns `201` with every `Client` key; `409`, `422`,
      `401` and `503` come back as problem+json with no email or ID in the
      body (component).
- [x] `/openapi.json` shows `POST /clients` with the `ApiKey` scheme and
      its error responses, and the 0036 allowlist test still passes
      (component).
- [x] On `nevis-test`, an in-process app returns `201`, the client is found
      by a `term` search at once, and the same email in another case
      returns `409` (integration).
- [x] On `nevis-test`, 10 parallel requests with the same email give
      exactly one `201`, nine `409`s and one stored client (integration,
      7.3).
- [ ] After `make up`, a `curl` with the `.env` key returns `201`, and
      `make logs` shows no part of the email unmasked. Not run (lean mode,
      the dev stack is shared); the component tests check the log output
      for the full email.
- [x] `make check` and `make test-integration` pass.

Skipped: the `make up` check above, and the example request and response in
design 3.1 and 7.2 (Requirements); the README carries the example.

## Open Questions

- None.

## Dependencies

- Blocked by: 0039
- Blocks: 0041

## Assumptions

- None.

## Technical Notes

- The retry count and backoff are module constants, like the startup
  check's delays; each try is bounded by
  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS` (0035). Retrying `release` is safe:
  it deletes the reservation only while it holds this client ID (0039).
- Log the email under the `email` key so the redaction filter masks it
  (6.5); never format it into the message.
- No `Location` header (5.7).
- The integration test enters the app's lifespan itself, as 0030's does.
- A client save that timed out (0032), or lost its connection after it may
  have been sent, may still be applied, so it is "outcome unknown"
  (`WriteOutcomeUnknown`, 0039): keep the reservation (no compensating delete), log at `ERROR`
  with the client ID and masked email, and answer `503`. Compensate only
  on other failures (3.1 step 5).

## Drafting Notes

- The concurrency test is in 7.3's list and belongs with the endpoint, not
  the repository, since the endpoint is what callers race on.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (3.1, 3.4, 5.1, 5.2, 5.6, 5.7, 6.5, 7.1–7.3, 8.4)
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`,
  `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`
- Parent: 0031
