---
ticket_id: 0059
title: "Health and Startup Use the Model's Live State"
date: "2026-12-08T23:30:00+00:00"
author: DavidHoskins
type: bug
status: ready
priority: high
parent: "0051"
tags: [health, startup, opensearch, ml-commons]
---

# 0059: Health and Startup Use the Model's Live State

**Type**: Bug
**Status**: Ready
**Priority**: High
**Author**: DavidHoskins

## Summary

Make `/health` and the startup check's embedding model step read whether
the model is loaded on a node, not its stored record, so that after a
restart on existing data the api reads down until ML Commons has redeployed
the model.

## Context

After `make down` and `make up` on existing data, the startup step logs
"is deployed" and `/health` returns `200` while ML Commons is still
redeploying MiniLM. For about 30 s, searches and uploads return `503`
(OpenSearch `400` "model not ready"). Both checks read `model_state` from
the model's stored record (`app/services/health.py:22-24`,
`app/bootstrap/steps/embedding_model.py:47-65`), which still says
`DEPLOYED` from before the stop. Evidence: 0057 review major 1 and the
0057 validation at 21:26:14–21:26:23.

## Requirements

- `/health` reads the model's live state from the ML Commons profile API,
  `GET /_plugins/_ml/profile/models/<id>`, and reports OpenSearch up only
  when a node reports the model `DEPLOYED`.
- The startup step, once the stored record says `DEPLOYED` (found so, or
  after its own deploy), polls the profile API within
  `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` until a node reports the model
  `DEPLOYED`. It doesn't start a deploy of its own for a model stored as
  `DEPLOYED`, so it doesn't race ML Commons' automatic redeploy. On
  timeout, startup stops with the redeploy steps.
- `docs/operations.md` (Health, startup step 3) and the README's restart
  line say `/health` and `make up` now wait for the redeploy.

## Acceptance Criteria

- [ ] Unit and component tests for the health check and the startup step
      cover a model stored as `DEPLOYED` but not loaded, loading, and
      loaded on one of two nodes; they fail before the change.
- [ ] `make check` and `make test-integration` pass.
- [ ] On the test project, after a stop and start on existing data,
      `/health` stays `503` until a search works (timeline recorded).
- [ ] README stays at 250 lines or fewer.

## Open Questions

- None.

## Dependencies

- Blocked by: none
- Blocks: none

## Drafting Notes

- Lane A. Lean `/orchestrate` mode.
- The profile API was chosen over a one-text `_predict`: it is read-only,
  cheap and, checked by hand on 3.10.1, returns `{}` then `DEPLOYING` then
  `DEPLOYED` across a restart.
- The design doc and ADRs are left to 0058.

## References

- Review: `meta/reviews/prs/0057-quick-start-to-a-first-search-review-1.md`, major 1
- Validation: `meta/validations/2026-12-08-0057-quick-start-to-a-first-search.md`, sections 7 and 8
