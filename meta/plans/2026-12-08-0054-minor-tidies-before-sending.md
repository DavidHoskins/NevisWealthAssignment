---
date: "2026-12-08"
type: plan
ticket: "0054"
status: approved
---

# 0054: Minor Tidies (lean plan, optional)

Four independent fixes: the radial test uses the production query, Ollama
loses its published port, `/docs` gets proper metadata, and a dependency
error logs only the type name of a cause that isn't a `TransportError`
(added from 0052's review).

## Phases

| Phase | What | How it's checked |
|---|---|---|
| 1. Tests first | `tests/integration/test_radial_search.py`: drop the copied `hybrid`, `lexical` and `lucene_score`; query with `document_query(QUERY, 10, x)["query"]` at the `Settings` default (0.56: the bill at 0.58 is returned, the garden notes aren't), at 0.60 (nothing) and at -0.5 (both); keep the keyword-only check (`multi_match` part only: nothing). A component test on `/openapi.json`: `info.title` "Nevis Search API", `info.version`, a non-empty `info.description`, a `summary` on each business operation, a `description` on `q` and on `client_id`. `tests/component/test_domain_errors.py`: the "other cause" route raises from a `SerializationError` whose message holds a marker; no log line holds the marker and `cause` is `"SerializationError"` | Red `make check` (OpenAPI, logged cause), `make test-integration` (stack turn; the radial test may already pass, which is recorded) |
| 2. Code | `app/main.py`: `Api(title=…, version=…, description=…)`. `app/api/routes/search.py`: `Query(description=…)`; `summary=` on the route. `app/api/routes/documents.py` and `clients.py`: `summary=`; `client_id: Annotated[str, Path(description=…)]`. `app/api/errors.py`: `describe()` returns only the type name for a cause that isn't a `TransportError` | Green `make check`, `make test-integration` |
| 3. Configuration | `docker-compose.yml`: remove `ports` from `ollama` | Before and after: `docker compose config ollama`; the integration run shows the api healthy |

## Not done

- No README or design edits: 0056 (service table) and 0058 (design 7.3,
  8.2).
- No `cross_fields`, no uses-line control test.

## Decisions

- Version `1.0.0`, matching the brief's OpenAPI document.
- Bracketing at 0.56 leaves the bill 0.02 above: embeddings are
  deterministic for a fixed model, so the test is stable; if it isn't,
  the bracket moves to the measured score, not the default.
