---
date: "2026-12-08"
type: plan
ticket: "0052"
status: approved
---

# 0052: Document Dependencies and Save Errors (lean plan)

One `get_documents` and `get_summarizer`, both in `app/api/dependencies.py`.
The document save goes through `opensearch_errors(write=True)` and checks
`result == "created"`, like `OpenSearchClients.save`
(`app/repositories/clients.py:33-42`). The service tells an unknown
outcome apart in its log line. HTTP answers don't change: every OpenSearch
failure is still `503`.

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Tests first | **Dependencies:** `tests/unit/test_document_dependencies.py` and `tests/component/test_documents.py` import `get_documents` and `get_summarizer` from `app.api.dependencies` (red: `ImportError`). **Repository** (`tests/unit/test_documents_repository.py`): replace the reason/fields cases with: an error answer (400 "Model not ready yet", 429, 500, 503, 409) is `DependencyUnavailable`, not `WriteOutcomeUnknown`, cause kept; a `SerializationError` is `DependencyUnavailable` (today a raw error, so `500`); a `200` without `result: created` is reason `unexpected response`; the no-document-text test stays. **Loopback** (`tests/unit/loopback.py` harness, as in `test_repositories.py`): a timed-out and a dropped save are `WriteOutcomeUnknown`, a refused connection isn't. **Service** (`tests/unit/test_document_service.py`): `WriteOutcomeUnknown` logs `Document save outcome unknown; it may be stored` with both IDs; `DependencyUnavailable` logs `Document not saved`. **Component:** both answer `503`; the fake's reason strings follow | Red `make check`, output kept |
| 2. Code | `app/api/dependencies.py`: add `get_summarizer` (imports `OllamaSummarizer`, `Summarizer`). `app/api/routes/documents.py`: delete both functions, import them. `app/repositories/documents.py`: `save` inside `opensearch_errors(write=True)`, then `if mapping(answer).get("result") != "created": unexpected()`; delete `OPENSEARCH`, `ERROR_TYPE_MAX_CHARS`, `fields`, `type_of` and the `ConnectionTimeout`/`TransportError` imports. `app/services/documents.py`: `except WriteOutcomeUnknown` before `except Exception`, each with its log line. `tests/fakes.py` reason strings if needed | Green `make check`, then `make test-integration` (stack turn) |

Every command, its output and `(exit N)` go in the PR doc (lean mode).

## Not done

- No change to `opensearch_errors`, so a 4xx from the ingest pipeline stays
  `503` (the ticket's open question; option 1 assumed). If the user picks
  option 2, a phase 1b adds tests for `502` on a non-transient 4xx in
  `tests/unit/test_repositories.py` and `opensearch_errors` changes for
  every repository.
- No README or design edits: 0056 (`docs/`) and 0058 (design 3.2, 5.4, 6.2)
  write them.
- The uses-line parsing stays in the repository (review minor, not taken).

## Decisions

- The service, not the repository, flags "may be stored", as
  `app/services/clients.py` does for clients; `WriteOutcomeUnknown` carries
  no reason text.
- The removed `fields` aren't lost: `describe()` in `app/api/errors.py`
  already logs the cause's status and error type on `Dependency error`.
- A dropped connection after sending now reads as "outcome unknown"
  rather than "failed", matching clients (0032, 0039).
