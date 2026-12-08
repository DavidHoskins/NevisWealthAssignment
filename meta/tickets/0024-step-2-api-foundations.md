---
ticket_id: 0024
title: "Step 2: API Foundations"
date: "2026-12-07T19:39:42+00:00"
author: DavidHoskins
type: epic
status: review
priority: high
parent: ""
tags: [fastapi, logging, security, errors, health]
---

# 0024: Step 2: API Foundations

**Type**: Epic
**Status**: Review (all six tickets are built; 0026 and 0028 await the user's review, see `meta/notes/unattended-run-log.md`)
**Priority**: High
**Author**: DavidHoskins

## Summary

Build what every endpoint needs before the first one is written: JSON logs
with central redaction and request IDs, problem+json errors with the
standard REST status codes, API-key authentication, and `/health` with the
api's compose health check. No business endpoints are added.

## Context

Step 1 (0011) is done: the startup check brings OpenSearch and Ollama to the
state the design needs, and the app has no routes yet. Each business
endpoint (3, 4, 5) relies on the same cross-cutting pieces: personal data
kept out of logs (6.5), errors as RFC 9457 problem details (5.3, 5.4), and
an API key (8.4, ADR-0009). Building them first means step 3's routes only
add business rules. `/health` is the first code that uses the OpenSearch and
Ollama clients during a request, so the lifespan starts keeping them for
request handlers here. The api's compose health check then lets `make up`
wait for the startup check, which also removes the README's warning about
re-running `make up` during a first start.

## Requirements

- Every log line is one JSON object with `timestamp`, `level`, `logger`,
  `event`, `request_id` and context fields; third-party loggers included.
- One redaction filter covers every record, configured by
  `LOG_REDACT_FIELDS` and `LOG_REDACT_HMAC_KEY`; the API key never appears
  in logs.
- Every response carries `X-Request-ID`; the query string is never logged.
- Every error, FastAPI's own included, is `application/problem+json` with
  the 5.3 status codes, and no body holds personal data or internal details.
- Business routes require `X-API-Key`; `/docs`, `/openapi.json` and
  `/health` don't. Startup fails without keys.
- `/health` reports up/down per dependency, and the api's compose health
  check uses it.
- New settings are validated (6.7) and listed in `.env.example`.

## Acceptance Criteria

- [ ] Tickets 0025–0030 are done. (Not yet: 0025, 0027, 0029 and 0030
      are done; 0026 and 0028 are in review, unmerged.)
- [x] After `make up`, `make ps` shows the api healthy, and
      `GET /health` without a key returns `200` with every dependency up.
      With `ollama` stopped, it returns `503` with `ollama` down.
- [x] `GET /no-such-path?q=john.doe@neviswealth.com` returns a `404`
      problem+json body with an `X-Request-ID` header, and `make logs`
      shows one JSON request line with that ID and no part of the query.
- [x] Without `API_KEYS`, the api exits non-zero with an error naming the
      variable and not showing any key.
- [x] `make check` and `make test-integration` pass.
- [x] The design records the `/health` body, the request log line and the
      build order.

## Open Questions

- None.

## Dependencies

- Blocked by: 0011
- Blocks: step 3 (write flows) onwards

## Assumptions

- `.env` from `make env` already holds a random `API_KEYS` value.
- The dev stack's state from step 1 is reused; no mapping or pipeline
  changes, so no `make clean`.

## Technical Notes

Child tickets, in order:

| # | Type | Title |
|---|---|---|
| 0025 | task | JSON logging |
| 0026 | task | Log redaction |
| 0027 | task | Request IDs and the request log line |
| 0028 | task | Problem details errors |
| 0029 | task | API key authentication |
| 0030 | task | Health endpoint and API health check |

## Drafting Notes

- Step 2 is the cross-cutting HTTP layer, kept apart from the write flows so
  that each step stays small and step 3's tickets carry only business rules.
  The design's build order had no steps after the open questions; the order
  (step 3 write flows, step 4 search with 0023 first, step 5 dataset, seed
  and evaluation, step 6 deployment security) was added to it in the same
  commit as these tickets.
- No spike: nothing here depends on unverified engine behaviour.
- Without business routes, the API key and the `400`/`415`/`422` handlers
  are tested through routes the tests add to the app.
- **Out of scope:**
  - Schemas, repositories, services and routes (3, 4, 5.2), and
    opensearch-py's request-time timeout and retry policy for them (0015
    review, findings 10 and 13).
  - The `api` service in the `nevis-test` project.
  - Splitting `app/bootstrap/checks.py`, the 0020 simplify follow-ups and
    the test tidies from the 0016–0021 reviews: one tidy ticket in step 3
    (decided with the user).
  - Deployment: OpenSearch security, the `https://` settings rule,
    `make certs`, `make deploy-env`, `make test-deploy-smoke`.
- The documentation fixes found while drafting this step are in the same
  commit as these tickets.
- The README is extended in each ticket.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.3, 5.1, 5.3, 5.4, 6.5, 6.7, 7.1, 7.2, 8.3, 8.4)
- Decisions: `meta/decisions/ADR-0001`, `ADR-0008`, `ADR-0009`
- Related: 0025, 0026, 0027, 0028, 0029, 0030
