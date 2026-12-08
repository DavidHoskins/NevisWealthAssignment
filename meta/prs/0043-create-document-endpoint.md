---
date: "2026-12-08T23:59:00+00:00"
type: pr-description
skill: describe-pr
pr_number: "0043"
pr_title: "Create Document Endpoint"
status: complete
---

# 0043: Create Document Endpoint

Branch `ticket/0043-create-document-endpoint`, based on `base/after-0041`.
Built in lane A of an `/orchestrate` run, in the worktree
`F:\Nevis-lanes\laneA`, in lean mode.

## Summary

- **`POST /clients/{client_id}/documents`**: check the client ID, check the
  client exists, summarise with Ollama, save, answer `201` with the
  `Document` and its `summary`. No `Location` header (5.7).
- A non-canonical or unknown client ID is `404`; a non-canonical one makes
  no OpenSearch call.
- A summary failure (`502`/`503`/`504`) saves nothing; a save failure is
  `503`.
- The route is in `BUSINESS_ROUTERS`, behind the API key, and declares
  `404`, `502`, `503` and `504` in OpenAPI.

## Changes

- `app/services/documents.py` (new): `create_document`.
- `app/api/routes/documents.py` (new): `build_router(settings)` and the
  `get_summarizer` and `get_documents` dependencies.
- `app/main.py`: `BUSINESS_ROUTERS` takes a router or a
  `Settings -> APIRouter` factory (`RouterSource`).
- `README.md`: a "Documents" section with an example, upload times, the
  error statuses and the known limits.
- Design 3.2 (as built in 0043) and 3.3 (queue time counts against the
  timeout).
- Tests: `tests/unit/test_document_service.py`,
  `tests/unit/test_document_dependencies.py`,
  `tests/component/test_documents.py`, `tests/integration/test_documents.py`;
  `tests/component/test_app.py` expects the new path.

## Decisions

- **A service function**, `create_document(client_id, data, clients,
  summarizer, documents)`, as 0040 did, not a class.
- **Strict lowercase UUID:** `str(UUID(v)) == v`, so uppercase, no hyphens,
  braces and `urn:` are `404` before any OpenSearch call.
- **Body model per app:** the body type is
  `document_create_model(DOCUMENT_CONTENT_MAX_CHARS)`, so OpenAPI shows the
  real `maxLength`. The handler is a closure declared with `DocumentCreate`,
  and its `data` annotation is swapped for the built model before
  `add_api_route` (mypy strict, no ignores).
- **`{client_id}` path parameter**, not `{id}` (a builtin); the URL is the
  same.
- **Dependencies local to the route module**, to stay clear of lane B's
  work; `get_clients` is reused.
- **Log lines:** `Document created` (`INFO`) and `Document not saved`
  (`ERROR`, so a timed-out save can be found by ID), with `client_id` and
  `document_id` under `context` and `summary_seconds` and `save_seconds`;
  never the title, content or summary.

## Tests

- Written first and run red through `make` (import errors on
  `app.services.documents` and `app.api.routes.documents`).
- `make check`: unit and component 1069 passed, 100% coverage.
- `make test-integration`: 67 passed, including an upload with a real
  summary found at once by a search, and a `503` with nothing stored when
  Ollama is unreachable.
- See `meta/validations/2026-12-08-0043-create-document-endpoint.md`.

## Review

One lean round (`…-review-1.md`): approved, no blockers. The 3 minors are
left as comments:

1. The `make up` + `curl` + `make logs` check wasn't run.
2. The annotation swap relies on FastAPI reading `__annotations__` when the
   route is added; check again on Python 3.14's lazy annotations.
3. `except Exception` also logs `Document not saved` for an unexpected bug
   (a `500`); harmless.

## Not done

- The live `make up` + `curl` + `make logs` check: the dev stack is shared
  between lanes. The orchestrator runs it in the final pass, after the
  merge.
- Example request and response in design 7.2: the README carries them.

## Commits on the branch

| Commit | Message |
|---|---|
| `6fad8a0` | Add POST /clients/{client_id}/documents (ticket 0043) |
| `a62afcf` | Document POST /clients/{client_id}/documents and the 0043 plan |
| `5f4daa6` | Add review of ticket 0043 |

The closing commit adds this document and the run log entry, and closes the
ticket and the plan.
