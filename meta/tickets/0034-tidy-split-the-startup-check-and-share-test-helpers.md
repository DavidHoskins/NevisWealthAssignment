---
ticket_id: 0034
title: "Tidy: Split the Startup Check and Share Test Helpers"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: task
status: draft
priority: medium
parent: "0031"
tags: [bootstrap, testing, refactor, docker]
---

# 0034: Tidy: Split the Startup Check and Share Test Helpers

**Type**: Task
**Status**: Draft
**Priority**: Medium
**Author**: DavidHoskins

## Summary

Split `app/bootstrap/checks.py` by resource, make `StartupContext.ollama`
required, stop `/health` importing bootstrap internals, and give the tests
one home for their fakes and helpers. Raise the api's `start_period` to
cover the worst-case first start. No other behaviour changes.

## Context

The build order names one tidy ticket for step 3 (decided with the user in
0024). `checks.py` holds every startup step in about 540 lines (0016 review,
finding 17; 0018 review). 0020's simplify step left three follow-ups. The
0016–0021 reviews left test tidies "for a later tidy". 0030 shares fakes
from `tests/unit/fakes.py` with the component tests, has three `tags()`
helpers, and has `app/services/health.py` import `READY_STATUSES`,
`NotReady` and `StartupContext` from `app.bootstrap.checks`. Step 3's
repositories and services will import the startup context too, so it moves
before they arrive.

## Requirements

- **Split `checks.py`**: the runner and its shared pieces (`StartupContext`,
  `Step`, `run_startup_check`, `poll_until`, `request`, the errors) apart
  from the steps, each resource's steps in its own module, and `STEPS` in
  one place in the order of 1.2. Messages that name a step by number
  (0017 review, finding 12) name the resource instead.
- **`StartupContext.ollama` is required** (0020 simplify follow-up), so
  `check_ollama` and step 7 lose their `None` branches.
- **No bootstrap internals outside `app/bootstrap`:** what `/health` and
  step 3's code share with the startup check (the context, the ready
  statuses, `NotReady`, the Ollama tag helpers) lives in modules that
  aren't step internals. The plan picks the module names; design 6.1
  shows them.
- **Tests:**
  - shared fakes move from `tests/unit/fakes.py` to `tests/` (0030
    review), and one `tags()` helper replaces the three in
    `tests/unit/fakes.py`, `test_ollama.py` and `test_summary_model.py`;
  - one integration `run_steps` / startup-context fixture replaces the
    copies in `test_indices.py`, `test_pipelines.py`,
    `test_embedding_model.py` and `test_radial_search.py`, and
    `test_client_mapping.py` stops importing from `test_indices.py`
    (0019, 0020, 0021 reviews). OpenSearch-only tests don't need step 7
    (0020 review);
  - one log helper replaces the `messages(caplog)` and `records` copies
    (0020 simplify follow-up);
  - the 0016–0021 test tidies listed in Technical Notes.
- **Compose:** the api's `start_period` covers the worst-case first start
  with the default timeouts (about 35 minutes, 0030 review), e.g. `40m`;
  design 8.3 and the README say how it is derived.
- `make check` and `make test-integration` pass with the same tests, apart
  from the moves and the tidies; the README and design 6.1 match the new
  layout.

## Acceptance Criteria

- [ ] No module outside `app/bootstrap` imports from a step module; `grep`
      shows it.
- [ ] `StartupContext` can't be built without an Ollama client (mypy).
- [ ] No test module imports from another test module or from
      `tests/unit/` outside the unit suite.
- [ ] The unit, component and integration test counts are unchanged, apart
      from tests the tidies add, and coverage stays at or above 90%.
- [ ] `docker compose config` shows the api's new `start_period`, recorded
      before and after in `meta/validations/`.
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0033
- Blocks: 0035

## Assumptions

- None.

## Technical Notes

The 0016–0021 test tidies (from each PR document's "Left as comments"):

- 0016: the two timeouts set to the same 0.2 s in tests (finding 9); the
  never-settles test matches only the model ID (round 2, finding 8); the
  fakes' errors and replies scripted three ways (finding 22).
- 0017: the default `missing_ok=False` isn't pinned by a `404` test
  (finding 2); `kind` in `PIPELINE_CASES` names a fake attribute
  (finding 10).
- 0018: the stray-write test deletes `documents-v1` (write to
  `documents-v999` instead); the integration tests name the auto-create
  setting two ways; `find_mappings` is tested against one non-matching
  name.
- 0019: the `DEPLOY_FAILED`-after-deploy test doesn't pin which error was
  raised; one shared `model_states` script ties unit tests to the number
  of reads.
- 0020: the pull throttle is tested only at 0 s and 1000 s (a stepped
  clock); the fixture teardown errors when the pull didn't happen.
- 0021: the alias guard doesn't use `alias_targets`.

Configuration with no code (`start_period`) is verified by commands, before
and after (CLAUDE.md rule 3).

## Drafting Notes

- Placed after the spikes and before any step 3 code, so the repositories
  and services build on the new layout.
- The worst case: 120 s for cluster health, up to three 300 s waits for the
  model (register, deploy, settle) and a 900 s pull, plus compose's own
  waits.
- Not taken: 0030's "dependency set defined twice" (`CHECKS` and
  `Dependencies`) and its other suggestions; they aren't on the build
  order's list and change `/health`'s code, not its layout.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 6.1, 6.2, 8.3, open questions: build order)
- PRs: `meta/prs/0016-*` to `meta/prs/0021-*`, `meta/prs/0030-health-endpoint-and-api-health-check.md`
- Decisions: `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0031
