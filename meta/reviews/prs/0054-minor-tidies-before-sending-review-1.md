---
date: "2026-12-08T23:59:00+00:00"
type: pr-review
skill: review-pr
target: "ticket/0054-minor-tidies-before-sending"
pr_number: 0054
pr_title: "Minor tidies: radial test threshold, Ollama port, Swagger metadata"
review_number: 1
verdict: COMMENT
lenses: [correctness, test-coverage, security, usability]
status: complete
---

## Code Review: 0054 - Minor tidies before sending

**Verdict:** COMMENT

Diff: `git diff 7107879...HEAD`. Lean mode, one round. Correctness and
security found nothing. `describe()` now logs only the type name of a cause
that isn't a `TransportError`, so a `SerializationError` can't put document
text in the logs. Ollama is reachable only on the `llm` network, and every
consumer already uses `http://ollama:11434`. The radial test runs the
production `document_query` at the real `Settings` default. `/docs` now
shows a title, a version, an accurate description, task-style summaries and
parameter descriptions. What's left is wording in the docs and two small
gaps in the test evidence. No `critical` or `major` findings.

README and docs updates for these changes (including the README still
listing Ollama on 11434) belong to 0057 and 0058 and were left out of scope.

### Cross-Cutting Themes

- **Safer by default** (correctness, security, test coverage): the logging
  change and the port removal each shrink exposure, and the marker test
  checks every log line, not only `cause`.

### Strengths

- ✅ `describe()` keeps the `TransportError` branch unchanged and returns `type(cause).__name__` otherwise, on both the `__cause__` and the `__context__` paths.
- ✅ `SerializationError` is an `OpenSearchException` but not a `TransportError`, so the test would also catch the check being widened to `OpenSearchException`.
- ✅ The marker test asserts no log line holds the marker and the cause is exactly `"SerializationError"`.
- ✅ Removing Ollama's published port leaves the unauthenticated Ollama API on the internal network only, as the test and eval overrides already did with `ports: !reset []`.
- ✅ The radial test reads the threshold from `Settings.model_fields[...]` and brackets it from both sides (0.60: nothing, -0.5: both), so it can no longer drift from production.
- ✅ The OpenAPI description's claims all hold: the API key applies to every business router and not `/health`, documents are summarised through Ollama and embedded, and document search is a hybrid of `multi_match` and neural kNN.
- ✅ Tests were written first; the red run (4 failures, each for the expected reason) is recorded in the validation.

### General Findings

- 🔵 **Usability** (suggestion): response schemas have no field descriptions, so the search result shape (a `type`-discriminated union with summaries, not content) isn't visible in `/docs`.
- 🔵 **Usability** (suggestion): `/health` keeps FastAPI's generated summary "Health" while the business operations now have task-style summaries.

## Findings

| # | Severity | Lens | File:line | Title |
|---|---|---|---|---|
| 1 | minor | usability | `app/api/routes/documents.py:35` | "Upload" suggests a file upload; the endpoint takes JSON |
| 2 | minor | test-coverage | `tests/integration/test_radial_search.py:41-48` | Radial test sends only the query fragment, so `SIZE` has no effect |
| 3 | minor | test-coverage | `docker-compose.yml:62-63` (old) | The cited integration run gives no evidence for the port removal |
| 4 | suggestion | usability | `app/api/routes/documents.py:17` | `client_id` description could say it's a UUID from `POST /clients` |
| 5 | suggestion | usability | `app/api/routes/search.py:21` | `q` description doesn't say what is matched or what comes back |
| 6 | suggestion | usability | `app/main.py:26-31` | Description doesn't say where the API key comes from; the `ApiKey` scheme has no description |
| 7 | suggestion | test-coverage | `tests/component/test_domain_errors.py:269` | Only one non-`TransportError` type is exercised |
| 8 | suggestion | usability | general | Response schemas have no field descriptions |
| 9 | suggestion | usability | general (`app/api/routes/health.py`) | `/health` has no explicit summary |

## Inline Comments

### `app/api/routes/documents.py:35` — "Upload" suggests a file upload, but the endpoint takes a JSON body
**Severity**: minor | **Confidence**: medium | **Lens**: usability

