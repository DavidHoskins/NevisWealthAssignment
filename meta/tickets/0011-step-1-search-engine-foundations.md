---
ticket_id: 0011
title: "Step 1: Search Engine Foundations"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: epic
status: done
priority: high
parent: ""
tags: [opensearch, ollama, bootstrap, search]
---

# 0011: Step 1: Search Engine Foundations

**Type**: Epic
**Status**: Done
**Priority**: High
**Author**: DavidHoskins

## Summary

Answer open questions 1 and 3 by hand against the dev stack, and spike the
brief's "address proof" example (0022), then build the startup check: when
the API starts, it brings OpenSearch and Ollama to the state the design needs
(check, then initialise, 1.2). No endpoints are added.

## Context

Step 0 (0001) is done, and open questions 4 and 6 were answered in 0009. The
design's build order answers questions 1–3 before any feature code depends on
them. Questions 1 and 3 are spiked by hand first, as in 0009, so their
answers (and any fallback) are known before the pipelines and mappings are
written as code. The startup check tickets then reuse the definitions the
spikes proved. 0022 then spikes the brief's "address proof" example, raised
by 0012, before 0016–0018, since each of its candidates changes what they
build. Question 2's calibration needs the synthetic dataset (7.4) and belongs
to a later step.

## Requirements

- Open questions 1 and 3 are answered with commands and outputs under
  `meta/notes/`, and the design records the answers.
- The brief's "address proof" example is spiked by hand (0022), and the
  design records the user's choice of candidate.
- Settings are validated with pydantic-settings; invalid values stop startup.
- The lifespan hook runs the startup check in the order of 1.2. Each step
  reads first, creates only what's missing, leaves what exists untouched, and
  stops startup on an unexpected state.
- Mappings and pipelines are versioned JSON files in
  `app/bootstrap/resources/`, all at version 1.
- Indices are versioned (`*-v1`) and reached through aliases.
- The open question 1 check stays in the integration suite (7.3).

## Acceptance Criteria

- [x] Tickets 0012–0022 are done.
- [x] After `make clean` and `make up`, the api creates every resource in 1.2
      and keeps running. A second `make up` creates and republishes nothing,
      and the logs show each resource as found. Verified on a throwaway
      Compose project to keep the dev data:
      `meta/validations/2026-12-07-0011-step-1-search-engine-foundations.md`.
- [x] Given a resource in an unexpected state (version mismatch, model
      `FAILED`), the api exits non-zero with a clear error.
- [x] `make check` and `make test-integration` pass.
- [x] Open questions 1 and 3 are marked resolved in the design, and it
      records the choice for the brief's "address proof" example (0022).

## Open Questions

- None.

## Dependencies

- Blocked by: 0001
- Blocks: step 2 onwards

## Assumptions

- The dev stack's state from 0009 (the ML Commons setting, MiniLM `1.0.2`
  deployed, `qwen2.5:1.5b` pulled) is reused by the spikes and by the startup
  check, or removed with `make clean`.

## Technical Notes

Child tickets, in order:

| # | Type | Title |
|---|---|---|
| 0012 | spike | Radial search inside hybrid (open question 1) |
| 0013 | spike | Expensive queries setting (open question 3) |
| 0022 | spike | Brief's address proof example |
| 0014 | task | Settings and configuration validation |
| 0015 | task | OpenSearch connection and startup check hook |
| 0016 | task | Cluster settings and embedding model |
| 0017 | task | Ingest and search pipelines |
| 0018 | task | Index bootstrap with aliases: documents and client emails |
| 0019 | task | Client mapping and analyzers |
| 0020 | task | Ollama summary model check |
| 0021 | task | Radial search integration test |

## Drafting Notes

- Questions 1 and 3 are spiked by hand first (decided with the user), and
  0021 turns the question 1 finding into a lasting integration test.
- **Out of scope:**
  - JSON logging, request IDs and redaction (6.5). This step logs with the
    standard `logging` module, and nothing it logs is personal data.
  - problem+json errors (5.4), API keys (8.4), `/health` and the `api` health
    check (5.1, 8.3).
  - Schemas, routes, services, query builders and RRF (3–5).
  - Open question 2's calibration, the dataset, `make seed` and
    `make test-eval` (7.4). 0022 covers only the brief's "address proof"
    example, raised by 0012.
  - Deployment: OpenSearch security, the `https://` settings rule, `make certs`.
- Startup check integration tests call the check in-process from the `tools`
  container against `nevis-test`; the `api` service isn't added to the test
  project yet (0008).
- The documentation fixes found while drafting this step are in the same
  commit as these tickets. Two depend on later answers and are finished by
  0013 and 0016.
- The README is extended in each ticket.
- 0022 was added after 0012 found that MiniLM doesn't pass the brief's
  "address proof" example (decided with the user). It comes before 0016–0018
  because each of its candidates changes what they build.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 2, 4.1, 4.4, 6.1, 6.7, 7.3, open questions)
- Notes: `meta/notes/2026-12-06-0009-first-make-up-checks.md`,
  `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`,
  `meta/notes/2026-12-06-0013-expensive-queries-setting-open-question-3.md`
- Decisions: `meta/decisions/ADR-0003`, `ADR-0004`, `ADR-0006`, `ADR-0007`, `ADR-0008`
- Related: 0012, 0013, 0014, 0015, 0016, 0017, 0018, 0019, 0020, 0021, 0022
