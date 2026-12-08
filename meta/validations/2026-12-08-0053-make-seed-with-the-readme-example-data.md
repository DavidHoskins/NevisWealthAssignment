---
date: "2026-12-08"
type: validation
ticket: "0053"
---

# 0053: `make seed` with the README's Example Data, Validation

Run in WSL Ubuntu in the worktree `/mnt/f/Nevis-lanes/lane-a`, on branch
`ticket/0053-make-seed-with-the-readme-example-data` (from `master`
`0b8ae10`), from scripts in
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\l53\`,
each run as `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`. Each script
sources `pre.sh`, which `cd`s to the worktree and defines
`run() { printf '$ %s\n' "$1"; eval "$1" 2>&1; printf '(exit %s)\n\n' "$?"; }`.
Every WSL call exited 0. Each block below is the output file, copied
verbatim. The worktree has no `.env`, so no output holds an API key.

No live `make seed` run, as the plan says: the dev stack is in use and
already holds this data. 0057 runs it on a wiped stack.

## Results

| Check | Expected | Got | Output |
|---|---|---|---|
| Branch | from `0b8ae10`, clean | `0b8ae10`, clean, no `.env` | `o01` |
| Config before: `make help`, `make -n seed`, `config tools` with the seed override | no `seed` | no `seed` line; `No rule to make target 'seed'` (exit 2); `docker-compose.seed.yml: no such file` (exit 1) | `o02` |
| `make check`, tests first | red | `ruff check` I001 on the import of the missing `scripts.seed` (exit 2) | `o03` |
| `pytest tests/unit/test_seed.py`, tests first | red | `ModuleNotFoundError: No module named 'scripts.seed'` (exit 2) | `o04` |
| `make check` after the code | pass | 1262 passed, 100% coverage | `o05` |
| `pytest tests/unit/test_seed.py -v` | 6 pass | 6 passed | `o06` |
| `data/seed.json` against the 0050 smoke bodies (`smoke/03`–`09`) | identical | clients and documents equal | `o07` |
| Config after | `seed` listed; recipe; `tools` on `search` with `SEED_API_URL` | as expected; base `config tools` still on `default` | `o08` |
| `git status` | only this ticket's files | `Makefile`, `data/seed.json`, `docker-compose.seed.yml`, `scripts/seed.py`, `tests/unit/test_seed.py`; no `.env` | `o09` |

The red `make check` stops at lint: ruff can't place `scripts.seed` as a
first-party module until it exists. `o04` runs the tests directly for the
intended failure.

`make -n seed` also prints the `.env` recipe because the worktree has no
`.env`; `-n` runs neither.

The override reads `.env` with `required: false`, like the `api` service,
so `config` runs without a `.env` and prints no key. `make seed` depends on
`.env`, so the file is there when the script runs.

## Outputs

### `o01-branch.txt`

````
$ git rev-parse --abbrev-ref HEAD
ticket/0053-make-seed-with-the-readme-example-data
(exit 0)

$ git log -1 --format=%h
0b8ae10
(exit 0)

$ git status --short
(exit 0)

$ ls -a .env 2>&1
ls: cannot access '.env': No such file or directory
(exit 2)

````

### `o02-config-before.txt`

````
$ make help
make help              List the targets
make build             Build the dev and runtime images
make env               Create .env with a random API key (never overwrites)
make up                Create .env if missing, build the api image and start the stack, waiting until opensearch, ollama and the api are healthy
make down              Stop the stack, keeping data
make clean             Stop the stack and delete all data and models
make logs              Follow the service logs
make ps                Show service status
make shell             Shell in the tools container
make lint              ruff check and ruff format --check
make format            ruff format
make typecheck         mypy in strict mode
make test-unit         Unit tests
make test-component    Component tests
make test-integration  Integration tests against a separate stack; Ollama models are kept in nevis-test-ollama-models
make check             lint, typecheck, unit and component tests, 90% coverage minimum
make lock              Regenerate uv.lock after changing pyproject.toml
make eval              One evaluation run (DOCUMENT_USES_EXPANSION, RUN) on a fresh nevis-eval stack
make eval-report       Tables from every evaluation run in EVAL_RESULTS (meta/evaluation/0047)
(exit 0)

$ make -n seed
make: *** No rule to make target 'seed'.  Stop.
(exit 2)

$ docker compose -f docker-compose.yml -f docker-compose.seed.yml config tools
open /mnt/f/Nevis-lanes/lane-a/docker-compose.seed.yml: no such file or directory
(exit 1)

````

### `o03-check-red.txt`

````
$ make check
docker compose run --rm tools ruff check
I001 [*] Import block is un-sorted or un-formatted
  --> tests/unit/test_seed.py:1:1
   |
 1 | / import json
 2 | | from collections.abc import Callable
 3 | | from pathlib import Path
 4 | |
 5 | | import httpx
 6 | | import pytest
 7 | |
 8 | | from scripts.seed import main
   | |_____________________________^
 9 |
10 |   SEED = {
   |
help: Organize imports
  |
6 | import pytest
  -
7 | from scripts.seed import main
  |

Found 1 error.
[*] 1 fixable with `--fix`.

make: *** [Makefile:67: lint] Error 1
(exit 2)

````

### `o04-pytest-red.txt`

````
$ docker compose run --rm tools pytest tests/unit/test_seed.py
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 0 items / 1 error

==================================== ERRORS ====================================
___________________ ERROR collecting tests/unit/test_seed.py ___________________
ImportError while importing test module '/app/tests/unit/test_seed.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_seed.py:8: in <module>
    from scripts.seed import main
E   ModuleNotFoundError: No module named 'scripts.seed'
=========================== short test summary info ============================
ERROR tests/unit/test_seed.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
=============================== 1 error in 1.10s ===============================

(exit 2)

````

### `o05-check-green.txt`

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
collected 1343 items / 81 deselected / 1262 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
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
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 84%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 85%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 91%]
tests/unit/test_seed.py ......                                           [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1551      0    272      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
================ 1262 passed, 81 deselected in 72.32s (0:01:12) ================
(exit 0)

````

### `o06-pytest-green.txt`

````
$ docker compose run --rm tools pytest tests/unit/test_seed.py -v
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /opt/venv/bin/python
cachedir: .pytest_cache
rootdir: /app
configfile: pyproject.toml
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 6 items

tests/unit/test_seed.py::test_clients_are_posted_in_file_order_then_documents_to_the_returned_ids PASSED [ 16%]
tests/unit/test_seed.py::test_every_request_carries_the_first_api_key PASSED [ 33%]
tests/unit/test_seed.py::test_each_created_body_is_printed_as_one_json_line PASSED [ 50%]
tests/unit/test_seed.py::test_a_conflict_on_a_client_stops_before_any_document PASSED [ 66%]
tests/unit/test_seed.py::test_a_failed_document_names_its_title_and_status_without_its_content PASSED [ 83%]
tests/unit/test_seed.py::test_the_seed_file_holds_what_the_readme_examples_need PASSED [100%]

============================== 6 passed in 0.77s ===============================
(exit 0)

````

### `o07-data-vs-smoke.txt`

````
$ docker compose run --rm -T tools python - < /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/l53/compare.py
smoke bodies: 7
clients equal: True
documents equal: True
(exit 0)

````

### `o08-config-after.txt`

````
$ make help
make help              List the targets
make build             Build the dev and runtime images
make env               Create .env with a random API key (never overwrites)
make up                Create .env if missing, build the api image and start the stack, waiting until opensearch, ollama and the api are healthy
make down              Stop the stack, keeping data
make clean             Stop the stack and delete all data and models
make seed              Load the README example clients and documents into the running stack
make logs              Follow the service logs
make ps                Show service status
make shell             Shell in the tools container
make lint              ruff check and ruff format --check
make format            ruff format
make typecheck         mypy in strict mode
make test-unit         Unit tests
make test-component    Component tests
make test-integration  Integration tests against a separate stack; Ollama models are kept in nevis-test-ollama-models
make check             lint, typecheck, unit and component tests, 90% coverage minimum
make lock              Regenerate uv.lock after changing pyproject.toml
make eval              One evaluation run (DOCUMENT_USES_EXPANSION, RUN) on a fresh nevis-eval stack
make eval-report       Tables from every evaluation run in EVAL_RESULTS (meta/evaluation/0047)
(exit 0)

$ make -n seed
key=$(docker compose run --rm -T tools python -c 'import secrets; print(secrets.token_hex(32))') && \
	sed "s/^API_KEYS=.*/API_KEYS=$key/" .env.example > .env
docker compose -f docker-compose.yml -f docker-compose.seed.yml run --rm tools python -m scripts.seed data/seed.json
(exit 0)

$ docker compose -f docker-compose.yml -f docker-compose.seed.yml config tools
name: nevis
services:
  tools:
    profiles:
      - tools
    build:
      context: /mnt/f/Nevis-lanes/lane-a
      dockerfile: Dockerfile
      target: dev
    environment:
      SEED_API_URL: http://api:8000
    image: nevis-search-api:dev
    networks:
      search: null
    volumes:
      - type: bind
        source: /mnt/f/Nevis-lanes/lane-a
        target: /app
        bind:
          create_host_path: true
networks:
  search:
    name: nevis_search
(exit 0)

$ docker compose config tools
name: nevis
services:
  tools:
    profiles:
      - tools
    build:
      context: /mnt/f/Nevis-lanes/lane-a
      dockerfile: Dockerfile
      target: dev
    image: nevis-search-api:dev
    networks:
      default: null
    volumes:
      - type: bind
        source: /mnt/f/Nevis-lanes/lane-a
        target: /app
        bind:
          create_host_path: true
networks:
  default:
    name: nevis_default
(exit 0)

````

### `o09-status.txt`

````
$ git status --short
 M Makefile
?? data/seed.json
?? docker-compose.seed.yml
?? scripts/seed.py
?? tests/unit/test_seed.py
(exit 0)

$ ls -a .env 2>&1
ls: cannot access '.env': No such file or directory
(exit 2)

````
