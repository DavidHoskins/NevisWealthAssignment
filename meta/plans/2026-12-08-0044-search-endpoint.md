---
date: "2026-12-08T13:00:00+00:00"
type: plan
skill: create-plan
ticket: "0044"
status: complete
---

# 0044: Search Endpoint Implementation Plan (lean)

## Overview

`GET /search?q=`: validate `q`, run the client query and the document
hybrid query in parallel, merge them with RRF and return
`list[SearchResult]`. Built in lane B, lean mode: tests first, then code
until `make check` passes, then one `make test-integration` run.

## Choices

- **`q` validator, built from settings.** The route sits on a module-level
  router, created before the settings exist, so the limits can't go in the
  route's signature. `query_adapter(max_chars, max_terms)` in
  `app/schemas/search.py` returns a cached `TypeAdapter` (NFKC, control
  characters refused, all-invisible counts as blank, trimmed, 1–max
  characters, at most max words; `hide_input_in_errors`). A dependency,
  `search_query`, takes the raw `q` from the query string and validates it
  with the adapter for the request's settings. A failure is raised as
  `RequestValidationError` with `loc` `["query", "q"]`, so it is the same
  `422` problem as any other parameter error, with no value in it.
- **`asyncio.gather`, with the other search cancelled on failure.** Both
  searches run as tasks under `gather`; a `finally` cancels whichever is
  still running. The first failure reaches the handler as the plain domain
  error, with its own cause (a `TaskGroup` would wrap it in an
  `ExceptionGroup`, and unwrapping it rewrites `__context__`, which the
  handler logs when there is no `__cause__`). The cancel stops the other
  search from running on after the request has failed.

## Changes

- **`app/config.py`, `.env.example`:** the seven `SEARCH_*` settings
  (6.7): positive integers, and the similarity in `[-1, 1]`.
- **`app/search/queries.py`:** `client_query(q, size)` (4.2's six named
  clauses, sorted by `_score` then `id`, `track_scores`) and
  `document_query(q, size, min_similarity)` (4.3's `hybrid`, `min_score =
  (1 + cos) / 2`, `_source` without `content` or vectors).
- **`app/search/rrf.py`:** `merge(clients, documents, k, limit)`.
- **Repositories:** `Clients.search` and `Documents.search` through the
  aliases, with `opensearch_errors(write=False)`; a hit list or `_source`
  of the wrong shape is `unexpected()`. Each writes the ticket's `DEBUG`
  line (count, IDs, scores, and the clients' `matched_queries`; `q` under
  `q`), because only the repository sees the raw hits. A `hits` helper
  goes in `app/repositories/opensearch.py`.
- **Schemas:** `DocumentSummary` in `app/schemas/documents.py`;
  `ClientResult`, `DocumentResult` and `SearchResult` (discriminated by
  `type`) in `app/schemas/search.py`.
- **`app/services/search.py`:** `search(q, clients, documents, settings)`.
- **`app/api/routes/search.py`:** `GET /search`, `200` +
  `list[SearchResult]`, declares `503`; `get_documents` in
  `app/api/dependencies.py`; the router in `BUSINESS_ROUTERS`.
- **Fakes:** `FakeClients.search` and `FakeDocuments.search` return set
  lists or raise.
- **Docs:** design 4.1 (the two choices), 5.1, 7.2; the README gets a
  `## Search` section.

## Tests (written first, run red through `make`)

- Unit: `tests/unit/test_search_queries.py`, `test_rrf.py`,
  `test_search_query.py` (`q`), `test_search_service.py`,
  `test_search_repositories.py`; `test_config.py` (defaults, invalid
  values).
- Component: `tests/component/test_search.py`; `test_app.py`'s route list.
- Integration: `tests/integration/test_search.py`, seeded through the
  repositories on fresh indices, an in-process app with its lifespan.

## Out of scope

As the ticket's drafting notes list: query expansion, the dataset and
calibration, highlights and `score`, `cross_fields`, `social_links`,
`limit` and pagination, `_msearch`. No simplify, no spikes (lean mode).

## Validation

`meta/validations/2026-12-08-0044-search-endpoint.md`: the red run, the
green `make check` and the integration run, each copied from its output
file in the lane's scratchpad (`out44/`).
