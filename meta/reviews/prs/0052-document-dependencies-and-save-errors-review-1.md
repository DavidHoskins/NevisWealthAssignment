---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0052-document-dependencies-and-save-errors (base f8d99f5)"
pr_number: 0052
pr_title: "Document Dependencies and Save Errors"
review_number: 1
verdict: COMMENT
lenses: [correctness, test-coverage, code-quality, security]
status: complete
---

## Code Review: 0052 - Document Dependencies and Save Errors

**Verdict:** COMMENT

No critical or major findings, so there is nothing to fix in lean mode. The
change mostly removes code. `get_documents` and `get_summarizer` now have
one definition each, in `app/api/dependencies.py`, so component-test
overrides take effect. The document save now goes through the shared
`opensearch_errors(write=True)` and the `result == "created"` check, the
same as the client save. A timed-out or dropped write is now
`WriteOutcomeUnknown`. Error answers, a refused connection and a
`SerializationError` are `DependencyUnavailable`. Each of these is still
answered `503`. The tests were written first, the record shows them red for
the intended reasons, and they cover every acceptance criterion.

Every OpenSearch error answer staying `503` is the user's decision, not a
finding.

### Cross-Cutting Themes

- **The document save now behaves like the client save** (flagged by:
  correctness, code-quality, security). Error handling is defined in one
  place. The same pattern is now copied three times (code-quality
  suggestion), and two issues are shared with `OpenSearchClients.save`: the
  `describe()` log path (security minor) and the log label for a 2xx answer
  that isn't `created` (correctness suggestion).

### Strengths

- ✅ There is one definition of each document dependency. The run against
  the stub showed the old duplicates made the overrides miss: all 14
  document component tests failed.
- ✅ Error categorisation lives only in `app/repositories/opensearch.py`. A
  `SerializationError` that used to escape as a `500` is now a `503` with a
  generic body.
- ✅ `except WriteOutcomeUnknown` comes before `except Exception`. Both
  branches re-raise, and both log only the ID context.
- ✅ The client is built with `max_retries=0` and `retry_on_timeout=False`.
  A timed-out create can't be retried into a `409`, so "outcome unknown"
  holds.
- ✅ The assertions are exact. `type(raised.value) is DependencyUnavailable`
  rules out the subclass. The loopback tests check the cause type, and
  `seen == ["PUT"]` shows the request was sent once.
- ✅ The removed `fields` detail is not lost. `describe()` still logs the
  status and error type, and the integration tests assert them on the cause
  that is kept.

### General Findings

- 🔵 **Test Coverage** (suggestion): the edits to
  `tests/integration/test_documents_repository.py` were made after the code,
  so they were never seen red. Low impact, because the unit and loopback
  tests cover the same behaviour.
- 🔵 **Security** (suggestion): the redaction filter matches field names and
  patterns only. Free text built from `str(exception)` (the `cause` field,
  `exc_text`) is pattern-scrubbed only. The no-document-text rule therefore
  relies on each call site not interpolating exception messages.

## Inline Comments

### `app/repositories/documents.py:29` — Non-TransportError cause text can carry document text into the `Dependency error` log
**Severity**: minor | **Confidence**: medium | **Lens**: security

`save` now runs inside `opensearch_errors(write=True)`. As a result, an
`OpenSearchException` that isn't a `TransportError`, such as
`SerializationError`, reaches the 503 handler, which logs
`describe(cause)` = `f"{type}: {cause}"`. In opensearch-py,
`JSONSerializer.dumps` raises `SerializationError(data, e)`, whose string
is the whole body. The `RedactionFilter` would not scrub document text in
that string.

The lens rated this minor rather than major, for two reasons:

- It isn't new exposure. Before this change the same exception escaped as
  a `500`, and `logger.exception("Unhandled error")` logged the same text.
- It can't happen in practice on save. The body is built with
  `model_dump(mode="json")` plus a `list[str]`, so `json.dumps` can't fail.

The same path already exists for search and for the clients and emails
repositories.

Suggested follow-up: change `describe()` in `app/api/errors.py` to log
only the type name for a non-`TransportError` cause. Add a test that sends
a marker string through the 503 handler. Not fixed here: lean mode fixes
only `critical` and `major` findings.

---

### `app/repositories/documents.py:36-37` — A 2xx create with an unexpected body is logged as "Document not saved"
**Severity**: suggestion | **Confidence**: low | **Lens**: correctness

A 2xx `_create` answer means the document was written. If the answer's
shape is wrong, `unexpected()` raises a plain `DependencyUnavailable`, and
the service logs `Document not saved`. The HTTP answer (`503`) is
unaffected, and `OpenSearchClients.save` behaves the same way. If this is
ever tightened, the fix is to raise `WriteOutcomeUnknown` in that case.

---

### `app/repositories/documents.py:29-37` — The create-and-check-`created` pattern now appears in three repositories
**Severity**: suggestion | **Confidence**: medium | **Lens**: code-quality

The documents, clients and emails repositories each repeat
`opensearch_errors(write=True)`, then `create`, then `mapping(answer)`,
then the `"created"` check. An optional helper in
`app/repositories/opensearch.py` could replace the three copies. This can
be deferred.

## Per-Lens Results

### Correctness

**Summary**: The change is logically sound. Every path out of `save`
reaches the intended exception type, and all of them still map to `503`.
The only gap is a mislabelled log line, which is unlikely to occur.

**Comments**: `app/repositories/documents.py:36-37`, suggestion, low (see
above).

**General Findings**: none.

### Test Coverage

**Summary**: The tests cover every acceptance criterion. They were written
first and failed for the intended reasons: an `ImportError`, then 9 unit
failures and 14 component failures against the stub.

**Comments**: none.

**General Findings**: the integration test edits were never run red
(suggestion).

### Code Quality

**Summary**: A clean, subtractive change. Error handling is now consistent
across the repositories, and the service's log branches mirror
`app/services/clients.py`.

**Comments**: `app/repositories/documents.py:29-37`, suggestion, medium
(see above).

**General Findings**: none.

### Security

**Summary**: Safe to merge, with no blockers. Through `describe()`, the
`cause` field could carry document text. This was already possible before
the change, doesn't happen in practice on save, and the same path is shared
by every repository.

**Comments**: `app/repositories/documents.py:29`, minor, medium (see above).

**General Findings**: the redaction filter doesn't cover free text built
from exception messages (suggestion).
