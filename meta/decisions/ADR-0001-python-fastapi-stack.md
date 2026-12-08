---
adr_id: ADR-0001
date: "2026-12-01T12:18:10+00:00"
author: DavidHoskins
status: accepted
tags: [stack, language, framework]
---

# ADR-0001: Python with FastAPI as the Service Stack

**Date**: 2026-12-01
**Status**: Accepted
**Author**: DavidHoskins

## Context

The assignment allows Java/Kotlin or Python. The service has to expose a small
REST API (create client, create document, search) and document it with Swagger
or Markdown. The core of the work is search: text matching, embeddings and
summarisation. Mature libraries for all of these (sentence-transformers,
Hugging Face, Ollama clients) are Python-first. The expected effort is
10–14 hours.

## Decision Drivers

- The ML/NLP libraries the search features need
- Swagger/OpenAPI documentation with little extra work
- Request validation (required fields, email format) with clear error codes
- Delivering in 10–14 hours

## Considered Options

1. **Python + FastAPI** — async web framework that generates OpenAPI from Pydantic models
2. **Python + Flask/Django REST** — mature, but OpenAPI and validation need add-ons
3. **Kotlin + Spring Boot** — strongly typed and production-grade, but embedding and summarisation would need separate services or JVM ports

## Decision

We will build the service in Python with FastAPI. Pydantic models define
request and response schemas. FastAPI serves an OpenAPI 3.1 document and
Swagger UI at `/docs`, which covers the API documentation deliverable.

## Consequences

### Positive

- Swagger UI and the OpenAPI spec are generated from code, so the docs match the implementation
- Pydantic validates input and gives `422` errors for malformed requests out of the box
- Embedding and summarisation libraries run in the same process, with no extra services

### Negative

- ML dependencies (PyTorch) make the Docker image large
- Without strict typing discipline there are fewer type guarantees than in Kotlin

### Neutral

- FastAPI returns `422` for validation errors rather than `400`; the README should say so

### Later changes

- Embeddings run in OpenSearch ML Commons (ADR-0004) and summaries in Ollama
  (ADR-0006), so no ML libraries or PyTorch are in the API process or image.
- Malformed JSON returns `400` and a non-JSON or missing `Content-Type`
  returns `415`, not FastAPI's `422` (architecture design, section 5.3).

## References

- `Nevis - Assignment.txt` — Assignment brief
