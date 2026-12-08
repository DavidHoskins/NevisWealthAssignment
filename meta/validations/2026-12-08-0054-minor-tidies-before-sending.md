---
date: "2026-12-08"
type: validation
ticket: "0054"
---

# 0054: Minor Tidies Before Sending, Validation

Run in WSL Ubuntu in the worktree `/mnt/f/Nevis-lanes/lane-a`, on branch
`ticket/0054-minor-tidies-before-sending` (from `master` `7107879`), from
scripts in
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\l54\`,
each run as `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`. Each script
sources `pre.sh`, which `cd`s to the worktree and defines
`run() { printf '$ %s\n' "$1"; eval "$1" 2>&1; printf '(exit %s)\n\n' "$?"; }`.
Every WSL call exited 0. Each block below is the output file, copied
verbatim but for trailing spaces and blank lines. The worktree has no `.env`, so no output holds an API key.

The dev stack was not restarted: the port change reaches it at its next
`make up` (0057).

## Results

| Check | Expected | Got | Output |
|---|---|---|---|
| Branch | from `7107879`, clean | `7107879`, clean, no `.env` | `o01` |
| Config before: `docker compose config ollama` | `127.0.0.1:11434` published | published `11434` on `127.0.0.1` | `o02` |
| `make check`, tests first | red | 4 failed: title `FastAPI`, summaries `Post Client`/…/`Search`, no `description` on the parameters, the marker in the log line | `o03` |
| `make test-integration`, tests first | radial test may already pass | 81 passed, the rewritten radial test among them | `o04` |
| `make check` after the code | pass | `ruff format --check` asked for a trailing comma in `search.py` (exit 2) | `o05` |
| Config after | no ports on `ollama`, also with the test override; `api` still on `llm` | `ports` absent (`None`) in both; `api` on `llm` and `search`, port 8000 unchanged | `o06` |
| `make check` after the format fix | pass | 1268 passed, 100% coverage | `o07` |
| `make test-integration` after the code | pass, `/health` 200 | 81 passed, `test_health` (200, both dependencies up) and the radial test pass | `o08` |
| `git status` | only this ticket's files | code, tests, `docker-compose.yml`, ticket, plan | `o09` |

The radial test passed before the code change, as the plan expected: it
changes only the test, which now builds its query with `document_query`
and uses the `Settings` default (0.56) instead of the stale 0.35. The
bill is returned at 0.56, nothing at 0.60, both documents at -0.5, and
nothing by keywords alone.

The integration stack (`nevis-test`) already reset Ollama's ports in
`docker-compose.test.yml`, so `o08` shows the app reaching Ollama over the
`llm` network, as it does on the dev stack once the port is gone.

## Outputs

### `o01-branch.txt`

````
$ git rev-parse --abbrev-ref HEAD
ticket/0054-minor-tidies-before-sending
(exit 0)

$ git log -1 --format=%h
7107879
(exit 0)

$ git status --short
(exit 0)

$ ls -a .env
ls: cannot access '.env': No such file or directory
(exit 2)
````

### `o02-config-before.txt`

````
$ docker compose config ollama
name: nevis
services:
  ollama:
    healthcheck:
      test:
        - CMD
        - ollama
        - list
      timeout: 5s
      interval: 10s
      retries: 10
      start_period: 10s
    image: ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4
    networks:
      llm: null
    ports:
      - mode: ingress
        host_ip: 127.0.0.1
        target: 11434
        published: "11434"
        protocol: tcp
    volumes:
      - type: volume
        source: ollama-models
        target: /root/.ollama
        volume: {}
networks:
  llm:
    name: nevis_llm
volumes:
  ollama-models:
    name: nevis_ollama-models
(exit 0)

$ docker compose config --format json ollama | python3 -c "import json,sys; print(json.load(sys.stdin)[\"services\"][\"ollama\"].get(\"ports\"))"
[{'mode': 'ingress', 'host_ip': '127.0.0.1', 'target': 11434, 'published': '11434', 'protocol': 'tcp'}]
(exit 0)
````

### `o03-check-red.txt`

````
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
135 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 130 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1349 items / 81 deselected / 1268 selected

tests/component/test_app.py .FFF....                                     [  0%]
tests/component/test_auth.py ..................                          [  2%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ................                       [  5%]
tests/component/test_domain_errors.py ...............F                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_model.py ........................        [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_summary_model.py ................                  [ 21%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 33%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 47%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 51%]
tests/unit/test_document_service.py .....................                [ 53%]
tests/unit/test_documents_repository.py ...........................      [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ....................                           [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 64%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 66%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 67%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 71%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 84%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 85%]
tests/unit/test_search_queries.py .............                          [ 86%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 91%]
tests/unit/test_seed.py .........                                        [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

=================================== FAILURES ===================================
____ test_the_openapi_document_has_the_api_s_title_version_and_description _____

client = <httpx.AsyncClient object at 0x773344663020>

    async def test_the_openapi_document_has_the_api_s_title_version_and_description(
        client: httpx.AsyncClient,
    ) -> None:
        info = (await client.get("/openapi.json")).json()["info"]

>       assert info["title"] == "Nevis Search API"
E       AssertionError: assert 'FastAPI' == 'Nevis Search API'
E
E         - Nevis Search API
E         + FastAPI

tests/component/test_app.py:27: AssertionError
__________________ test_each_business_operation_has_a_summary __________________

client = <httpx.AsyncClient object at 0x7733444dd940>

    async def test_each_business_operation_has_a_summary(client: httpx.AsyncClient) -> None:
        paths = (await client.get("/openapi.json")).json()["paths"]

>       assert {
            (path, method): paths[path][method]["summary"] for path, method in SUMMARIES
        } == SUMMARIES
E       AssertionError: assert {('/clients',...t'): 'Search'} == {('/clients',...nd documents'}
E
E         Differing items:
E         {('/search', 'get'): 'Search'} != {('/search', 'get'): 'Search clients and documents'}
E         {('/clients', 'post'): 'Post Client'} != {('/clients', 'post'): 'Create a client'}
E         {('/clients/{client_id}/documents', 'post'): 'Post Document'} != {('/clients/{client_id}/documents', 'post'): 'Upload a document for a client'}
E         Use -v to get more diff

tests/component/test_app.py:35: AssertionError
____________ test_the_search_and_client_id_parameters_are_described ____________

client = <httpx.AsyncClient object at 0x773344621820>

    async def test_the_search_and_client_id_parameters_are_described(
        client: httpx.AsyncClient,
    ) -> None:
        paths = (await client.get("/openapi.json")).json()["paths"]

        for path, method, name in [
            ("/search", "get", "q"),
            ("/clients/{client_id}/documents", "post", "client_id"),
        ]:
            [parameter] = [p for p in paths[path][method]["parameters"] if p["name"] == name]
>           assert parameter["description"].strip(), name
                   ^^^^^^^^^^^^^^^^^^^^^^^^
E           KeyError: 'description'

tests/component/test_app.py:50: KeyError
____________ test_any_other_cause_is_logged_by_its_type_name_alone _____________

client = <httpx.AsyncClient object at 0x7733439413a0>
logs = <function logs.<locals>.read at 0x77334391ae80>

    async def test_any_other_cause_is_logged_by_its_type_name_alone(
        client: httpx.AsyncClient, logs: Lines
    ) -> None:
        response = await client.get("/test/domain/other")

        assert_problem(response, *UNAVAILABLE)
        lines = logs()
>       assert not [line for line in lines if MARKER in str(line)]
E       AssertionError: assert not [{'request_id': '213a2d48-71f5-4f3b-b7b4-8305f381d6ab', 'level': 'ERROR', 'logger': 'app.api.errors', 'event': 'Dependency error', ...}]

tests/component/test_domain_errors.py:269: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.errors:errors.py:100 Dependency error
INFO     app.api.middleware:middleware.py:69 Request handled
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1551      0    272      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
=========================== short test summary info ============================
FAILED tests/component/test_app.py::test_the_openapi_document_has_the_api_s_title_version_and_description
FAILED tests/component/test_app.py::test_each_business_operation_has_a_summary
FAILED tests/component/test_app.py::test_the_search_and_client_id_parameters_are_described
FAILED tests/component/test_domain_errors.py::test_any_other_cause_is_logged_by_its_type_name_alone
=========== 4 failed, 1264 passed, 81 deselected in 75.61s (0:01:15) ===========

make: *** [Makefile:94: check] Error 1
(exit 2)
````

### `o04-integration-before.txt`

````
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
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Started
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1349 items / 1268 deselected / 81 selected

tests/integration/test_client_mapping.py ...................             [ 23%]
tests/integration/test_clients.py ..                                     [ 25%]
tests/integration/test_documents.py ...                                  [ 29%]
tests/integration/test_documents_repository.py .......                   [ 38%]
tests/integration/test_embedding_model.py ..                             [ 40%]
tests/integration/test_health.py .                                       [ 41%]
tests/integration/test_indices.py ..........                             [ 54%]
tests/integration/test_pipelines.py ....                                 [ 59%]
tests/integration/test_radial_search.py .                                [ 60%]
tests/integration/test_repositories.py ............                      [ 75%]
tests/integration/test_search.py ..........                              [ 87%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py ..                               [ 92%]
tests/integration/test_summarizer.py ...                                 [ 96%]
tests/integration/test_summary_model.py ...                              [100%]

=============== 81 passed, 1268 deselected in 155.99s (0:02:35) ================
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_llm  Removing
 Network nevis-test_search  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_llm  Removed
 Network nevis-test_search  Removed
(exit 0)
````

### `o05-check-green.txt`

````
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
unformatted: File would be reformatted
  --> app/api/routes/search.py:23:57
   |
22 |     ],
   -     settings: Annotated[Settings, Depends(get_settings)]
23 +     settings: Annotated[Settings, Depends(get_settings)],
24 | ) -> str:
   |

1 file would be reformatted, 134 files already formatted

make: *** [Makefile:73: lint] Error 1
(exit 2)
````

### `o06-config-after.txt`

````
$ docker compose config ollama
name: nevis
services:
  ollama:
    healthcheck:
      test:
        - CMD
        - ollama
        - list
      timeout: 5s
      interval: 10s
      retries: 10
      start_period: 10s
    image: ollama/ollama:0.40.19@sha256:7e8c7ba387b11b09dcce1eff1118b1ab433564ed263434a7730c209f2ee346f4
    networks:
      llm: null
    volumes:
      - type: volume
        source: ollama-models
        target: /root/.ollama
        volume: {}
networks:
  llm:
    name: nevis_llm
volumes:
  ollama-models:
    name: nevis_ollama-models
(exit 0)

$ docker compose config --format json ollama | python3 -c "import json,sys; print(json.load(sys.stdin)[\"services\"][\"ollama\"].get(\"ports\"))"
None
(exit 0)

$ docker compose -f docker-compose.yml -f docker-compose.test.yml config --format json ollama | python3 -c "import json,sys; print(json.load(sys.stdin)[\"services\"][\"ollama\"].get(\"ports\"))"
None
(exit 0)

$ docker compose config --format json api | python3 -c "import json,sys; s=json.load(sys.stdin)[\"services\"][\"api\"]; print(sorted(s[\"networks\"]), s[\"ports\"])"
['llm', 'search'] [{'mode': 'ingress', 'host_ip': '127.0.0.1', 'target': 8000, 'published': '8000', 'protocol': 'tcp'}]
(exit 0)
````

### `o07-check-green.txt`

````
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
135 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 130 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1349 items / 81 deselected / 1268 selected

tests/component/test_app.py ........                                     [  0%]
tests/component/test_auth.py ..................                          [  2%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ................                       [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 15%]
tests/unit/steps/test_embedding_model.py ........................        [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_summary_model.py ................                  [ 21%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 33%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 47%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 51%]
tests/unit/test_document_service.py .....................                [ 53%]
tests/unit/test_documents_repository.py ...........................      [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ....................                           [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 64%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 66%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 67%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 71%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 84%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 85%]
tests/unit/test_search_queries.py .............                          [ 86%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 91%]
tests/unit/test_seed.py .........                                        [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1552      0    272      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1268 passed, 81 deselected in 46.84s =====================
(exit 0)
````

### `o08-integration-after.txt`

````
$ make test-integration
docker volume create nevis-test-ollama-models >/dev/null
docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait opensearch ollama && \
	docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml run --rm tools pytest -m integration; \
	status=$?; docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v; exit $status
 Network nevis-test_search  Creating
 Network nevis-test_search  Created
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Volume "nevis-test_opensearch-data"  Creating
 Volume "nevis-test_opensearch-data"  Created
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-opensearch-1  Starting
 Container nevis-test-ollama-1  Starting
 Container nevis-test-ollama-1  Started
 Container nevis-test-opensearch-1  Started
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-opensearch-1  Waiting
 Container nevis-test-ollama-1  Healthy
 Container nevis-test-opensearch-1  Healthy
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1349 items / 1268 deselected / 81 selected

tests/integration/test_client_mapping.py ...................             [ 23%]
tests/integration/test_clients.py ..                                     [ 25%]
tests/integration/test_documents.py ...                                  [ 29%]
tests/integration/test_documents_repository.py .......                   [ 38%]
tests/integration/test_embedding_model.py ..                             [ 40%]
tests/integration/test_health.py .                                       [ 41%]
tests/integration/test_indices.py ..........                             [ 54%]
tests/integration/test_pipelines.py ....                                 [ 59%]
tests/integration/test_radial_search.py .                                [ 60%]
tests/integration/test_repositories.py ............                      [ 75%]
tests/integration/test_search.py ..........                              [ 87%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py ..                               [ 92%]
tests/integration/test_summarizer.py ...                                 [ 96%]
tests/integration/test_summary_model.py ...                              [100%]

=============== 81 passed, 1268 deselected in 148.20s (0:02:28) ================
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Volume nevis-test_opensearch-data  Removing
 Network nevis-test_llm  Removing
 Network nevis-test_search  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_llm  Removed
 Network nevis-test_search  Removed
(exit 0)
````

### `o09-status.txt`

````
$ git status --short
 M app/api/errors.py
 M app/api/routes/clients.py
 M app/api/routes/documents.py
 M app/api/routes/search.py
 M app/main.py
 M docker-compose.yml
 M meta/plans/2026-12-08-0054-minor-tidies-before-sending.md
 M meta/tickets/0054-minor-tidies-before-sending.md
 M tests/component/test_app.py
 M tests/component/test_domain_errors.py
 M tests/integration/test_radial_search.py
(exit 0)
````
