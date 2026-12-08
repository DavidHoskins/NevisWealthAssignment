---
ticket_id: 0032
title: "OpenSearch Write Path Behaviour"
date: "2026-12-08T00:47:40+00:00"
author: DavidHoskins
type: spike
status: draft
priority: high
parent: "0031"
tags: [opensearch, writes, spike]
---

# 0032: OpenSearch Write Path Behaviour

**Type**: Spike
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Check by hand, with curl and opensearch-py against the dev stack, how
OpenSearch 3.10.1 answers the write flows' requests: a create, a duplicate
create, an email as a document ID, and a document write whose ingest
pipeline fails. The answers fix the repositories' error mapping and the
request timeout before any code depends on them.

## Context

3.1 relies on `client-emails/_create/{email}` failing for a duplicate, and
4.1 on URL encoding keeping an email ID inside its path. 3.2 says a failing
ingest pipeline makes OpenSearch reject the write, so nothing is stored,
and 8.7 says an embedding request fails for a few seconds after a restart.
None of these was checked for the document path; 0018 only checked a
duplicate `client-emails` create. 0035 needs a request timeout that a
20,000-character document's chunking and embedding fit within.

## Requirements

Research questions, on scratch resources (`spike-` names) built from the
real mapping and pipeline files:

1. `_create` with `refresh=wait_for` through an alias: the response, and a
   `term` search straight after it finds the record.
2. A second `_create` with the same ID: status, error type and body.
3. Email IDs: with opensearch-py, do `a/b@x.com`, `a?b@x.com`, `a#b@x.com`,
   `a%2Fb@x.com` and a non-ASCII address each land as exactly that `_id`,
   and does none reach another path? (`EmailStr` accepts `/` in the local
   part; checked while drafting.)
4. With the embedding model undeployed, a `_create` through a scratch
   documents index whose default pipeline is the real ingest pipeline:
   status, error type, and whether anything is stored. The same just after
   an OpenSearch restart, in the window 8.7 describes, if it can be hit.
5. A `_create` of a 20,000-character document (title plus content): the
   number of chunks and the time with `refresh=wait_for`, three runs.
6. opensearch-py 3.2 with `max_retries=0` and a short `timeout`: the
   exception raised for a timeout, a refused connection and a `5xx`, and
   whether `retry_on_timeout` is off by default.

Time-box: half a day.

## Acceptance Criteria

- [ ] Each question has a written answer, with the commands and outputs that
      prove it, under `meta/notes/`.
- [ ] The notes recommend the status each answer maps to (3.1, 3.2, 5.1) and
      a default for `OPENSEARCH_REQUEST_TIMEOUT_SECONDS`.
- [ ] If an answer contradicts the design (3.1, 3.2, 4.1 or 8.7), the
      design records it.
- [ ] What the spike created is deleted at the end; the model is deployed
      again and the dev stack's indices are untouched.

## Open Questions

- None beyond the research questions above.

## Dependencies

- Blocked by: 0024
- Blocks: 0033

## Assumptions

- The dev stack from step 1 is up, with MiniLM deployed.

## Technical Notes

- Undeploy with `POST _plugins/_ml/models/<id>/_undeploy`, and deploy again
  with `_deploy` at the end; the next `make up` would also redeploy it
  (1.2, row 3).
- Scratch names, as in 0012 and 0022: resources under the real names would
  stop the startup check. The auto-create deny list covers only the real
  aliases, so `spike-` names can be created freely.
- opensearch-py URL-encodes path parts in `_make_path`; question 3 checks
  what reaches the cluster.

## Drafting Notes

- A spike, so no tests (CLAUDE.md rule 3 applies to code). 0039 and 0042
  turn the answers into integration tests.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (2.3, 2.4, 3.1, 3.2, 4.1, 5.1, 8.7)
- Notes: `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`
- Decisions: `meta/decisions/ADR-0007-opensearch-single-store.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`
- Parent: 0031