The summary "Upload a document for a client", and "upload documents for
them" in the API description, suggest a multipart file upload. The endpoint
takes a JSON body with `title` and `content` (`DocumentCreate`) and rejects
a non-JSON body with `415`. Suggestion: "Add a document to a client", and
"add text documents to them" in `DESCRIPTION`.

---

### `tests/integration/test_radial_search.py:41-48` — Radial test sends only the query fragment, so `SIZE` has no effect
**Severity**: minor | **Confidence**: high | **Lens**: test-coverage

`hybrid()` takes only `document_query(QUERY, SIZE, x)["query"]`, and
`found()` wraps it in a new body, so the `size` and `_source` the
repository sends are dropped and `SIZE` is unused. Suggestion: pass the
whole `document_query(...)` body for the threshold checks, or drop `SIZE`.

---

### `docker-compose.yml:62-63` (LEFT) — The cited integration run gives no evidence for the port removal
**Severity**: minor | **Confidence**: medium | **Lens**: test-coverage

`docker-compose.test.yml` already reset Ollama's ports, and the
integration run doesn't start the `api` service, so the before and after
runs are the same for this change. `docker compose config` proves the port
is gone; the dev `api` reaching Ollama without it is very likely
(`OLLAMA_URL` is `http://ollama:11434`) but is first shown at 0057's
`make up`.

---

### `app/api/routes/documents.py:17` — `client_id` description could say where the id comes from
**Severity**: suggestion | **Confidence**: medium | **Lens**: usability

"The id of the client the document is for" restates the name. A malformed
id returns `404` like an unknown one. Suggestion: "The client's id (a
UUID), as returned by POST /clients", optionally with `examples=`.

---

### `app/api/routes/search.py:21` — `q` description doesn't say what is matched or what comes back
**Severity**: suggestion | **Confidence**: medium | **Lens**: usability

Clients are matched by name, email and description; documents by keywords
and meaning; results are one ranked list told apart by `type`. Suggestion:
say so briefly, optionally with `examples=["utility bill"]`.

---

### `app/main.py:26-31` — Description says the API key is needed but not how to get or set one
**Severity**: suggestion | **Confidence**: medium | **Lens**: usability

A reviewer pressing "Try it out" gets `401` with no hint of the value.
Suggestion: mention `API_KEYS` and the Authorize button, or pass
`description=` to `APIKeyHeader`.

---

### `tests/component/test_domain_errors.py:269` — Only one non-`TransportError` type is exercised
**Severity**: suggestion | **Confidence**: low | **Lens**: test-coverage

The branch doesn't depend on the type, so one example covers it.
Optionally parametrise over `SerializationError` and `httpx.ConnectError`.

## Per-Lens Results

### Correctness

**Summary**: No correctness problems. `describe()` formats a
`TransportError` as before and logs only the type name otherwise; the
OpenAPI metadata changes only the generated document; removing Ollama's
port breaks nothing, as every consumer uses `http://ollama:11434` on
`llm`; the `ports: !reset []` overrides still work with no base `ports`;
`keywords_only()` takes the hybrid's first query by position and would
fail loudly if the order changed; the `Path` annotation doesn't affect the
later `data` annotation override in `documents.py`.

**Comments**: none. **General findings**: none.

### Test Coverage

**Summary**: Tests first for every code change, red run recorded. The new
tests fail on the obvious mutations. Gaps: `SIZE` unused in the radial
test; the port removal isn't exercised by the cited integration run.

**Comments**: findings 2 (minor), 3 (minor), 7 (suggestion).

### Security

**Summary**: The PR only reduces exposure: no cause text in logs for
non-`TransportError` causes, and the unauthenticated Ollama API is no
longer published on the host. The OpenAPI description names only the
header, which the security scheme already exposes. No findings.

**Comments**: none. **General findings**: none.

### Usability

**Summary**: `/docs` no longer reads "FastAPI 0.1.0"; the description is
short and correct; summaries are task-style. What's left is wording and
completeness.

**Comments**: findings 1 (minor), 4, 5, 6 (suggestions).
**General findings**: 8, 9 (suggestions).

---
*Review generated by /review-pr*
