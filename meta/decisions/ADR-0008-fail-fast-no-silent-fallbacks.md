---
adr_id: ADR-0008
date: "2026-12-01T12:18:10+00:00"
author: DavidHoskins
status: accepted
tags: [reliability, error-handling, principles]
---

# ADR-0008: Fail Fast and Loudly; No Silent Fallbacks

**Date**: 2026-12-01
**Status**: Accepted
**Author**: DavidHoskins

## Context

The service depends on OpenSearch (storage, search and embeddings) and
Ollama (summaries). Earlier proposals degraded quietly when a dependency was
missing. For example, ADR-0006 stored an extractive summary when Ollama was
unavailable. Quiet degradation hides faults: the service looks healthy while
producing worse results, and nobody is prompted to fix the cause. In
production we want an engineer to step in instead.

## Decision Drivers

- Problems must be visible straight away, not discovered later through bad data
- An honest picture of health for whatever runs the service (compose, orchestrator, monitoring)
- Simpler code: one path per operation, not a main path plus a degraded one

## Considered Options

1. **Graceful degradation** — fallbacks (for example, extractive summaries) keep requests succeeding with lower quality
2. **Fail fast and loudly** — missing or misconfigured dependencies stop the service from starting, and failures at request time return explicit errors

## Decision

We will fail fast and loudly:

- **Startup:** the API checks every dependency and the state it needs before
  accepting traffic: OpenSearch reachable, model deployed, pipelines and
  indices present with the expected versions, Ollama reachable with its model
  available. If anything is missing and can't be created, or exists in an
  unexpected state (for example, a different mapping version), the process
  logs a clear error and exits non-zero.
- **At request time:** if a dependency fails during a request, the request
  fails with an explicit error (`503 Service Unavailable`, or `502`/`504`
  where it fits), the error is logged with context, and **nothing is half
  saved**. There are no fallback results.
- **Configuration:** settings that are invalid or missing stop startup
  (pydantic-settings validation); no silent defaults for anything that
  affects behaviour in production.

Retries are allowed when they're bounded and logged (for example, waiting
for OpenSearch to become healthy at startup). They're for transient faults,
not a replacement for failing.

## Consequences

### Positive

- Faults show up immediately and point to their cause
- No silently degraded data (such as stored low-quality summaries that look like LLM output)
- Fewer code paths to build and test

### Negative

- Lower availability: an Ollama outage blocks document uploads
- Running locally needs the full stack (about 6 GB of Docker memory)

### Neutral

- Health and readiness endpoints report dependency status explicitly
- Retry and timeout values are configuration, set deliberately per environment

## References

- `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md` — Fallback removed under this principle
- `meta/research/2026-12-01-search-api-architecture.md` — Startup checks (section 1)
