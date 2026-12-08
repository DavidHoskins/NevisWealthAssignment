---
date: "2026-12-08T14:00:00+00:00"
type: plan
skill: create-plan
ticket: "0043"
status: approved
---

# 0043: Create Document Endpoint Implementation Plan (lean)

## Overview

`POST /clients/{client_id}/documents`: check the client ID, check the
client exists, summarise, save, answer `201` with the `Document`. Built in
lane A, lean mode: tests first, then `make check` and
`make test-integration`. Lane B builds search at the same time, so the code
lives in new modules and shared files change by a line or two.

## Service: `app/services/documents.py`

Following 0040, a function rather than a class:
`create_document(client_id, data, clients, summarizer, documents) -> Document`.

1. `client_id` must be a canonical UUID (`str(UUID(client_id)) ==
   client_id`, so lowercase with hyphens, as `POST /clients` makes them).
   Otherwise `NotFound("Client not found")`, before any OpenSearch call
   (design 5.5).
2. `clients.exists(client_id)`; `False` → the same `NotFound`. Its errors
   propagate (`503`).
3. `summarizer.summarise(title, content)`. Any error propagates unchanged
   (`502`/`503`/`504` by 0041's types); nothing is saved.
4. Build the `Document` with `id = str(uuid4())`, `created_at =
   datetime.now(UTC)` (taken after the summary, when it is stored) and the
   summary, then `documents.save(document)`. On failure, log `Document not
   saved` at `ERROR` with the client and document IDs (a timed-out save may
   still be stored, so the ID finds it) and re-raise (`503`).
5. Log `Document created` at `INFO`; return the document.

Logs: IDs under `context` (`client_id`, `document_id`), timings as
`summary_seconds` and `save_seconds` (3 decimals). Never the title,
content or summary, in the message or the fields (6.5).

## Route: `app/api/routes/documents.py`

- `build_router(settings) -> APIRouter`, tag `documents`. The body type is
  `document_create_model(settings.document_content_max_chars)`, so the
  router is built per app and the OpenAPI schema shows the real
  `maxLength`. The handler is declared with the base `DocumentCreate` and
  its `data` annotation is replaced with the built model before
  `add_api_route`, which keeps mypy strict happy without ignores.
- `POST /clients/{client_id}/documents`, `201`, `response_model=Document`,
  declaring `404`, `502`, `503` and `504` as `Problem`. The path parameter
  is `client_id` (`id` shadows a builtin); the URL is the same.
- Dependencies, in the same module to stay clear of lane B:
  `get_summarizer` (`OllamaSummarizer` on the startup context's Ollama
  client and settings) and `get_documents` (`OpenSearchDocuments`);
  `get_clients` is reused.
- No `Location` header (5.7).

## `app/main.py`

`BUSINESS_ROUTERS` may hold an `APIRouter` or a `Settings -> APIRouter`
factory; `create_app` calls a factory with its settings. The entry is
`documents.build_router`. Existing `routers=(router,)` tests are unchanged.

## Error mapping

Existing handlers only (0037): `NotFound` → `404`, `DependencyFailed` →
`502`, `DependencyUnavailable` → `503`, `DependencyTimeout` → `504`.
OpenSearch's `400`/`429`/`500` on save are already `DependencyUnavailable`
in the repository (0042).

## Tests (written first, run red through `make`)

- Unit `tests/unit/test_document_service.py` (fakes): success summarises
  the title and content, saves and returns a document with a UUID4 ID, the
  client ID, a UTC `created_at` and the summary; non-canonical IDs (`abc`,
  empty, uppercase, no hyphens, braces) raise `NotFound` without `exists`
  or a summary; an unknown client raises `NotFound` with no summary; an
  `exists` error propagates; a summary error is re-raised and nothing is
  saved; a save error is re-raised as `503` with one `ERROR` holding the
  IDs; the `INFO` line holds IDs and timings; no record holds the title,
  content or summary.
- Component `tests/component/test_documents.py` (fakes through
  `dependency_overrides`): `201` with every `Document` key; `404` for a
  non-UUID and an unknown ID; `422` for a blank title and for content over
  a cap set on the app (proving the per-app schema); `502`/`503`/`504` from
  the summariser and `503` from the save, nothing saved; every error body is
  problem+json without the title, content or summary; logs hold none of
  them; OpenAPI shows the route, its responses and `maxLength`.
  `test_app.py`'s path set gains the route.
- Unit `tests/unit/test_dependencies.py`: the two new dependencies use the
  startup context.
- Integration `tests/integration/test_documents.py` (in-process app,
  lifespan entered, real Ollama): create a client, upload one short
  document → `201`, non-empty `summary`, found at once by a `term` search
  on `client_id`. Then swap the startup context's Ollama client for one at
  `http://127.0.0.1:9` (refused) → `503`, and nothing stored for that
  client.

## Documentation

README "Documents" section with a `curl` example and response, the time an
upload takes (3.3), the error statuses, dense content as `502`, the
possible duplicate after a timed-out save, and prompt injection as a known
limit. Design 3.2 and 5.1 name the path parameter if needed.

## Not done (lean)

No simplify pass; no `make up` + `curl` check on the shared dev stack.
