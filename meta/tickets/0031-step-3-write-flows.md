---
ticket_id: 0031
title: "Step 3: Write Flows"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: epic
status: draft
priority: high
parent: ""
tags: [fastapi, opensearch, ollama, clients, documents, summaries]
---

# 0031: Step 3: Write Flows

**Type**: Epic
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Build the brief's two write endpoints: `POST /clients`, with email
uniqueness through the `client-emails` reservation, and
`POST /clients/{id}/documents`, which summarises the document with Ollama
before saving it. Two spikes check the engine behaviour the flows rely on
first, and one tidy ticket clears the step 1 and step 2 follow-ups before
the new code builds on them.

## Context

Step 2 (0024) is built: JSON logs with redaction, request IDs,
problem+json errors, API keys and `/health`. `BUSINESS_ROUTERS` is still
empty. The write flows (3.1–3.4) are the first business code: the first
schemas (5.2), the first repositories and the summariser behind protocols
(6.2), and the first request-time writes to OpenSearch and calls to
Ollama. Several step 1 and step 2 reviews deferred work to this step: the
tidy ticket named in the build order, opensearch-py's request-time
timeout and retry policy (0015 review, findings 10 and 13), how services
signal `409` and `502`/`503`/`504` (0028 review), and three follow-ups
from 0029 (an allowlist test, API key parsing, a body size limit).

## Requirements

- The engine behaviour the write flows rely on is checked by hand first:
  OpenSearch's create, conflict and ingest-failure answers, and Ollama's
  context window, truncation and timing (3.1–3.3).
- The startup check is split by resource, `StartupContext.ollama` is
  required, `/health` no longer imports bootstrap internals, and the tests
  share their fakes and helpers.
- The OpenSearch client has an explicit request timeout and no hidden
  retries.
- A request body over a size limit is refused before it is parsed; every
  route outside an allowlist needs a key.
- Services raise domain errors that one set of handlers maps to `404`,
  `409`, `502`, `503` and `504` problem+json responses.
- `POST /clients` validates (5.2), reserves the email, saves the client
  with `refresh=wait_for`, and compensates on failure (3.1, 3.4).
- `POST /clients/{id}/documents` validates, checks the client, summarises
  with Ollama, and saves with `refresh=wait_for` (3.2, 3.3).
- New settings are validated (6.7) and listed in `.env.example` and the
  README.

## Acceptance Criteria

- [ ] Tickets 0032–0044 are done.
- [ ] After `make up`, `POST /clients` with a key returns `201` and the
      Client; the same email again, in another case, returns `409` with
      no email in the body.
- [ ] `POST /clients/{id}/documents` for that client returns `201` with a
      non-empty `summary`; for an unknown or non-UUID ID, `404`.
- [ ] With `ollama` stopped, a document upload returns `503` and nothing
      is stored.
- [ ] `/docs` shows both endpoints with the `ApiKey` scheme and their
      error responses.
- [ ] `make check` and `make test-integration` pass.
- [ ] The design records the decisions in the Drafting Notes below.

## Open Questions

- None. The choices left open by the design are taken in the Drafting
  Notes.

## Dependencies

- Blocked by: 0024
- Blocks: the README pass

## Assumptions

- The dev stack's state from step 1 is reused. One mapping change, 0042's
  analyser token limit; an existing dev stack needs `make clean` or a
  one-line `PUT _settings` (README).
- 0026 and 0028 are still unmerged, awaiting the user; this step builds on
  `base/after-0028`, as the run log describes.

## Technical Notes

Child tickets, in order:

| # | Type | Title |
|---|---|---|
| 0032 | spike | OpenSearch write path behaviour |
| 0033 | spike | Ollama summary call behaviour |
| 0034 | task | Tidy: split the startup check and share test helpers |
| 0035 | task | OpenSearch request timeout and retry policy |
| 0036 | task | Request body limit and route guards |
| 0037 | task | Domain errors as problem details |
| 0038 | task | Client schemas |
| 0039 | task | Client and email repositories |
| 0040 | task | Create client endpoint |
| 0041 | task | Ollama summariser |
| 0042 | task | Document schemas and repository |
| 0043 | task | Create document endpoint |
| 0044 | task | Search endpoint (added by the scope cut) |

