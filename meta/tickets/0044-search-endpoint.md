---
ticket_id: 0044
title: "Search Endpoint"
date: "2026-12-08T09:30:00+00:00"
author: DavidHoskins
type: task
status: draft
priority: high
parent: "0031"
tags: [fastapi, search, opensearch, hybrid, rrf]
---

# 0044: Search Endpoint

**Type**: Task
**Status**: Draft
**Priority**: High
**Author**: DavidHoskins

## Summary

Add `GET /search?q=`: validate `q`, run the client query and the document
hybrid query in parallel, merge the two lists with reciprocal rank fusion,
and return one ranked array of `SearchResult` items. It is the brief's third
endpoint, and the last one in the cut scope (2026-12-08).

## Context

ADR-0003 sets the strategy: lexical search over the client analyzers (2.1,
4.2), OpenSearch's `hybrid` query for documents (4.3) with radial
`min_score` as the absolute relevance check (4.4, confirmed in 0012 and kept
as 0021's integration test), and RRF to merge (4.5). ADR-0005 and 5.2 set
the response: one array, each item `{type: "client", client}` or
`{type: "document", document}`, documents without `content`. The documents
query goes through the `documents` alias, whose default search pipeline
`documents-hybrid` adds the model ID and combines the scores (2.2, 2.5);
the API never names a pipeline or a model. The repositories (0039, 0042)
own all OpenSearch access (6.2), and their failures are 0037's domain
errors (`503`).

## Requirements

- **`q` validation** (4.1) → `422`: required; NFKC, then trimmed; no
  control characters (`Cc`, `is_control` from `app/schemas/text.py`); not
  blank; at most `SEARCH_QUERY_MAX_CHARS` characters and
  `SEARCH_QUERY_MAX_TERMS` whitespace-separated words. No message holds the
  value.
- **Settings** (6.7), validated, in `.env.example`:
  `SEARCH_QUERY_MAX_CHARS` (256), `SEARCH_QUERY_MAX_TERMS` (10),
  `SEARCH_MAX_CLIENTS` (10), `SEARCH_MAX_DOCUMENTS` (10),
  `SEARCH_MAX_RESULTS` (20), `SEARCH_RRF_K` (60), all positive integers;
  `SEARCH_DOCUMENT_MIN_SIMILARITY` (0.35), a cosine in `[-1, 1]`.
- **`app/search/queries.py`**, pure functions:
  - `client_query(q, size)`: 4.2's `bool.should`, `minimum_should_match:
    1`, the six named clauses with their fields and boosts (`exact_email`
    10, `token` 5, `prefix` 3, `fuzzy` 2 with `fuzziness: AUTO`,
    `prefix_length: 1`, `max_expansions: 20`, `infix` 1, `description` 1
    with `"2<75%"`); `operator: and` where 4.2 says; sorted by `_score`,
    then `id` (2.1).
  - `document_query(q, size, min_similarity)`: 4.3's `hybrid` with the
    lexical `multi_match` (`title^2`, `content`, `"2<75%"`) and the nested
    `neural` on `embedding_chunks_vector.knn` with `min_score` =
    `(1 + cos) / 2`, as in `tests/integration/test_radial_search.py`;
    `_source` limited to `id`, `client_id`, `title`, `summary`,
    `created_at`, so neither `content` nor the vectors are fetched.
  - Only `term`, `match`, `multi_match`, `nested`, `neural` and `hybrid`;
    `q` only ever as a string value (4.1).
- **`app/search/rrf.py`**: `merge(clients, documents, k, limit)`, pure;
  each item scores `1 / (k + rank)` (rank from 1) in its own list; ties go
  to the client; cut to `limit`.
- **Repositories:** `Clients.search(q, size) -> list[Client]` (0039) and
  `Documents.search(q, size, min_similarity) -> list[DocumentSummary]`
  (0042), through the `clients` and `documents` aliases, with 0039's
  `opensearch_errors(write=False)`; an answer that isn't the expected shape
  is `DependencyUnavailable` (0039's `unexpected`). The fakes return set
  lists or raise.
- **Schemas** (5.2): `DocumentSummary` (`Document` without `content`) next
  to `Document`; `SearchResult` in `app/schemas/search.py`, a union
  discriminated by `type`, so OpenAPI shows `oneOf` with a
  `discriminator`.
- **`app/services/search.py`**: both searches in parallel; if either fails,
  the request fails with its domain error and no partial result (ADR-0008);
  then `merge`. One `DEBUG` line per search with counts, hit IDs, scores
  and the clients' `matched_queries` (4.2, 4.6); `q` only under the `q` key
  (6.5).
- **`app/api/routes/search.py`**: `GET /search`, `200` + `list[SearchResult]`
  (`[]` when nothing matches), on the keyed business router; it declares
  `503` (`401` and `422` are added already).
- Design 4, 5.1 and 7.2 and the README describe the endpoint with an
  example request and response.
- Tests are written first and run through `make` before the code.

## Acceptance Criteria

- [ ] The query builders emit 4.2's six named clauses and 4.3's hybrid
      shape, only the allowed query types, `q` only as a value, and 0.35 →
      `min_score` 0.675 (unit).
- [ ] RRF: alternates the two lists, ties to the client, handles one or
      both lists empty, cuts at the limit (unit).
- [ ] `q`: NFKC, trimming, a control character, blank, and each limit at
      its maximum and one over (unit).
- [ ] With the fakes: both searches run concurrently; either one failing
      raises `DependencyUnavailable` and returns nothing (unit).
- [ ] `GET /search` returns `200` with merged items, client items with
      every `Client` key and document items with no `content`; `[]` for no
      matches; `401` without a key; `422` for a missing, blank or too long
      `q`; `503` from a failing fake; every error problem+json with no `q`
      in the body (component).
- [ ] `/openapi.json` shows `GET /search` with the `ApiKey` scheme, its
      error responses and `SearchResult`'s `oneOf` + `discriminator`, and
      the 0036 allowlist test still passes (component).
- [ ] On `nevis-test`, with clients and documents seeded through the
      repositories (each document with a fixed summary), an in-process app
      with its lifespan (integration):
  - "utility bill" returns a client (its description mentions a utility
    bill) and the electricity bill document: both kinds in one response,
    the client first;
  - "NevisWealth", "wealth", "nevisw", "neviswelth", "John Doe" and the
    exact email in another case each return `john.doe@neviswealth.com`
    (7.3);
  - "NevisWealth" returns no documents (the relevance check);
  - document items have no `content`.
- [ ] `make check` and `make test-integration` pass.

## Open Questions

- None.

## Dependencies

- Blocked by: 0039, 0042
- Blocks: the README pass

## Assumptions

- `SEARCH_DOCUMENT_MIN_SIMILARITY` stays at 0.35, uncalibrated: the
  evaluation set and calibration (step 5) are future work.
- No mapping or pipeline changes, so no `make clean`.

## Technical Notes

- `q`'s limits come from settings, so the validator is built from them,
  as 0042's `document_create_model` is; the plan picks how.
- `asyncio.gather` doesn't cancel the other search when one fails; a
  `TaskGroup` does but raises an `ExceptionGroup`. The plan picks one so
  the handler still sees the plain domain error.
- `hybrid` must be the top-level query (it can't sit inside a `bool`),
  and it runs through the alias's default pipeline, as 0021's test shows;
  with `search_pipeline=_none` it fails (`model_id must be provided`,
  0012).
- Documents carry no tie-break sort: the normalised hybrid score is the
  order.
- A client hit whose `_source` doesn't validate as `Client` is
  `DependencyUnavailable`, not a `500`.
- "address proof" → the utility bill isn't tested: it isn't met (0022,
  8.7).

## Drafting Notes

- Written for the lean `/orchestrate` mode after the scope cut of
  2026-12-08: step 4 shrinks to this one ticket, counted in step 3.
- Left out, as optional or later in the design:
  - query expansion (0023) and the "address proof" example;
  - the dataset, `make seed`, `make test-eval` and threshold calibration
    (step 5);
  - highlights and a `score` field (ADR-0005: not added);
  - `cross_fields` client matching and searching `social_links` (future
    work, 2.1, 4.2);
  - a `limit` parameter, pagination and type filters (5.1);
  - `_msearch` (4.1: unverified with `hybrid`).
- One ticket for queries, merge, repositories and route: each part is
  small and pure or thin, and the integration test needs all of them.

## References

- Research: `meta/research/2026-12-01-search-api-architecture.md` (2.1, 2.2, 2.5, 4.1–4.6, 5.1, 5.2, 5.4, 6.1, 6.2, 6.5, 6.7, 7.1–7.3)
- Decisions: `meta/decisions/ADR-0003-hybrid-search-strategy.md`,
  `meta/decisions/ADR-0005-unified-search-response.md`,
  `meta/decisions/ADR-0008-fail-fast-no-silent-fallbacks.md`,
  `meta/decisions/ADR-0009-security-api-keys-and-opensearch-security.md`
- Notes: `meta/notes/2026-12-06-0012-radial-search-inside-hybrid-open-question-1.md`,
  `meta/notes/2026-12-06-0022-brief-address-proof-example.md`
- Tests: `tests/integration/test_radial_search.py` (0021)
- Parent: 0031
