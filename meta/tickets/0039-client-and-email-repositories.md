---
ticket_id: 0039
title: "Client and Email Repositories"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0031"
tags: [opensearch, repositories, clients]
---

# 0039: Client and Email Repositories

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the repositories for `clients` and `client-emails`, behind
`typing.Protocol` interfaces with in-memory fakes: reserve and release an
email, save a client, and check that a client exists. OpenSearch failures
become 0037's domain errors.

## Context

All OpenSearch access lives in `app/repositories/`, behind protocols, so
services are tested with fakes and a future system of record plugs in at
this boundary (6.2, ADR-0007). The API reads and writes only through the
aliases (2.0). Email uniqueness is a create-only write keyed by the
email key (`email_key`, 2.3, 3.1). The key is an opaque string: it may
not be a valid address (it can hold `@`, `/`, `?`, `#`, `%`, `\` or a
space), so it is passed only as the `_id` through opensearch-py and is
never parsed or validated again. A client is created with
`refresh=wait_for` so it is searchable once the `201` is returned (3.1). The document upload
checks the client with a real-time `GET` (3.2).

## Requirements

- `EmailReservations`:
  - `reserve(key, client_id)`: `client-emails/_create/{key}`; an existing
    reservation raises a conflict error the service turns into `409`.
  - `release(key, client_id)`: reads the reservation and deletes it only
    while it holds `client_id`, conditional on the `_seq_no` and
    `_primary_term` just read. A missing reservation, another client's, or
    a `409` on the delete (changed since the read) deletes nothing and
    isn't an error.
- `Clients`:
  - `save(client)`: `clients/_create/{id}` with `refresh=wait_for`.
  - `exists(id)`: `GET clients/_doc/{id}`, `_source` off.
- Every call goes through the alias, never the versioned index.
- Connection errors, timeouts and unexpected responses raise
  `DependencyUnavailable("opensearch")` (1.3), with the cause chained. The
  status for each answer follows 0032's notes.
- A write (`reserve`, `save`, `release`'s delete) whose outcome is unknown,
  because it timed out or lost its connection after it may have been sent,
  raises `WriteOutcomeUnknown`, a `DependencyUnavailable`.
- In-memory fakes for both protocols, shared by unit and component tests,
  with a way to make each call fail.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [ ] On `nevis-test`, a reserved key can't be reserved again, a released
      one can, and a saved client is found by a `term` search straight
      after `save` returns (integration).
- [ ] `exists` is true for a saved client and false for an unknown ID
      (integration).
- [ ] An email key with `/`, `?` or `#` is stored as exactly that `_id`
      (integration, following 0032).
- [ ] Given a timeout or a refused connection, each method raises
      `DependencyUnavailable` (unit).
- [ ] The fakes behave like the repositories on the same cases (unit).
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0038
- Blocks: 0040

## Assumptions

- None.

## Technical Notes

- The repositories take the client from the startup context (6.2) through
  a dependency in `app/api/dependencies.py`; component tests override it
  with the fakes (7.2).
- The `client-emails` document holds only `client_id` (2.3).
- `exists` is the read the document upload needs; there's no
  `GET /clients/{id}` (5.1).

## Drafting Notes

- A separate ticket from `POST /clients` so the OpenSearch answers are
  tested on their own against the real stack, and the endpoint ticket
  holds only the business rules.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.3, 2.0, 2.1, 2.3, 3.1, 3.2, 4.1, 6.1, 6.2, 7.3)
- Notes: 0032's notes
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0031