## Drafting Notes

Choices the design left open, taken with the recommended option (each
ticket records its own in more detail):

- **Two spikes first** (0032, 0033), as step 1 did for engine behaviour:
  3.2's "the pipeline fails, OpenSearch rejects the write, nothing is
  stored" and 3.3's "nothing is silently cut off" are unverified, and they
  decide the error mapping, the timeouts and the summariser's checks.
- **Services raise domain errors**, mapped to problem+json by handlers in
  `ERROR_HANDLERS` (0037). Services stay free of `HTTPException`, as the
  0028 review recommended. Recorded in design 5.4 by 0037.
- **One OpenSearch client, no transport retries, an explicit timeout**
  (0035): `max_retries=0` and a new `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`.
  A hidden retry of a `_create` whose first try was applied would answer
  `409` to its own request, so retries happen only where code makes them
  and logs them: the startup polling and the compensating delete.
- **A request body size limit with `413`** (0036): a new
  `REQUEST_BODY_MAX_BYTES` and a `413` problem+json, checked before the
  body is parsed and before the key. **REVIEW:** this adds a status code
  and a setting to the contract in 5.1, 5.3 and 6.7, which the design
  didn't have; 0029's review left it to this step.
- **The email is kept as sent** (0038), checked with `email-validator`
  directly. Pydantic's `EmailStr` returns a normalised address with the
  domain lower-cased (`John.Doe@NevisWealth.COM` →
  `John.Doe@neviswealth.com`, checked in the `tools` image while drafting),
  which 3.1's "stored as sent, trimmed only" rules out, and accepts
  `Name <address>`. The uniqueness key is the email key (design 3.1).
  Likewise, `social_links` are validated as http(s) URLs but kept as sent:
  pydantic's `HttpUrl` adds a trailing slash and lower-cases the host.
- **Text fields are NFC-normalised on write** (0038, 0042): names,
  description, title and content. Decomposed accents split or escape the
  analyzers (0019 review), and that review placed the fix in the write
  path. NFC keeps canonical equivalence; `q`'s NFKC (4.1) stays a step 4
  matter.
- **The compensating delete's retry count and backoff are fixed in code**
  (0040), like the startup check's delays; each try is bounded by
  `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`.
- **An empty summary is a `502`** (0041): the dependency answered, but not
  with a usable summary. 3.3 said only that it counts as a failure.
- **`DocumentSummary` waits for 0044**: only search results use it.
- **Integration tests run the app in-process with its lifespan** against
  `nevis-test`, as 0030's did; the test project still has no `api`
  service.
- **The tidy ticket** (0034) also raises the api's `start_period` to cover
  the worst-case first start (0030 review), and takes the 0016–0021 test
  tidies that the PR documents left for a later tidy. 0029's three
  follow-ups go to 0036 with the body limit, since all three guard routes
  with bodies.
- **Scope cut (2026-12-08):** to finish today, `GET /search` (0044) joins
  this step, built in lean mode; a README pass follows. Steps 4–6 become
  future work (design build order).
- **Out of scope:**
  - 0023, query expansion (was step 4): future work.
  - The dataset, `make seed`, `make test-eval` and calibration (was step
    5): future work.
  - Deployment: TLS and credentials in the OpenSearch client factory,
    `make certs`, `make test-deploy-smoke` (was step 6): future work.
  - Automatic cleanup of stray reservations (3.4, option b) and
    asynchronous summaries: future work.
- The documentation fixes found while drafting this step are in the same
  commit as these tickets: design 1.3's dependency-error codes and the
  build order's step 3 row.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.3, 2.3, 3, 4.1, 5, 6.1, 6.2, 6.5, 6.7, 7.1–7.3, 8.3, 8.4)
- Decisions: `meta/decisions/ADR-0005`, `ADR-0006`, `ADR-0007`, `ADR-0008`, `ADR-0009`
- Notes: `meta/notes/unattended-run-log.md`
- Related: 0032, 0033, 0034, 0035, 0036, 0037, 0038, 0039, 0040, 0041, 0042, 0043
