---
ticket_id: 0017
title: "Ingest and Search Pipelines"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0011"
tags: [bootstrap, opensearch, pipelines, embeddings]
---

# 0017: Ingest and Search Pipelines

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the versioned `documents-ingest` and `documents-hybrid` pipeline files
and startup steps 4 and 5. Each step creates its pipeline with the model ID
filled in, or checks the version and model ID of the one that exists.

## Context

The ingest pipeline chunks and embeds documents (2.4); the search pipeline
sets the default model and combines hybrid scores (2.5). Both are part of the
schema: they're versioned files, not environment variables (6.7). On a
mismatch, startup fails instead of overwriting (1.2). 0012 proved both
definitions by hand.

## Requirements

- `app/bootstrap/resources/pipelines/documents-ingest.v1.json`:
  - `script`: `embedding_source = title + "\n\n" + content`
  - `text_chunking`: `fixed_token_length`, `token_limit: 150`,
    `overlap_rate: 0.2` → `embedding_chunks`
  - `text_embedding`: `embedding_chunks` → `embedding_chunks_vector`
  - `remove`: `embedding_source`
- `app/bootstrap/resources/pipelines/documents-hybrid.v1.json`:
  `neural_query_enricher`, and `normalization-processor` (`min_max`,
  `arithmetic_mean`, weights `[0.3, 0.7]`).
- Each carries version 1, and the model ID from 0016 is filled in at startup.
- Missing → create. Exists at version 1 with the deployed model ID → leave
  untouched. A different version or model ID → startup fails.
- Tests are written first.

## Acceptance Criteria

- [ ] Given an empty cluster, both pipelines are created at version 1 with the
      deployed model ID (integration).
- [ ] A second run doesn't rewrite them; their definitions are the same
      before and after (integration).
- [ ] Given a version or model ID mismatch, startup fails (unit).
- [ ] `_simulate` of `documents-ingest` on a document of about 400 words gives
      several chunks of at most 150 words, 384-dim vectors, and no
      `embedding_source` (integration).

## Open Questions

- None.

## Dependencies

- Blocked by: 0012, 0016, 0022
- Blocks: 0018

## Assumptions

- Search pipelines in 3.10.1 accept a `version` field; if not, the version
  tag goes in `description` (1.2). 0012's notes may already show which.

## Technical Notes

- Start from the pipeline definitions in 0012's notes, which worked by hand;
  only the names, the version tag and the model ID placeholder change.
- The `normalization-processor` weights follow the order of the `hybrid`
  sub-queries: lexical first, semantic second (4.3).

## Drafting Notes

- None.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 2.4, 2.5, 6.7)
- Notes: 0012's notes
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0011
