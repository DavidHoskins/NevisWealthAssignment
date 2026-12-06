---
ticket_id: 0020
title: "Ollama Summary Model Check"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0011"
tags: [bootstrap, ollama, summaries, testing]
---

# 0020: Ollama Summary Model Check

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add startup step 7: check that Ollama is reachable and has `SUMMARY_MODEL`,
and pull the model with `POST /api/pull` if it's missing, with a timeout and
logged progress. Integration runs keep the model in a test-only volume, so
it's downloaded once.

## Context

The model is pulled at startup (1.2, decision 1.A b). The first start waits
for a download of about 1 GB; later starts reuse the named volume. Summaries
have no fallback (ADR-0006, ADR-0008). Without a cache, every
`make test-integration` would download the model again (0008 technical note).

## Requirements

- An `httpx.AsyncClient` for `OLLAMA_URL`, created in the lifespan hook and
  closed on shutdown.
- Unreachable → startup fails at once, with no retry (1.2, row 7).
- Model listed by `/api/tags` → continue. Missing → pull it, streaming the
  progress and logging it at intervals.
- A pull error, or no result within `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS` →
  startup fails.
- `docker-compose.test.yml` mounts a test-only named volume, declared
  `external`, for the `ollama` models. `make test-integration` creates it if
  it's missing, and `down -v` keeps it. The dev volume isn't touched.
- Tests are written first: unit tests with `respx`, integration on
  `nevis-test`.

## Acceptance Criteria

- [ ] Given the model is present, nothing is pulled (unit).
- [ ] Given the model is missing, it's pulled and then listed (integration).
- [ ] Given Ollama unreachable, a pull error or a timeout, startup fails with
      a clear error (unit).
- [ ] A second `make test-integration` doesn't download the model again, and
      the test volume survives the teardown.
- [ ] The dev stack's `nevis_ollama-models` volume is unchanged by a run.
- [ ] `make up` reuses the model 0009 left in the dev stack.
- [ ] The README says how to remove the test model volume.
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0015
- Blocks: summaries (a later step)

## Assumptions

- Compose starts `api` only after `ollama` is healthy (0007), so an
  unreachable Ollama is a real fault.

## Technical Notes

- `qwen2.5:1.5b` is 986 MB (0009).
- The integration test for "missing → pulled" needs a missing model even
  though the volume persists. One option is to pull and then delete a tiny
  second model; the plan chooses.
- `make clean` doesn't remove the external volume; it's removed with
  `docker volume rm`.

## Drafting Notes

- The model cache was decided with the user: a test-only external volume.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 1.6, 3.3, 6.6, 6.7)
- Decisions: `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0011
