---
ticket_id: 0016
title: "Cluster Settings and Embedding Model"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0011"
tags: [bootstrap, opensearch, ml-commons, embeddings, security]
---

# 0016: Cluster Settings and Embedding Model

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add startup steps 2 and 3: set the cluster setting
`only_run_on_ml_node=false` if it's missing, and find, register and deploy MiniLM, polling ML Commons tasks
with a timeout.

## Context

A single node needs `plugins.ml_commons.only_run_on_ml_node=false` before ML
tasks run on it (1.2, row 2). The model is hosted in ML
Commons (ADR-0004). 0009 showed that `all-MiniLM-L6-v2` `1.0.2`
(`TORCH_SCRIPT`) registers in about 20 s and deploys in about 18 s.

## Requirements

- Step 2: the setting in 1.2 row 2 is set if it's missing, and left alone if
  it's already at the expected value.
- Step 3, looking the model up by `EMBEDDING_MODEL_NAME`:
  - `DEPLOYED` → use it
  - registered but not deployed → deploy it
  - missing → register it (name, `EMBEDDING_MODEL_VERSION`, `TORCH_SCRIPT`),
    then deploy it
  - poll each task until `COMPLETED`; `FAILED`, or no result within
    `EMBEDDING_MODEL_DEPLOY_TIMEOUT_SECONDS` → startup fails
- The model ID is kept for later steps and never appears in the API.
- Tests are written first.

## Acceptance Criteria

- [ ] Given an empty cluster, the setting is set and the model registered
      and deployed (integration).
- [ ] Given a deployed model, a second run registers and deploys nothing; the
      model ID and model count are unchanged (integration).
- [ ] Given a registered but undeployed model, it's deployed, not registered
      again (unit).
- [ ] Given a `FAILED` task or a timeout, startup fails with a clear error
      (unit).
- [ ] Given the setting already at its expected value, it isn't written again
      (unit).
- [ ] `make up` reuses the model 0009 left in the dev stack.
- [ ] Design 1.2, row 3 states how the configured pretrained version is
      confirmed, and the note that the plan decides it is removed.

## Open Questions

- How does the check confirm that a model it finds is the configured
  pretrained version? ML Commons' `model_version` is its own counter (`1`),
  not `1.0.2` (0009 note).
- Two models with the configured name (after a concurrent start, 1.2): fail,
  or use the deployed one?

## Dependencies

- Blocked by: 0013, 0015, 0022
- Blocks: 0017, 0021

## Assumptions

- The pretrained model can be downloaded from the `opensearch` container.

## Technical Notes

- The 0009 note's register, deploy and `wait_task` commands are the
  reference.
- Step 2 sets only the ML Commons setting (0013, 4.1).
- The `nevis_app` role (8.5) will need permission for this setting in
  deployment.

## Drafting Notes

- None.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 4.1, 6.7, 8.1, 8.5)
- Notes: `meta/notes/2026-12-06-0009-first-make-up-checks.md`, and 0013's notes
- Decisions: `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0011
