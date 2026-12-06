---
ticket_id: 0018
title: "Index Bootstrap with Aliases: Documents and Client Emails"
date: "2026-12-06T17:07:55+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0011"
tags: [bootstrap, opensearch, mappings]
---

# 0018: Index Bootstrap with Aliases: Documents and Client Emails

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add the versioned mappings for `documents-v1` and `client-emails-v1`, and
startup step 6. The step creates each index from its mapping and then its
alias, or checks that the alias points at the expected index and
`_meta.schema_version` matches.

## Context

The API reads and writes only through the aliases, so a later reindex is just
an alias swap (2.0, 2.2). `client-emails` enforces email uniqueness with
`op_type=create` (2.3, ADR-0007). 0012 proved the documents mapping by hand.

## Requirements

- Common settings (2.0): 1 shard, 0 replicas, `dynamic: strict`,
  `_meta.schema_version: 1`.
- `documents-v1` (2.2): `index.knn: true`; `index.default_pipeline:
  documents-ingest`; `index.search.default_pipeline: documents-hybrid`; the
  2.2 fields, including the nested `knn_vector` (384 dimensions, HNSW,
  `lucene`, `cosinesimil`).
- `client-emails-v1` (2.3): `client_id` (`keyword`) only.
- Missing → create the index, then the alias. Exists → check the alias target
  and `schema_version`; a mismatch makes startup fail. An "already exists"
  response from a racing start → re-read and check.
- The step is generic, so 0019 adds `clients` as a mapping file only.
- Tests are written first.

## Acceptance Criteria

- [ ] Given an empty cluster, both indices and aliases are created and the
      cluster is `green` (integration).
- [ ] A second run creates nothing; index UUIDs are unchanged (integration).
- [ ] Given an alias pointing elsewhere, or a different `schema_version`,
      startup fails (unit).
- [ ] A document saved through the `documents` alias gets `embedding_chunks`
      and `embedding_chunks_vector`; a field outside the mapping is rejected
      (integration).
- [ ] A second `_create` with the same `client-emails` ID gets a conflict
      (integration).

## Open Questions

- None.

## Dependencies

- Blocked by: 0017, 0022
- Blocks: 0019, 0021

## Assumptions

- During development, a mapping change means `make clean`; there are no
  migrations (1.2).

## Technical Notes

- Start from the documents mapping in 0012's notes, which worked by hand.
- The `lucene` engine choice and the later move to `faiss` are in 2.2.
- 0021 adds the lasting radial search test on these resources.

## Drafting Notes

- `clients` is a separate ticket (0019) because its analyzers are the bulk of
  the mapping work and have their own tests.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (1.2, 2.0, 2.2, 2.3)
- Notes: 0012's notes
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0004-local-embedding-model.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0011
