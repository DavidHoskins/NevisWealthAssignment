---
adr_id: ADR-0005
date: "2026-12-01T12:18:10+00:00"
author: DavidHoskins
status: accepted
tags: [api, search, response-model]
---

# ADR-0005: Unified, Typed Search Results with Summaries Instead of Content

**Date**: 2026-12-01
**Status**: Accepted
**Author**: DavidHoskins

## Context

The spec defines `GET /search?q=` as returning `array of object` and leaves
the item shape open. Search covers both clients and documents. Document
`content` can be large, so returning it for every hit makes responses heavy.
The brief has an optional "quick summary of document content" and says
response models may be extended where needed. The project's principle is to
stick to the brief's API structure and add only what's absolutely required.

## Decision Drivers

- One endpoint has to return both clients and documents
- Responses should be small and quick to scan
- Clients of the API need to tell result types apart
- Add as little as possible to the brief's API

## Considered Options

1. **Mixed ranked list with a `type` field** — one array, each item `{type, client|document}`
2. **Grouped object** — `{clients: [...], documents: [...]}`; simpler, but doesn't match the spec's `array` and loses the overall ranking
3. **Documents only, with full content** — doesn't cover client search, and responses are heavy

## Decision

We will return a single array, ordered by relevance. Each item is a union
selected by `type`:

- `{"type": "client", "client": Client}`: the full Client model
- `{"type": "document", "document": DocumentSummary}`: the Document model
  **without `content`**, with `summary`

The order of the list is the ranking (reciprocal rank fusion, ADR-0003).
Other choices:

- **No `score` field:** it isn't in the brief, and it's easy to add later.
  Scores are logged at DEBUG.
- **`summary` is added to the Document model** (also returned by
  `POST /clients/{id}/documents`). That's the one extension to the brief's
  models.
- **Not added:** `GET /clients/{id}`, `GET /documents/{id}`, a `limit`
  parameter, pagination, filters by result type, match highlighting. Result
  counts are environment variables.

## Consequences

### Positive

- Matches the spec's `array` response and keeps one overall ranking
- Small responses; summaries make results readable without the full text
- Each item says what it is; Swagger documents the union with `oneOf` and a discriminator

### Negative

- After creation, a document's full `content` can't be read through the API (`GET /documents/{id}` is future work)
- No way to choose the number of results or page through them

### Neutral

- An empty result is `200 []`; a missing or blank `q` is `422`

## References

- `meta/decisions/ADR-0003-hybrid-search-strategy.md` — Ranking and merge
- `meta/decisions/ADR-0006-local-llm-summaries-at-ingest.md` — Where summaries come from
- `meta/research/2026-12-01-search-api-architecture.md` — API contract (section 5)
