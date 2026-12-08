---
adr_id: ADR-0007
date: "2026-12-01T12:18:10+00:00"
author: DavidHoskins
status: accepted
supersedes: ADR-0002
tags: [storage, search, opensearch]
---

# ADR-0007: OpenSearch as the Single Data Store and Search Engine

**Date**: 2026-12-01
**Status**: Accepted
**Author**: DavidHoskins

## Context

ADR-0002 chose Postgres with pgvector and pg_trgm, mainly to keep the
client→document relationship enforced by the database. On review, **search is
the core of this assignment**. A WealthTech platform where "advisors search
across clients and documents quickly and intelligently" is a search-engine
problem. Postgres gives only basic text search: no BM25 relevance, no
analyzers per field, no built-in hybrid ranking. That would limit exactly
the capability being assessed.

The API only creates and searches records: there are no update or delete
endpoints. The relational guarantees Postgres provides (foreign keys, unique
constraints, transactions across several records) can therefore be covered in
application code at little cost.

Elasticsearch is free to self-host on its Basic tier. Its built-in hybrid
rankers (RRF and the `linear` retriever) and in-cluster model inference are
paid, so on Basic, embedding and score combination would have to be written
in application code. OpenSearch (Apache-2.0) provides all of these for free:

- ML Commons model hosting
- ingest pipelines with `text_chunking` / `text_embedding`
- the `neural` query
- the `hybrid` query with score normalisation in a search pipeline

The author uses OpenSearch day to day.

## Decision Drivers

- Search quality is the main thing being assessed
- **Use the search engine for its intended purpose**: relevance, embedding and hybrid ranking in the engine, not reimplemented in the API
- The client→document relationship and email uniqueness still need to be enforced
- Free to run; a docker-compose setup that's easy to reproduce
- Familiarity within a 10–14 hour budget

## Considered Options

1. **Postgres + pgvector + pg_trgm** (ADR-0002) — relational integrity, but basic text relevance and no built-in hybrid ranking
2. **Postgres (system of record) + OpenSearch (search index)** — the best of both, but two stores to keep in sync and recover
3. **Elasticsearch (Basic) as the only store** — strong text search and kNN, but embedding and hybrid ranking must be done in application code unless a paid licence is used
4. **OpenSearch as the only store** — full search, embedding and hybrid capability in the engine, for free

## Decision

We will use **OpenSearch 3.x (single node) as the only data store and search
engine**, with the k-NN, neural-search and ML Commons plugins (included in the
standard distribution). The **security plugin is disabled locally** (for
development speed) and **enabled for deployment** with our own TLS
certificates and a least-privilege app user (architecture design, section
8.5).

**Indices** (mappings are `dynamic: strict`, so a field that isn't in the
mapping is rejected instead of being added automatically; created by an
init step that's safe to re-run):

- `clients`: client records, with fields analysed for name, email and
  description search (ADR-0003)
- `documents`: document records, including `client_id` (keyword), title,
  content, summary, and the nested chunk embeddings produced by the ingest
  pipeline (ADR-0003, ADR-0004, ADR-0006)
- `client-emails`: an index used only to enforce email uniqueness, with the
  lowercased email as the record `_id`

**Integrity in application code:**

- **Client→document:** `POST /clients/{id}/documents` first does
  `GET clients/_doc/{id}`, which sees new writes immediately, and returns `404`
  if the client is missing. Without a delete endpoint, documents can't end up
  pointing at a missing client.
- **Unique email:** save to `client-emails/_create/{email}` first. A conflict
  becomes `409`. If saving the client then fails, delete the `client-emails`
  entry again (compensating action).
- **Read-after-write:** writes use `refresh=wait_for`, so a newly created
  record appears in search as soon as the `201` is returned.

## Consequences

### Positive

- Full search capability in the engine: BM25, analyzers per field, fuzziness, k-NN, neural query, hybrid query with score normalisation
- The API stays thin: plain text in, ranked results out; no PyTorch in the API image
- One store, so nothing to keep in sync
- Records keep their original `_source`, so indices can be rebuilt with `_reindex` when mappings or the embedding model change
- No licence cost

### Negative

- Relationship and uniqueness rules live in application code. They're simple now, but each new endpoint (delete, update, move a document) must keep them in mind
- No transactions across several records, so the two-step email check needs a compensating action
- Heavier to run: the single node holds the data and runs model inference (about 2 GB+ heap), next to Ollama
- More setup at startup: model registration and deployment, and pipeline creation (ADR-0004)
- `refresh=wait_for` makes writes slower; fine at this scale

### Neutral

- **Production evolution:** as relational needs grow (deletes, ownership changes, advisor scoping, audit), add Postgres as the system of record and feed OpenSearch from it via an outbox table or change data capture, plus a reindex job. Separate ML nodes would host the models. Data access sits behind repository interfaces so the API doesn't change
- Backups would use OpenSearch snapshots; out of scope here

## Implementation Notes

- **2026-12-08:** the `client-emails` record `_id` (and the `{email}` in
  `client-emails/_create/{email}`) is not the lowercased email but
  `email_key`: `email-validator`'s normalised address, then NFKC,
  `casefold()` and NFKC again, so case, Unicode and IDNA variants of one
  address share a key. The client keeps the email as sent. Details in the
  architecture design, section 3.1.
- **2026-12-08:** the security plugin is disabled locally as decided; the
  deployment configuration with it enabled is planned, not built
  (ADR-0009's note, design 8.5).

## References

- `meta/decisions/ADR-0002-postgres-pgvector-storage.md` — Superseded decision
- `meta/decisions/ADR-0003-hybrid-search-strategy.md` — How the indices are queried
- `meta/decisions/ADR-0004-local-embedding-model.md` — Where embeddings are produced
- https://discuss.elastic.co/t/use-of-retrievers-in-the-search-api/379145 — Elasticsearch RRF and linear retrievers are Enterprise-licensed
