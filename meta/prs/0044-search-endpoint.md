---
date: "2026-12-08T15:00:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0044"
pr_title: "Search Endpoint"
status: complete
---

# 0044: Search Endpoint

Branch `ticket/0044-search-endpoint`, stacked on `c14fd1d` (0042, on
`base/after-0041`). Built in lane B of an `/orchestrate` run, in the
worktree `F:\Nevis-lanes\laneB`, closed in lean mode.

## Summary

`GET /search?q=` validates `q`, runs the client query and the document
hybrid query in parallel, merges them with RRF and returns one ranked
`list[SearchResult]` (`[]` when nothing matches). Client items carry the
full `Client`; document items are a `DocumentSummary`, with no `content`.
Either search failing is a `503`, with no partial result.

## Changes

- `app/config.py`, `.env.example`: the seven `SEARCH_*` settings.
- `app/search/queries.py`: `client_query` (4.2's six named clauses,
  `track_scores`) and `document_query` (4.3's `hybrid`, `min_score = (1 +
  cos) / 2`, `_source` without `content` or vectors).
- `app/search/rrf.py`: `merge`, ties to the client, cut at the limit.
- `app/repositories/`: `Clients.search` and `Documents.search`.
- `app/schemas/`: `DocumentSummary`; `SearchResult`, discriminated by
  `type`, and the `q` validator.
- `app/services/search.py`, `app/api/routes/search.py`: the service and the
  route.
- `tests/fakes.py`: `search` on the fakes.
- Design 4.2 (the `infix` clause is a `multi_match`), 4, 5.1, 7.2 and the
  README.

## Plan choices

- **`q` as a cached `TypeAdapter`** built from the settings
  (`query_adapter(max_chars, max_terms)`), applied by the `search_query`
  dependency. A failure is a `RequestValidationError` at `["query", "q"]`,
  so it is the usual `422` problem, with no value in it.
- **`asyncio.gather` with cancel:** a `finally` cancels whichever search
  is still running, and the first failure reaches the handler as the plain
  domain error with its own cause (a `TaskGroup` would wrap it in an
  `ExceptionGroup`).

## Tests

- Written first. The red run stopped at the shared conftest:
  `tests/fakes.py` imports `DocumentSummary`, which didn't exist yet.
- `make check`: 1153 unit and component tests passed, 100% coverage.
- `make test-integration`: 72 passed, including
  `tests/integration/test_search.py` (9) with the brief's examples:
  "utility bill" returns a client and the electricity bill, the client
  first; "NevisWealth", "wealth", "nevisw", "neviswelth", "John Doe" and the
  exact email in another case each return `john.doe@neviswealth.com`;
  "NevisWealth" returns no documents.
- Runs in `meta/validations/2026-12-08-0044-search-endpoint.md`.

## Review

One lean round (`meta/reviews/prs/0044-search-endpoint-review-1.md`):
approved, no blockers. Two minors left open: `_normalise` repeats
`nfc_text`, and `ClientResult` / `DocumentResult` lack `extra="forbid"`.

## Commits on the branch

| Commit | Message |
|---|---|
| `a0e938f` | Add GET /search (ticket 0044) |
| `9626189` | Document GET /search and the 0044 plan |
| `9ad4791` | Add review of ticket 0044 |

The closing commit adds this document and the run log entry, and closes
the ticket and the plan.
