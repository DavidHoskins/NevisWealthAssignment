---
date: "2026-12-08T15:00:00+00:00"
type: pr-review
ticket: "0043"
round: 1
mode: lean
---

# 0043: Create Document Endpoint, review 1 (lean)

Diff `3b1b422...HEAD` on `ticket/0043-create-document-endpoint`. `make check`
rerun in WSL: ruff, mypy and 1069 tests pass, 100% coverage.

Checked:

- Order (`app/services/documents.py:35-51`): UUID check, `exists`, summary,
  then save. A summary error propagates before a `Document` is built, so
  nothing is saved. `created_at` is taken after the summary.
- Strict UUID (`app/services/documents.py:17-21`): `str(UUID(v)) == v`
  rejects uppercase, no hyphens, braces and `urn:`, and makes no OpenSearch
  call.
- Body model swap (`app/api/routes/documents.py:35-37`): the handler is a
  closure made fresh in each `build_router`, so setting its annotation
  affects only that app. The component test proves the per-app
  `maxLength` and the `422`.
- `RouterSource` (`app/main.py:20-21, 65`): the `isinstance(APIRouter)`
  check comes before the call, so a router (an ASGI callable) is never
  called with settings.
- Statuses: Ollama connect `503`, timeout `504`, other `502`; OpenSearch
  save errors `503`; the existing 0037 handlers map them.
- Logs: `Document created` and `Document not saved` hold only the IDs and
  timings. The `Dependency error` line holds the exception type and reason,
  never document text. Error bodies are generic, and `422` hides input.

## Blockers

None.

## Minors

- `meta/tickets/0043-create-document-endpoint.md` acceptance criteria: the
  `make up` + `curl` + `make logs` check wasn't run (the lean plan defers it,
  and the validation record says so). It is still open before the ticket is
  closed.
- `app/api/routes/documents.py:35`: the annotation swap relies on FastAPI
  reading `__annotations__` when the route is added. That holds on 3.12. If
  Python moves to 3.14's lazy annotations, check it again; the component
  `maxLength` test would catch a break.
- `app/services/documents.py:52`: `except Exception` also logs `Document not
  saved` for an unexpected bug (a `500`). That is harmless, because the
  document is indeed not known to be saved.

## Verdict

Approve.
