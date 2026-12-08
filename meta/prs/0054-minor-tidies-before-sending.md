---
date: "2026-12-08"
type: pr
ticket: "0054"
plan: meta/plans/2026-12-08-0054-minor-tidies-before-sending.md
review: meta/reviews/prs/0054-minor-tidies-before-sending-review-1.md
---

# 0054: Minor Tidies: Radial Test Threshold, Ollama Port, Swagger Metadata

## Summary

Four small fixes a reviewer is likely to notice. The radial-search
integration test runs the production document query at the production
threshold. Ollama's port is no longer published on the host. `/docs` has a
title, a version, a description, operation summaries and parameter
descriptions. A dependency error whose cause isn't an OpenSearch
`TransportError` now logs only the cause's type name, never its text.

## Changes

- **`app/api/errors.py`**. What: `describe()` returns `type(cause).__name__`
  for a cause that isn't a `TransportError`; the `TransportError` branch is
  unchanged. Why: a `SerializationError`'s text can hold the request body,
  and with it document text (from 0052's review). Effect: the `cause` field
  of the "Dependency error" log line is shorter for non-OpenSearch causes;
  the `reason` field (for example for Ollama) still says what went wrong.
- **`app/main.py`**. What: `Api(title="Nevis Search API", version="1.0.0",
  description=DESCRIPTION)`. Why: `/docs` read "FastAPI 0.1.0" with no
  description. Effect: only the OpenAPI document changes.
- **`app/api/routes/clients.py`, `documents.py`, `search.py`**. What: a
  `summary=` on each business route; `Path(description=…)` on `client_id`
  and `Query(description=…)` on `q`. Why: Swagger showed generated names
  ("Post Client") and undocumented parameters. Effect: request handling is
  unchanged.
- **`docker-compose.yml`**. What: `ports` removed from `ollama`. Why:
  nothing needs Ollama on the host, and its API has no authentication.
  Effect: the api reaches it on the `llm` network as before
  (`http://ollama:11434`); the test and eval overrides already reset the
  ports. The dev stack picks this up at its next `make up` (0057). The
  README's service table is updated in 0057/0058.
- **`tests/integration/test_radial_search.py`**. What: the copied hybrid
  query is gone; the test builds its query with `document_query` at the
  `Settings` default (0.56), at 0.60 and at -0.5, and keeps the
  keyword-only check. Why: it ran a copy at a stale 0.35. Effect: the test
  can no longer drift from production.
- **`tests/component/test_app.py`, `test_domain_errors.py`**. New tests for
  the OpenAPI metadata and for the type-name-only cause (a
  `SerializationError` with a marker; no log line holds it).

## Tests and validation

Recorded in `meta/validations/2026-12-08-0054-minor-tidies-before-sending.md`:
tests first, red `make check` (4 failures, each for the expected reason);
the radial test already passed before the code, as planned; then green
`make check` (1268 passed, 100%) and `make test-integration` (81 passed,
`test_health` 200); `docker compose config ollama` before (port
published) and after (no ports, also with the test override).

At close, run from WSL in `/mnt/f/Nevis-lanes/lane-a`:

```
$ make check
1268 passed, 81 deselected in 48.29s
TOTAL    1552      0    272      0   100%
(exit 0)
```

No code changed at close, so `make test-integration` wasn't rerun.

## Review

One round (lean), lenses correctness, test coverage, security and
usability; verdict COMMENT, no `critical` or `major` findings, so nothing
was fixed. Left as comments:

- Minor: "Upload a document" suggests a file upload; the endpoint takes
  JSON.
- Minor: the radial test sends only the `query` part, so its `SIZE` is
  unused.
- Minor: the integration run doesn't exercise the port removal (the test
  override already reset it and `api` isn't started); `docker compose
  config` is the evidence, and 0057's `make up` the first runtime check.
- Suggestions: fuller descriptions for `client_id`, `q` and the API key
  scheme; field descriptions on the response schemas; a summary on
  `/health`; a second non-`TransportError` cause in the log test.

## Commits on the branch

- `5461949` Minor tidies before sending (ticket 0054)
- Review, this document and the ticket and plan status: uncommitted at the
  time of writing, committed by the orchestrator.
