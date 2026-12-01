---
adr_id: ADR-0002
date: "2026-12-01T12:18:10+00:00"
author: DavidHoskins
status: superseded
superseded_by: ADR-0007
tags: [storage, database, search]
---

# ADR-0002: PostgreSQL with pgvector and pg_trgm as the Single Data Store

**Date**: 2026-12-01
**Status**: Superseded by ADR-0007 (OpenSearch as the single store; search capability was judged the core of the assignment)
**Author**: DavidHoskins

## Context

The service stores clients and documents. It needs two kinds of search:
substring/fuzzy matching over client fields (ADR-0003) and similarity search
over document embeddings (ADR-0003, ADR-0004). The deliverables include a
`docker-compose` setup for reproducibility. Reviewers will judge the solution
on correctness, clarity and simplicity.

## Decision Drivers

- Both lexical and vector search in one place
- Few moving parts in docker-compose
- Data survives restarts, and documents keep their link to a client
- A familiar, production-credible technology

## Considered Options

1. **PostgreSQL + pgvector + pg_trgm** — relational storage, trigram indexes for fuzzy text and vector indexes for similarity, all in one container
2. **PostgreSQL + a dedicated vector DB (Qdrant/Weaviate)** — specialised vector search, but two stores to keep in sync
3. **Elasticsearch/OpenSearch as the only store** — better text relevance (BM25, analyzers, typo tolerance) and built-in hybrid keyword + kNN search; client→document relationships and email uniqueness enforced in application code; heavier to run (1–2 GB of memory next to Ollama)
4. **In-memory store (dicts + numpy/FAISS)** — simplest, but loses data on restart and isn't credible as a design

## Decision

We will use PostgreSQL (the `pgvector/pgvector` image) with the `vector` and
`pg_trgm` extensions. Clients and documents live in relational tables with a
foreign key. Document embeddings live in a `vector` column next to the
document, indexed with HNSW for cosine distance. Client text fields get GIN
trigram indexes.

### Why not Elasticsearch

Elasticsearch was a serious contender. Its text search is stronger, and it
supports hybrid search natively. With create-and-search endpoints only, the
missing relational guarantees could be worked around: check that the client
exists before writing, and enforce email uniqueness with an email-keyed index
written with `op_type=create`. We chose Postgres because:

- **The client→document relationship is core to the domain.** Documents
  belong to clients. A foreign key enforces that in the database, and it keeps
  holding as the API grows (deletes, ownership changes, advisor scoping),
  without logic in the application.
- **Simplicity at this scale.** One lighter container covers both search
  types. Elasticsearch's relevance advantages don't outweigh the extra
  operational weight for this data volume.

### Production evolution

In production we would split responsibilities: **Postgres stays the system of
record**, and **Elasticsearch (or OpenSearch) becomes a dedicated search
index**, fed from Postgres. The feed could be an outbox table or change data
capture, plus a reindex job. That gives relational integrity *and*
search-engine relevance, scaling and analyzers, at the cost of
eventual consistency between the two stores. The service layer keeps search
behind a `SearchBackend` interface so this split doesn't affect the API.

## Consequences

### Positive

- One store and one container: writes are transactional and there's no sync problem
- Foreign keys and uniqueness (for example on email) are enforced by the database
- Easy to explain and run locally

### Negative

- pgvector can't match a dedicated vector DB at very large scale (not a concern here)
- Schema migrations are needed (Alembic or a simple init script)

### Neutral

- The embedding dimension is fixed in the schema by the chosen model (ADR-0004); changing models means re-embedding

## References

- `meta/decisions/ADR-0003-hybrid-search-strategy.md` — Search strategy that uses these indexes
- `meta/decisions/ADR-0004-local-embedding-model.md` — Determines the vector dimension
