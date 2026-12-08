---
ticket_id: 0035
title: "OpenSearch Request Timeout and Retry Policy"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0031"
tags: [opensearch, config, reliability]
---

# 0035: OpenSearch Request Timeout and Retry Policy

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Build the OpenSearch client in one factory with an explicit request timeout,
`OPENSEARCH_REQUEST_TIMEOUT_SECONDS`, and no transport retries, so every
retry the app makes is its own, bounded and logged.

## Context

The lifespan builds `AsyncOpenSearch(hosts=[...])` inline with
opensearch-py's defaults: three silent retries on connection errors, `502`,
`503` and `504`, and a 10 s timeout (0015 review, findings 10 and 13). The
same client serves requests (6.2), and the transport policy can't change
per call. A retried `_create` whose first try was applied would answer
`409` to its own request, and a retried reservation would report the
caller's own email as taken. ADR-0008 allows retries only when they're
bounded, logged and deliberate. The deployment step will add TLS and
credentials to the same construction (8.5).

## Requirements

- A factory, e.g. `build_opensearch(settings)`, builds the client with
  `max_retries=0`, `retry_on_timeout=False` and
  `timeout=OPENSEARCH_REQUEST_TIMEOUT_SECONDS`. The lifespan uses it.
- `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`: a positive number, default `15`
  (0032): the slowest create of a worst-case document at the cap took
  3.93 s, × 3 for a busier machine, rounded up to a multiple of 5.
- The startup check keeps working: its polling waits retry on their own
  (`poll_until`), and each request in them is bounded by the new timeout.
- Design 1.2, 6.2 and 6.7, `.env.example` and the README list the setting
  and say there are no transport retries.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [ ] Given the settings, the factory's client has no retries, the
      configured timeout and the configured URL (unit).
- [ ] Given an invalid timeout, settings fail naming the variable (unit).
- [ ] Given a cluster that answers `503` once, a request made with the
      client fails at once, and opensearch-py logs no retry (unit).
- [ ] The startup check still passes on an empty cluster and on a second
      start (integration).
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0034
- Blocks: 0036

## Assumptions

- 0032 found the exceptions opensearch-py raises for a timeout and a
  refused connection with `max_retries=0` (Technical Notes).

## Technical Notes

- The factory gives tests a seam, so they no longer monkeypatch
  `main.AsyncOpenSearch` (0015 review, finding 10).
- Request-time errors are mapped to `503` by the repositories (0039),
  through 0037's domain errors.
- Measured in 0032: the app's client today sends a request that gets
  `502`, `503` or `504` four times (three silent retries); with
  `max_retries=0` the server sees it once. A timeout raises
  `ConnectionTimeout`, a refused connection `ConnectionError`.

## Drafting Notes

- `max_retries=0` was chosen over a small explicit count (0015 review
  suggested "set explicitly"): a write that times out may still have been
  applied, so only code that knows the operation should retry it.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 1.3, 6.2, 6.7, 8.5)
- Reviews: `meta/reviews/prs/0015-opensearch-connection-and-startup-check-hook-review-1.md` (findings 10, 13)
- Notes: 0032's notes
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`,
  `meta/decisions/ADR-0007-opensearch-single-store.md`
- Parent: 0031
