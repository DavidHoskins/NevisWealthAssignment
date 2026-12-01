---
ticket_id: 0008
title: "Integration Test Harness"
date: "2026-12-01T17:19:41+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0001"
tags: [scaffolding, testing, docker]
---

# 0008: Integration Test Harness

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add `make test-integration`, which runs the integration suite against a
separate compose project (`-p nevis-test`) and tears it down afterwards, with
a first test confirming OpenSearch and Ollama are reachable.

## Context

Integration tests use the real stack, configured like production, and must
not touch development data (7, 7.3). The first feature integration test (open
question 1, radial search) depends on this harness.

## Requirements

- `make test-integration`:
  - starts `opensearch` and `ollama` under `docker compose -p nevis-test`
  - waits for them to be healthy
  - runs `pytest -m integration` in the `tools` container, joined to the test
    project's networks
  - tears the project down (`down -v`) afterwards, **also when tests fail**,
    and returns the test exit code
- Service URLs are passed to the tests as environment variables.
- Tests written first, reviewed with the user and run by the user before the
  harness code is written (CLAUDE.md rule 3).

## Acceptance Criteria

- [ ] Given the test stack is running, when the integration suite runs, then a
      test confirms OpenSearch's cluster health is `green` or `yellow`.
- [ ] Given the test stack is running, when the integration suite runs, then a
      test confirms Ollama answers `GET /api/tags`.
- [ ] While the dev stack is running, `make test-integration` doesn't change
      its containers or volumes.
- [ ] After the run, no `nevis-test` containers, networks or volumes are left.
- [ ] Given a failing test, `make test-integration` exits non-zero and still
      tears down.

## Open Questions

- None.

## Dependencies

- Blocked by: 0007
- Blocks: step 1 (open question 1, radial search)

## Assumptions

- The test stack's ports aren't published to the host, so it doesn't clash
  with the dev stack.

## Technical Notes

- Every run downloads the Ollama model into a fresh volume. If that gets too
  slow, a shared, read-only model cache is an option; raise it with the user
  before changing anything.

## Drafting Notes

- The `api` service isn't started in the test project yet; later tickets add
  it once there's behaviour to test end to end.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.6, 7, 7.3)
- Parent: 0001
