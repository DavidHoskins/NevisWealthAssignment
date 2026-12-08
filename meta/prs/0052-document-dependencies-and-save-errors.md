---
date: "2026-12-08"
type: pr
ticket: "0052"
branch: ticket/0052-document-dependencies-and-save-errors
---

# 0052: Document Dependencies and Save Errors

## Summary

The document dependencies now have one definition each, in
`app/api/dependencies.py`, so overriding them in tests takes effect. The
document save now handles errors the same way the client save does. A
timed-out write, or one whose connection dropped after it was sent, is
`WriteOutcomeUnknown`, and the service logs it as "may be stored". An error
answer, a refused connection, any other `OpenSearchException`, and a `2xx`
answer without `result: created` are `DependencyUnavailable`. Every one of
these is still answered `503`; that was the user's choice (ticket option 1).

## Changes

- **Dependencies** (`app/api/dependencies.py`, `app/api/routes/documents.py`).
  - What: `get_summarizer` moved into `dependencies.py`, and the route's
    duplicate `get_documents` was deleted. The route now imports both.
  - Why: FastAPI overrides a dependency by the function's identity. The
    document and search component tests were overriding different
    functions, and design 6.2 puts the providers in `dependencies.py`.
  - Effect: one override now covers `POST /clients/{client_id}/documents`
    and search. Production behaviour is unchanged.
- **Save errors** (`app/repositories/documents.py`).
  - What: `save` now runs inside `opensearch_errors(write=True)` and calls
    `unexpected()` unless the answer's `result` is `created`. The
    repository's own `ConnectionTimeout`/`TransportError` handlers are
    gone, along with `OPENSEARCH`, `ERROR_TYPE_MAX_CHARS`, `fields` and
    `type_of`.
  - Why:
    - A timed-out write was reported as a plain failure.
    - A dropped connection was reported as a definite failure.
    - The answer was never checked.
    - A `SerializationError` escaped as a `500`.
  - Effect: the documents, clients and emails repositories now share one
    error mapping. The `Dependency error` log line still gives the cause's
    status and error type, through `describe()` in `app/api/errors.py`.
- **Service log line** (`app/services/documents.py`).
  - What: on `WriteOutcomeUnknown`, the service logs `Document save outcome
    unknown; it may be stored` at `ERROR`, with the client and document
    IDs. Any other failure is still logged as `Document not saved`.
  - Why: operators can tell a possibly stored document apart from one that
    was not stored. This matches `app/services/clients.py`.
  - Effect: the HTTP answer is unchanged. The README and design text for
    the new line come in 0056 and 0058.
- **Tests** (`tests/unit/test_document_dependencies.py`,
  `tests/unit/test_documents_repository.py`,
  `tests/unit/test_document_service.py`, `tests/component/test_documents.py`,
  `tests/fakes.py`, `tests/integration/test_documents_repository.py`).
  - What: the tests now override the providers in `app.api.dependencies`.
    The repository tests cover the error answers (400, 409, 429, 500, 503)
    and a `SerializationError`, which must be a plain
    `DependencyUnavailable`, and answers that aren't `created`. Loopback
    tests cover a timed-out, a dropped and a refused save. The service
    tests check both log lines.
  - The two integration tests that asserted the removed `fields` now assert
    the same values on the cause that is kept.

## Tests and validation

Tests were written first. Every run is recorded in
`meta/validations/2026-12-08-0052-document-dependencies-and-save-errors.md`.

| Run | Result | Shows |
|---|---|---|
| Red, before any code | `ImportError` on `get_summarizer` | The tests need the new provider |
| Red, with a stub `get_summarizer` | 9 unit and 14 component failures | Each failure has the intended cause |
| `make check`, after the code | 1256 passed, 100% coverage, ruff and mypy clean | Code complete |
| `make test-integration`, after the code | 81 passed | Works against a real OpenSearch |
| `make check`, after the review | see below | Nothing changed since |

After the review, `make check` passed again (1256 passed, 100% coverage). No
code changed after the review, so `make test-integration` was not re-run.

## Review

There was one round (lean mode), using four lenses: correctness, test
coverage, code quality and security. The verdict is `COMMENT`. There are no
critical or major findings, so nothing was fixed. The review is in
`meta/reviews/prs/0052-document-dependencies-and-save-errors-review-1.md`.

These comments were left open:

- **Security, minor.** For a cause that isn't a `TransportError`,
  `describe()` logs `str(cause)`. For a `SerializationError`, that string
  holds the body, which could put document text in the `Dependency error`
  line.
  - Not fixed because it isn't new: before this change the same text was
    logged as `Unhandled error`.
  - It can't happen in practice on save, because the body is JSON-native.
  - The same path is shared by every repository.
  - Follow-up: `describe()` should log only the type name in that case,
    with a marker-string test.
- **Correctness, suggestion.** A `2xx` answer that isn't `created` is
  logged as `Document not saved`, although the document is probably
  stored. The client save behaves the same way.
- **Code quality, suggestion.** The create-and-check-`created` pattern now
  appears in three repositories. A shared helper is optional.
- **Test coverage, suggestion.** The integration test edits were never run
  red.
- **Security, suggestion.** The redaction filter doesn't scrub free text
  built from exception messages.

## Commits on the branch

- `c92b4e8` One provider per document dependency; document save uses shared
  write errors (ticket 0052)
- The approved plan was committed earlier, in `578cfc5` (merged to `master`
  in `f8d99f5`).
