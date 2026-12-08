---
date: "2026-12-08T14:00:00+00:00"
type: validation
ticket: "0044"
---

# 0044: Search Endpoint — validation (lean)

Each block is copied from its output file in the lane's scratchpad,
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\laneB\out44\`.

## Red run (tests first)

The new tests and the `search` methods on the fakes, before any file under
`app/` changed. `tests/fakes.py` imports `DocumentSummary`, which didn't
exist yet, so collection stops at the shared conftest.

`01-red-unit.txt`:

```
$ make test-unit
docker compose run --rm tools pytest -m unit
ImportError while loading conftest '/app/tests/conftest.py'.
tests/conftest.py:12: in <module>
    from tests.fakes import FakeCluster, FakeClusterFactory, FakeOllama
tests/fakes.py:15: in <module>
    from app.schemas.documents import Document, DocumentSummary
E   ImportError: cannot import name 'DocumentSummary' from 'app.schemas.documents' (/app/app/schemas/documents.py)

make: *** [Makefile:68: test-unit] Error 4
(exit 2)
```

`02-red-component.txt`:

```
$ make test-component
docker compose run --rm tools pytest -m component
ImportError while loading conftest '/app/tests/conftest.py'.
tests/conftest.py:12: in <module>
    from tests.fakes import FakeCluster, FakeClusterFactory, FakeOllama
tests/fakes.py:15: in <module>
    from app.schemas.documents import Document, DocumentSummary
E   ImportError: cannot import name 'DocumentSummary' from 'app.schemas.documents' (/app/app/schemas/documents.py)

make: *** [Makefile:71: test-component] Error 4
(exit 2)
```

## Green `make check`

`05-check.txt`, trimmed: the per-file progress lines between the header
and the coverage table are left out.

```
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
117 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 117 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1225 items / 72 deselected / 1153 selected
[…]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1414      0    252      0   100%

48 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
================ 1153 passed, 72 deselected in 61.39s (0:01:01) ================
(exit 0)
```

## `make test-integration`

`06-integration.txt`, in full:

```
$ make test-integration
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1225 items / 1153 deselected / 72 selected

tests/integration/test_client_mapping.py ...................             [ 26%]
tests/integration/test_documents_repository.py ......                    [ 34%]
tests/integration/test_embedding_model.py ..                             [ 37%]
tests/integration/test_health.py .                                       [ 38%]
tests/integration/test_indices.py ..........                             [ 52%]
tests/integration/test_pipelines.py ...                                  [ 56%]
tests/integration/test_radial_search.py .                                [ 58%]
tests/integration/test_repositories.py ............                      [ 75%]
tests/integration/test_search.py .........                               [ 87%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py ..                               [ 93%]
tests/integration/test_summarizer.py ..                                  [ 95%]
tests/integration/test_summary_model.py ...                              [100%]

=============== 72 passed, 1153 deselected in 144.47s (0:02:24) ================
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
(exit 0)
```
