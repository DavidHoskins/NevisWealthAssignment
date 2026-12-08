---
date: "2026-12-08T14:30:00+00:00"
type: validation
ticket: "0043"
---

# 0043: Create Document Endpoint — validation (lean)

All commands ran in WSL Ubuntu, in `/mnt/f/Nevis-lanes/laneA`, through
`make`.

## 1. Red run (tests written, no production code)

`make test-unit` and `make test-component`, exit 2 each: the three new
test modules fail at collection on the missing modules.

```
collected 1107 items / 3 errors / 197 deselected / 910 selected
E   ModuleNotFoundError: No module named 'app.api.routes.documents'
E   ModuleNotFoundError: No module named 'app.api.routes.documents'
E   ModuleNotFoundError: No module named 'app.services.documents'
ERROR tests/component/test_documents.py
ERROR tests/unit/test_document_dependencies.py
ERROR tests/unit/test_document_service.py
!!!!!!!!!!!!!!!!!!! Interrupted: 3 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 197 deselected, 3 errors in 10.55s ======================
exit 2
```

`make test-component` gave the same three errors
(`977 deselected, 3 errors in 7.23s`, exit 2).

## 2. Green `make check`

After the code (and `make format`, which rewrapped one test file):

```
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
115 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 115 source files
docker compose run --rm tools pytest -m "unit or component" --cov
TOTAL    1393      0    250      0   100%
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1069 passed, 67 deselected in 53.53s =====================
exit 0
```

## 3. `make test-integration`

One run on `nevis-test`, with the real Ollama. The two new tests are in
`tests/integration/test_documents.py`. The first creates a client and
uploads one short bill. It gets `201` with a non-empty `summary`, and a
`term` search on `client_id` finds the document at once. In the second,
the context's Ollama client is swapped for `http://127.0.0.1:9`: the
upload gets `503` and nothing is stored.

```
collected 1136 items / 1069 deselected / 67 selected

tests/integration/test_client_mapping.py ...................             [ 28%]
tests/integration/test_clients.py ..                                     [ 31%]
tests/integration/test_documents.py ..                                   [ 34%]
tests/integration/test_documents_repository.py ......                    [ 43%]
tests/integration/test_embedding_model.py ..                             [ 46%]
tests/integration/test_health.py .                                       [ 47%]
tests/integration/test_indices.py ..........                             [ 62%]
tests/integration/test_pipelines.py ...                                  [ 67%]
tests/integration/test_radial_search.py .                                [ 68%]
tests/integration/test_repositories.py ............                      [ 86%]
tests/integration/test_stack.py ..                                       [ 89%]
tests/integration/test_startup_check.py ..                               [ 92%]
tests/integration/test_summarizer.py ..                                  [ 95%]
tests/integration/test_summary_model.py ...                              [100%]

=============== 67 passed, 1069 deselected in 118.89s (0:01:58) ================
exit 0
```

The stack was removed afterwards (`down -v`), as the Makefile does.

## Not done (lean)

The ticket's `make up` + `curl` + `make logs` criterion wasn't run, because
the dev stack is shared. Instead, the component tests check that the logs
hold no title, content or summary.
