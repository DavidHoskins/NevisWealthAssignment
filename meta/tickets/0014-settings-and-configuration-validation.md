---
ticket_id: 0014
title: "Settings and Configuration Validation"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0011"
tags: [config, fastapi]
---

# 0014: Settings and Configuration Validation

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add `app/config.py` with a pydantic-settings `Settings` class for the
variables the startup check reads, so invalid values stop startup.

## Context

All runtime settings are environment variables, validated by
pydantic-settings, and invalid values stop startup (6.7, ADR-0008).
`.env.example` lists only variables that something reads (0007).

## Requirements

- `Settings` with the 6.7 defaults for: `OPENSEARCH_URL`,
  `OPENSEARCH_STARTUP_TIMEOUT_SECONDS`, `EMBEDDING_MODEL_NAME`,
  `EMBEDDING_MODEL_VERSION`, `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS`,
  `OLLAMA_URL`, `SUMMARY_MODEL`, `SUMMARY_MODEL_PULL_TIMEOUT_SECONDS`.
- URLs must be http(s), timeouts positive, names not blank.
- `create_app()` accepts `Settings`, so tests can pass their own; the
  module-level `app` loads them from the environment.
- `.env.example` lists each variable with its default.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [ ] Given no environment, `Settings` has the 6.7 defaults.
- [ ] Given a non-http(s) URL, a zero or negative timeout, or a blank model
      name, loading fails with an error naming the variable.
- [ ] Given an invalid value in the `api` container's environment, the api
      exits non-zero and the error is in `make logs`.
- [ ] `.env.example` lists each variable; `make env` still works.
- [ ] `make check` passes.

## Open Questions

- None.

## Dependencies

- Blocked by: 0013, 0022
- Blocks: 0015

## Assumptions

- Every variable has a default, so the stack runs without `.env` changes.

## Technical Notes

- `API_KEYS`, the logging, search and summary variables, and the deployment
  variables (`OPENSEARCH_USERNAME`/`PASSWORD`/`CA_CERT` and the `https://`
  rule) are added by the tickets that read them.
- The integration fixtures read `os.environ` (0008); they can switch to
  `Settings` here.

## Drafting Notes

- Blocked by 0013 and 0022 so that the spikes (0012, 0013, 0022) come first
  (decided with the user). Only its embedding-model defaults depend on an
  answer: 0022's, if it changes the model.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.4, 6.7)
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0011
