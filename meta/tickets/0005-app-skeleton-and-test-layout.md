---
ticket_id: 0005
title: "App Skeleton and Test Layout"
date: "2026-12-01T17:19:41+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0001"
tags: [scaffolding, fastapi, testing]
---

# 0005: App Skeleton and Test Layout

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Create the `app/` package with an empty `create_app()` factory and the four
test suite folders, with the first tests written before the code.

## Context

Later tickets add routes, services and repositories into the layout from
section 6.1. Component tests call the whole app in-process through
`httpx.ASGITransport` (7), so the app must be built by a factory that tests
can call.

## Requirements

- `app/main.py` with `create_app() -> FastAPI` and a module-level `app`.
  The empty `app/__init__.py` already exists (0004).
- Only the packages needed now are created; the rest of the 6.1 tree is added
  by the tickets that fill it.
- `tests/unit/`, `tests/component/`, `tests/integration/`, `tests/evaluation/`,
  each marked with its pytest marker.
- A shared component-test fixture giving an `httpx.AsyncClient` over
  `ASGITransport(app=create_app())`.
- Tests written first, reviewed with the user and run by the user before
  `create_app()` is implemented (CLAUDE.md rule 3).

## Acceptance Criteria

- [ ] Given the app, when `GET /openapi.json` is called, then it returns `200`
      with a valid OpenAPI document.
- [ ] Given the app, when `GET /docs` is called, then it returns `200` HTML.
- [ ] Given the app, when an unknown path is called, then it returns `404`.
- [ ] `create_app()` returns a new app each call (no shared global state
      between tests).
- [ ] The tests pass with `mypy --strict` and ruff clean.

## Open Questions

- None.

## Dependencies

- Blocked by: 0004
- Blocks: 0006

## Assumptions

- The `404` body is FastAPI's default here; the problem+json format (5.4) is a
  later feature ticket that changes this test.

## Technical Notes

- Until 0006 adds `make test-component`, the tests are run with
  `docker run` of the `dev` image, with the repo bind-mounted (the image
  holds no code).

## Drafting Notes

- The title and version in the OpenAPI document are left for the API contract
  tickets.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (6.1, 6.2, 7)
- Parent: 0001
