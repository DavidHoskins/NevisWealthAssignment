---
date: "2026-12-08T22:30:00+00:00"
type: validation
ticket: "0050"
---

# 0050: Per-Phrase Uses Chunks, Validation

Run in WSL Ubuntu on branch `ticket/0050-per-phrase-uses-chunks` (from
`master` `053b14e`), from scripts in
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\t50\`,
each run as `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`. Each script
sources `pre.sh`, which `cd`s to the repo and defines
`run() { printf '$ %s\n' "$1"; eval "$1" 2>&1; printf '(exit %s)\n\n' "$?"; }`.
Every WSL call exited 0. Each block below is the output file, copied
verbatim by `s13-validation.sh`. The API key is read from `.env` inside the
smoke script and shown as `<key>`; no output file holds it
(`smoke/19-log-check.txt`).

## Results

| Check | Expected | Got | Output |
|---|---|---|---|
| Branch | created from `053b14e` | created | `o01` |
| `make check`, tests first | red | lint error in a new test, then mypy (missing `uses_phrases`), then a collection error; with a stub raising `NotImplementedError`: 10 failed (8 `uses_phrases`, `save` body, 2 pipeline file) | `o02`–`o04`, `o06` |
| `make test-integration`, tests first | red | without the stub: collection error; with it: 6 failed (pipeline version ×2, per-phrase simulate, saved chunks, real-upload phrases, "address proof" with 0049's line) | `o05`, `o07` |
| `make check` after the code | pass | 1249 passed, 100% coverage | `o09`, `o11` |
| `make test-integration` after the code | pass | first 2 failed (two long-document tests still expected one uses chunk: a test fix, not code), then 81 passed | `o10`, `o12` |
| 3 × `make eval` into `meta/evaluation/0050`, `make eval-report` | runs complete | 25 of 25 uploads each; report written | `o21`–`o25` |
| Comparison with 0047 | numbers | see the notes | `o26` |
| `make clean`, `make up`, pipeline version | healthy, v3 | healthy, `/health` 200, version 3 with `addAll` | `o31` |
| 3 clients, 4 documents | `201` | `201` | `smoke/03`–`09` |
| `q=NevisWealth` | John Doe | John Doe only | `smoke/10` |
| `q=address proof` | the bill, if the model names the use | Mary Smith only: the bill's phrases were "Record of electricity usage", "billing details", "payment method" (best 0.277) | `smoke/11`, `20`, `22` |
| `q=utility bill` | Mary, then the bill | Mary, then the bill | `smoke/12` |
| `q=holiday in Portugal` | `[]` | `[]` | `smoke/13` |
| Logs | no PII, uses or query | none | `smoke/19` |
| Final `make check`, `git status`, stack | pass, running | 1249 passed; stack healthy | `o40` |

The red runs failed for the intended reasons: the integration failures are
the old pipeline version (2), the whole-line chunk where phrases were
expected, and "address proof" missing the bill seeded with 0049's line
("Record of payment, proof of address, billing information, utility
usage.") because the whole line scores under 0.45.

`o10`'s two failures came from the long-document tests in
`tests/integration/test_documents_repository.py`, which counted one uses
chunk (85 chunks; `chunks.pop() == USES`). The test's `USES` line now has
three phrases, so they were updated to count `PHRASES`; `o12` passes.

The dev stack was left running after `s11-cosine.sh` and `s12-final.sh`
(each starts with or follows `make up`); WSL may stop it once no `wsl`
session is open (0049, section 6), and `make up` brings it back with its
data. The final keep-alive is `s14-keep-up.sh` (`make up`, then `sleep`).

## Outputs

### `o01.txt`

````
$ git status --short --branch
## master
(exit 0)
$ git rev-parse --short HEAD
053b14e
(exit 0)
$ git switch -c ticket/0050-per-phrase-uses-chunks master
Switched to a new branch 'ticket/0050-per-phrase-uses-chunks'
(exit 0)
$ git branch --show-current
ticket/0050-per-phrase-uses-chunks
(exit 0)
````

### `o02-red-check.txt`

````
$ make check
docker compose run --rm tools ruff check
E501 Line too long (101 > 100)
   --> tests/unit/test_documents_repository.py:103:101
    |
101 |         ),
102 |         pytest.param("proof of identity", ["proof of identity"], id="one-phrase"),
103 |         pytest.param("proof of address, , ,. ,billing", ["proof of address", "billing"], id="empty"),
    |                                                                                                     ^
104 |         pytest.param(
105 |             "Proof of address, proof of payment, proof of address., PROOF OF PAYMENT",
    |

Found 1 error.

make: *** [Makefile:67: lint] Error 1
(exit 2)

````

### `o03-red-check.txt`

````
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
133 files already formatted
docker compose run --rm tools mypy
tests/unit/test_documents_repository.py:16: error: Module "app.repositories.documents" has no attribute "uses_phrases"  [attr-defined]
Found 1 error in 1 file (checked 129 source files)

make: *** [Makefile:74: typecheck] Error 1
(exit 2)

````

### `o04-red-unit.txt`

````
$ make test-unit
docker compose run --rm tools pytest -m unit
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1307 items / 1 error / 239 deselected / 1068 selected

==================================== ERRORS ====================================
___________ ERROR collecting tests/unit/test_documents_repository.py ___________
ImportError while importing test module '/app/tests/unit/test_documents_repository.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_documents_repository.py:16: in <module>
    from app.repositories.documents import Documents, OpenSearchDocuments, uses_phrases
E   ImportError: cannot import name 'uses_phrases' from 'app.repositories.documents' (/app/app/repositories/documents.py)
=========================== short test summary info ============================
ERROR tests/unit/test_documents_repository.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
======================= 239 deselected, 1 error in 5.11s =======================

make: *** [Makefile:77: test-unit] Error 2
(exit 2)

````

### `o05-red-integration.txt`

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
 Container nevis-test-ollama-1  Creating
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Starting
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
collected 1307 items / 1 error / 1226 deselected / 81 selected

==================================== ERRORS ====================================
___________ ERROR collecting tests/unit/test_documents_repository.py ___________
ImportError while importing test module '/app/tests/unit/test_documents_repository.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_documents_repository.py:16: in <module>
    from app.repositories.documents import Documents, OpenSearchDocuments, uses_phrases
E   ImportError: cannot import name 'uses_phrases' from 'app.repositories.documents' (/app/app/repositories/documents.py)
=========================== short test summary info ============================
ERROR tests/unit/test_documents_repository.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
====================== 1226 deselected, 1 error in 4.93s =======================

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
make: *** [Makefile:84: test-integration] Error 2
(exit 2)

````

### `o06-red-check-stub.txt`

````
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
133 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 129 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1330 items / 81 deselected / 1249 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ...............                        [  5%]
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
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 48%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 52%]
tests/unit/test_document_service.py ...................                  [ 53%]
tests/unit/test_documents_repository.py FFFFFFFF...............          [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ....................                           [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 67%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 68%]
tests/unit/test_pipelines.py F.F......                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 85%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 89%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

=================================== FAILURES ===================================
_____ test_save_creates_through_the_alias_with_wait_for_and_the_uses_line ______

    async def test_save_creates_through_the_alias_with_wait_for_and_the_uses_line() -> None:
        fake = FakeOpenSearch()
        saved = document()
    
        await repository(fake).save(saved, USES)
    
>       assert fake.calls == [
            {
                "index": "documents",
                "id": saved.id,
                "body": {
                    "id": saved.id,
                    "client_id": saved.client_id,
                    "title": TITLE,
                    "content": CONTENT,
                    "created_at": "2026-12-08T09:00:00Z",
                    "summary": "A summary.",
                    "uses": ["Proof of payment", "billing information"],
                },
                "params": {"refresh": "wait_for"},
            }
        ]
E       AssertionError: assert [{'index': 'd... 'wait_for'}}] == [{'index': 'd... 'wait_for'}}]
E         
E         At index 0 diff: {'index': 'documents', 'id': 'a402d5c9-b57f-48ea-845a-5627134080fe', 'body': {'id': 'a402d5c9-b57f-48ea-845a-5627134080fe', 'client_id': '753bc9a9-7e22-42d7-80df-b377dfc7e32c', 'title': 'Quarterly statement marker-7f3a', 'content': 'The supply rate rose marker-9c1d.', 'created_at': '2026-12-08T09:00:00Z', 'summary': 'A summary.', 'uses': 'Proof of payment, billing information'}, 'params': {'refresh': 'wait_for'}} != {'index': 'documents', 'id': 'a402d5c9-b57f-48ea-845a-5627134080fe', 'body': {'id': 'a402d5c9-b57f-48ea-845a-5627134080fe', 'client_id': '7...
E         
E         ...Full output truncated, use '-vv' to show

tests/unit/test_documents_repository.py:71: AssertionError
_________ test_the_uses_line_is_split_into_phrases[trailing-full-stop] _________

line = 'Record of payment, proof of address, billing information, utility usage.'
phrases = ['Record of payment', 'proof of address', 'billing information', 'utility usage']

    @pytest.mark.parametrize(
        ("line", "phrases"),
        [
            pytest.param(
                "Record of payment, proof of address, billing information, utility usage.",
                ["Record of payment", "proof of address", "billing information", "utility usage"],
                id="trailing-full-stop",
            ),
            pytest.param(
                "  proof of income ,proof of employment  ",
                ["proof of income", "proof of employment"],
                id="spaces",
            ),
            pytest.param("proof of identity", ["proof of identity"], id="one-phrase"),
            pytest.param("proof of address, , ,. ,billing", ["proof of address", "billing"], id="gaps"),
            pytest.param(
                "Proof of address, proof of payment, proof of address., PROOF OF PAYMENT",
                ["Proof of address", "proof of payment"],
                id="duplicates",
            ),
            pytest.param("a, b, c, d, e, f, g", ["a", "b", "c", "d", "e"], id="at-most-five"),
            pytest.param(" . ", [], id="nothing-left"),
        ],
    )
    def test_the_uses_line_is_split_into_phrases(line: str, phrases: list[str]) -> None:
>       assert uses_phrases(line) == phrases
               ^^^^^^^^^^^^^^^^^^

tests/unit/test_documents_repository.py:114: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

line = 'Record of payment, proof of address, billing information, utility usage.'

    def uses_phrases(line: str) -> list[str]:
>       raise NotImplementedError
E       NotImplementedError

app/repositories/documents.py:69: NotImplementedError
_______________ test_the_uses_line_is_split_into_phrases[spaces] _______________

line = '  proof of income ,proof of employment  '
phrases = ['proof of income', 'proof of employment']

    @pytest.mark.parametrize(
        ("line", "phrases"),
        [
            pytest.param(
                "Record of payment, proof of address, billing information, utility usage.",
                ["Record of payment", "proof of address", "billing information", "utility usage"],
                id="trailing-full-stop",
            ),
            pytest.param(
                "  proof of income ,proof of employment  ",
                ["proof of income", "proof of employment"],
                id="spaces",
            ),
            pytest.param("proof of identity", ["proof of identity"], id="one-phrase"),
            pytest.param("proof of address, , ,. ,billing", ["proof of address", "billing"], id="gaps"),
            pytest.param(
                "Proof of address, proof of payment, proof of address., PROOF OF PAYMENT",
                ["Proof of address", "proof of payment"],
                id="duplicates",
            ),
            pytest.param("a, b, c, d, e, f, g", ["a", "b", "c", "d", "e"], id="at-most-five"),
            pytest.param(" . ", [], id="nothing-left"),
        ],
    )
    def test_the_uses_line_is_split_into_phrases(line: str, phrases: list[str]) -> None:
>       assert uses_phrases(line) == phrases
               ^^^^^^^^^^^^^^^^^^

tests/unit/test_documents_repository.py:114: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

line = '  proof of income ,proof of employment  '

    def uses_phrases(line: str) -> list[str]:
>       raise NotImplementedError
E       NotImplementedError

app/repositories/documents.py:69: NotImplementedError
_____________ test_the_uses_line_is_split_into_phrases[one-phrase] _____________

line = 'proof of identity', phrases = ['proof of identity']

    @pytest.mark.parametrize(
        ("line", "phrases"),
        [
            pytest.param(
                "Record of payment, proof of address, billing information, utility usage.",
                ["Record of payment", "proof of address", "billing information", "utility usage"],
                id="trailing-full-stop",
            ),
            pytest.param(
                "  proof of income ,proof of employment  ",
                ["proof of income", "proof of employment"],
                id="spaces",
            ),
            pytest.param("proof of identity", ["proof of identity"], id="one-phrase"),
            pytest.param("proof of address, , ,. ,billing", ["proof of address", "billing"], id="gaps"),
            pytest.param(
                "Proof of address, proof of payment, proof of address., PROOF OF PAYMENT",
                ["Proof of address", "proof of payment"],
                id="duplicates",
            ),
            pytest.param("a, b, c, d, e, f, g", ["a", "b", "c", "d", "e"], id="at-most-five"),
            pytest.param(" . ", [], id="nothing-left"),
        ],
    )
    def test_the_uses_line_is_split_into_phrases(line: str, phrases: list[str]) -> None:
>       assert uses_phrases(line) == phrases
               ^^^^^^^^^^^^^^^^^^

tests/unit/test_documents_repository.py:114: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

line = 'proof of identity'

    def uses_phrases(line: str) -> list[str]:
>       raise NotImplementedError
E       NotImplementedError

app/repositories/documents.py:69: NotImplementedError
________________ test_the_uses_line_is_split_into_phrases[gaps] ________________

line = 'proof of address, , ,. ,billing'
phrases = ['proof of address', 'billing']

    @pytest.mark.parametrize(
        ("line", "phrases"),
        [
            pytest.param(
                "Record of payment, proof of address, billing information, utility usage.",
                ["Record of payment", "proof of address", "billing information", "utility usage"],
                id="trailing-full-stop",
            ),
            pytest.param(
                "  proof of income ,proof of employment  ",
                ["proof of income", "proof of employment"],
                id="spaces",
            ),
            pytest.param("proof of identity", ["proof of identity"], id="one-phrase"),
            pytest.param("proof of address, , ,. ,billing", ["proof of address", "billing"], id="gaps"),
            pytest.param(
                "Proof of address, proof of payment, proof of address., PROOF OF PAYMENT",
                ["Proof of address", "proof of payment"],
                id="duplicates",
            ),
            pytest.param("a, b, c, d, e, f, g", ["a", "b", "c", "d", "e"], id="at-most-five"),
            pytest.param(" . ", [], id="nothing-left"),
        ],
    )
    def test_the_uses_line_is_split_into_phrases(line: str, phrases: list[str]) -> None:
>       assert uses_phrases(line) == phrases
               ^^^^^^^^^^^^^^^^^^

tests/unit/test_documents_repository.py:114: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

line = 'proof of address, , ,. ,billing'

    def uses_phrases(line: str) -> list[str]:
>       raise NotImplementedError
E       NotImplementedError

app/repositories/documents.py:69: NotImplementedError
_____________ test_the_uses_line_is_split_into_phrases[duplicates] _____________

line = 'Proof of address, proof of payment, proof of address., PROOF OF PAYMENT'
phrases = ['Proof of address', 'proof of payment']

    @pytest.mark.parametrize(
        ("line", "phrases"),
        [
            pytest.param(
                "Record of payment, proof of address, billing information, utility usage.",
                ["Record of payment", "proof of address", "billing information", "utility usage"],
                id="trailing-full-stop",
            ),
            pytest.param(
                "  proof of income ,proof of employment  ",
                ["proof of income", "proof of employment"],
                id="spaces",
            ),
            pytest.param("proof of identity", ["proof of identity"], id="one-phrase"),
            pytest.param("proof of address, , ,. ,billing", ["proof of address", "billing"], id="gaps"),
            pytest.param(
                "Proof of address, proof of payment, proof of address., PROOF OF PAYMENT",
                ["Proof of address", "proof of payment"],
                id="duplicates",
            ),
            pytest.param("a, b, c, d, e, f, g", ["a", "b", "c", "d", "e"], id="at-most-five"),
            pytest.param(" . ", [], id="nothing-left"),
        ],
    )
    def test_the_uses_line_is_split_into_phrases(line: str, phrases: list[str]) -> None:
>       assert uses_phrases(line) == phrases
               ^^^^^^^^^^^^^^^^^^

tests/unit/test_documents_repository.py:114: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

line = 'Proof of address, proof of payment, proof of address., PROOF OF PAYMENT'

    def uses_phrases(line: str) -> list[str]:
>       raise NotImplementedError
E       NotImplementedError

app/repositories/documents.py:69: NotImplementedError
____________ test_the_uses_line_is_split_into_phrases[at-most-five] ____________

line = 'a, b, c, d, e, f, g', phrases = ['a', 'b', 'c', 'd', 'e']

    @pytest.mark.parametrize(
        ("line", "phrases"),
        [
            pytest.param(
                "Record of payment, proof of address, billing information, utility usage.",
                ["Record of payment", "proof of address", "billing information", "utility usage"],
                id="trailing-full-stop",
            ),
            pytest.param(
                "  proof of income ,proof of employment  ",
                ["proof of income", "proof of employment"],
                id="spaces",
            ),
            pytest.param("proof of identity", ["proof of identity"], id="one-phrase"),
            pytest.param("proof of address, , ,. ,billing", ["proof of address", "billing"], id="gaps"),
            pytest.param(
                "Proof of address, proof of payment, proof of address., PROOF OF PAYMENT",
                ["Proof of address", "proof of payment"],
                id="duplicates",
            ),
            pytest.param("a, b, c, d, e, f, g", ["a", "b", "c", "d", "e"], id="at-most-five"),
            pytest.param(" . ", [], id="nothing-left"),
        ],
    )
    def test_the_uses_line_is_split_into_phrases(line: str, phrases: list[str]) -> None:
>       assert uses_phrases(line) == phrases
               ^^^^^^^^^^^^^^^^^^

tests/unit/test_documents_repository.py:114: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

line = 'a, b, c, d, e, f, g'

    def uses_phrases(line: str) -> list[str]:
>       raise NotImplementedError
E       NotImplementedError

app/repositories/documents.py:69: NotImplementedError
____________ test_the_uses_line_is_split_into_phrases[nothing-left] ____________

line = ' . ', phrases = []

    @pytest.mark.parametrize(
        ("line", "phrases"),
        [
            pytest.param(
                "Record of payment, proof of address, billing information, utility usage.",
                ["Record of payment", "proof of address", "billing information", "utility usage"],
                id="trailing-full-stop",
            ),
            pytest.param(
                "  proof of income ,proof of employment  ",
                ["proof of income", "proof of employment"],
                id="spaces",
            ),
            pytest.param("proof of identity", ["proof of identity"], id="one-phrase"),
            pytest.param("proof of address, , ,. ,billing", ["proof of address", "billing"], id="gaps"),
            pytest.param(
                "Proof of address, proof of payment, proof of address., PROOF OF PAYMENT",
                ["Proof of address", "proof of payment"],
                id="duplicates",
            ),
            pytest.param("a, b, c, d, e, f, g", ["a", "b", "c", "d", "e"], id="at-most-five"),
            pytest.param(" . ", [], id="nothing-left"),
        ],
    )
    def test_the_uses_line_is_split_into_phrases(line: str, phrases: list[str]) -> None:
>       assert uses_phrases(line) == phrases
               ^^^^^^^^^^^^^^^^^^

tests/unit/test_documents_repository.py:114: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

line = ' . '

    def uses_phrases(line: str) -> list[str]:
>       raise NotImplementedError
E       NotImplementedError

app/repositories/documents.py:69: NotImplementedError
_______________ test_the_ingest_pipeline_file_follows_the_design _______________

    def test_the_ingest_pipeline_file_follows_the_design() -> None:
>       assert INGEST_PIPELINE.template() == {
            "description": "documents-ingest v3",
            "version": 3,
            "processors": [
                {"script": {"source": "ctx.embedding_source = ctx.title + '\n\n' + ctx.content"}},
                {
                    "text_chunking": {
                        "algorithm": {"fixed_token_length": {"token_limit": 150, "overlap_rate": 0.2}},
                        "field_map": {"embedding_source": "embedding_chunks"},
                    }
                },
                {
                    "script": {
                        "source": "if (ctx.uses != null) { ctx.embedding_chunks.addAll(ctx.uses) }"
                    }
                },
                {
                    "text_embedding": {
                        "model_id": "<MODEL_ID>",
                        "field_map": {"embedding_chunks": "embedding_chunks_vector"},
                    }
                },
                {"remove": {"field": "embedding_source"}},
            ],
        }
E       assert {'description...ng_source'}}]} == {'description...ng_source'}}]}
E         
E         Differing items:
E         {'version': 2} != {'version': 3}
E         {'description': 'documents-ingest v2'} != {'description': 'documents-ingest v3'}
E         {'processors': [{'script': {'source': "ctx.embedding_source = ctx.title + '\n\n' + ctx.content"}}, {'text_chunking': {...MODEL_ID>', 'field_map': {'embedding_chunks': 'embedding_chunks_vector'}}}, {'remove': {'field': 'embedding_source'}}]} != {'processors': [{'script': {'source': "ctx.embedding_source = ctx.title + '\n\n' + ctx.content"}}, {'text_chunking': {...MODEL_ID>', 'field_map': {'embedding_chunks': 'embedding_chunks_vector'}}}, {'remov...
E         
E         ...Full output truncated, use '-vv' to show

tests/unit/test_pipelines.py:13: AssertionError
__________ test_each_pipeline_file_is_named_after_its_version[ingest] __________

pipeline = Pipeline(name='documents-ingest', version=2, kind='ingest', processors='processors', processor='text_embedding', field='model_id')
version = 3

    @pytest.mark.parametrize(
        ("pipeline", "version"), [(INGEST_PIPELINE, 3), (SEARCH_PIPELINE, 1)], ids=["ingest", "search"]
    )
    def test_each_pipeline_file_is_named_after_its_version(pipeline: Pipeline, version: int) -> None:
>       assert pipeline.file.name == f"{pipeline.name}.v{version}.json"
E       AssertionError: assert 'documents-ingest.v2.json' == 'documents-ingest.v3.json'
E         
E         - documents-ingest.v3.json
E         ?                   ^
E         + documents-ingest.v2.json
E         ?                   ^

tests/unit/test_pipelines.py:63: AssertionError
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1554      0    266      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
=========================== short test summary info ============================
FAILED tests/unit/test_documents_repository.py::test_save_creates_through_the_alias_with_wait_for_and_the_uses_line
FAILED tests/unit/test_documents_repository.py::test_the_uses_line_is_split_into_phrases[trailing-full-stop]
FAILED tests/unit/test_documents_repository.py::test_the_uses_line_is_split_into_phrases[spaces]
FAILED tests/unit/test_documents_repository.py::test_the_uses_line_is_split_into_phrases[one-phrase]
FAILED tests/unit/test_documents_repository.py::test_the_uses_line_is_split_into_phrases[gaps]
FAILED tests/unit/test_documents_repository.py::test_the_uses_line_is_split_into_phrases[duplicates]
FAILED tests/unit/test_documents_repository.py::test_the_uses_line_is_split_into_phrases[at-most-five]
FAILED tests/unit/test_documents_repository.py::test_the_uses_line_is_split_into_phrases[nothing-left]
FAILED tests/unit/test_pipelines.py::test_the_ingest_pipeline_file_follows_the_design
FAILED tests/unit/test_pipelines.py::test_each_pipeline_file_is_named_after_its_version[ingest]
=============== 10 failed, 1239 passed, 81 deselected in 42.13s ================

make: *** [Makefile:89: check] Error 1
(exit 2)

````

### `o07-red-integration-stub.txt`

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
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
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
collected 1330 items / 1249 deselected / 81 selected

tests/integration/test_client_mapping.py ...................             [ 23%]
tests/integration/test_clients.py ..                                     [ 25%]
tests/integration/test_documents.py .F.                                  [ 29%]
tests/integration/test_documents_repository.py .F.....                   [ 38%]
tests/integration/test_embedding_model.py ..                             [ 40%]
tests/integration/test_health.py .                                       [ 41%]
tests/integration/test_indices.py ..........                             [ 54%]
tests/integration/test_pipelines.py FF.F                                 [ 59%]
tests/integration/test_radial_search.py .                                [ 60%]
tests/integration/test_repositories.py ............                      [ 75%]
tests/integration/test_search.py ........F.                              [ 87%]
tests/integration/test_stack.py ..                                       [ 90%]
tests/integration/test_startup_check.py ..                               [ 92%]
tests/integration/test_summarizer.py ...                                 [ 96%]
tests/integration/test_summary_model.py ...                              [100%]

=================================== FAILURES ===================================
___ test_an_uploaded_bill_gets_its_uses_phrases_embedded_as_its_last_chunks ____

api = <httpx.AsyncClient object at 0x75d0559d5640>
opensearch = <AsyncOpenSearch([{'host': 'opensearch', 'port': 9200}])>

    async def test_an_uploaded_bill_gets_its_uses_phrases_embedded_as_its_last_chunks(
        api: httpx.AsyncClient, opensearch: AsyncOpenSearch
    ) -> None:
        client_id = await new_client(api)
    
        response = await api.post(
            f"/clients/{client_id}/documents", json={"title": BILL_TITLE, "content": BILL_CONTENT}
        )
    
        assert response.status_code == 201, response.text
        created = response.json()
        assert "uses" not in created
        source = (await opensearch.get(index="documents", id=created["id"]))["_source"]
        uses = source["uses"]
>       assert 1 <= len(uses) <= 5
E       AssertionError: assert 55 <= 5
E        +  where 55 = len('Proof of payment, proof of address, billing information')

tests/integration/test_documents.py:98: AssertionError
______ test_a_saved_document_has_chunks_and_vectors_and_is_found_at_once _______

opensearch = <AsyncOpenSearch([{'host': 'opensearch', 'port': 9200}])>
documents = <app.repositories.documents.OpenSearchDocuments object at 0x75d056c5a510>

    async def test_a_saved_document_has_chunks_and_vectors_and_is_found_at_once(
        opensearch: AsyncOpenSearch, documents: OpenSearchDocuments
    ) -> None:
        saved = document()
    
        await documents.save(saved, USES)
    
        found = await opensearch.search(
            index="documents", body={"query": {"term": {"client_id": saved.client_id}}}
        )
        assert [hit["_id"] for hit in found["hits"]["hits"]] == [saved.id]
        source = await source_of(opensearch, saved)
        chunks = assert_embedded(source)
>       assert chunks == [f"{saved.title}\n\n{saved.content}", *PHRASES]
E       AssertionError: assert ['Quarterly e... of address.'] == ['Quarterly e...f of address']
E         
E         At index 1 diff: 'Proof of payment, record of energy charges, proof of address.' != 'Proof of payment'
E         Right contains 2 more items, first extra item: 'record of energy charges'
E         Use -v to get more diff

tests/integration/test_documents_repository.py:81: AssertionError
_ test_an_empty_cluster_gets_both_pipelines_at_their_versions_with_the_deployed_model _

opensearch = <AsyncOpenSearch([{'host': 'opensearch', 'port': 9200}])>
run_steps = <function run_steps.<locals>.run at 0x75d056b3d080>
caplog = <_pytest.logging.LogCaptureFixture object at 0x75d0559bc3b0>

    @pytest.mark.usefixtures("without_the_pipelines")
    async def test_an_empty_cluster_gets_both_pipelines_at_their_versions_with_the_deployed_model(
        opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.INFO, logger=BOOTSTRAP)
    
        model_id = await deployed_model_id(run_steps)
    
        ingest, search = await stored(opensearch)
>       assert ingest["version"] == 3
E       assert 2 == 3

tests/integration/test_pipelines.py:41: AssertionError
------------------------------ Captured log call -------------------------------
INFO     app.bootstrap.steps.cluster:cluster.py:17 Waiting up to 120.0 s for OpenSearch to report yellow or green
INFO     app.bootstrap.steps.cluster:cluster.py:28 OpenSearch cluster is green
INFO     app.bootstrap.steps.cluster:cluster.py:49 Cluster setting plugins.ml_commons.only_run_on_ml_node is already false
INFO     app.bootstrap.steps.cluster:cluster.py:47 Set cluster setting action.auto_create_index to -client-emails*,-clients*,-documents*,+*
INFO     app.bootstrap.steps.embedding_model:embedding_model.py:65 Embedding model Doz8VqIB2z91_8SF2zRV is deployed
WARNING  opensearch:base.py:280 GET http://opensearch:9200/_ingest/pipeline/documents-ingest [status:404 request:0.001s]
INFO     app.bootstrap.steps.pipelines:pipelines.py:29 Created ingest pipeline documents-ingest version 2 with model Doz8VqIB2z91_8SF2zRV
WARNING  opensearch:base.py:280 GET http://opensearch:9200/_search/pipeline/documents-hybrid [status:404 request:0.001s]
INFO     app.bootstrap.steps.pipelines:pipelines.py:29 Created search pipeline documents-hybrid version 1 with model Doz8VqIB2z91_8SF2zRV
INFO     app.bootstrap.steps.indices:indices.py:51 Found index client-emails-v1 behind alias client-emails at schema version 1
INFO     app.bootstrap.steps.indices:indices.py:51 Found index clients-v1 behind alias clients at schema version 1
INFO     app.bootstrap.steps.indices:indices.py:51 Found index documents-v2 behind alias documents at schema version 2
INFO     app.bootstrap.runner:runner.py:95 Startup check passed
______________ test_a_second_run_leaves_both_pipelines_untouched _______________

opensearch = <AsyncOpenSearch([{'host': 'opensearch', 'port': 9200}])>
run_steps = <function run_steps.<locals>.run at 0x75d056b3d760>
caplog = <_pytest.logging.LogCaptureFixture object at 0x75d05597e090>

    async def test_a_second_run_leaves_both_pipelines_untouched(
        opensearch: AsyncOpenSearch, run_steps: RunSteps, caplog: pytest.LogCaptureFixture
    ) -> None:
        await run_steps()
        before = await stored(opensearch)
        caplog.set_level(logging.INFO, logger=BOOTSTRAP)
        caplog.clear()
    
        model_id = await deployed_model_id(run_steps)
    
        assert await stored(opensearch) == before
        logged = messages(caplog)
>       assert f"Found ingest pipeline {INGEST} at version 3 with model {model_id}" in logged
E       AssertionError: assert 'Found ingest pipeline documents-ingest at version 3 with model Doz8VqIB2z91_8SF2zRV' in ['Waiting up to 120.0 s for OpenSearch to report yellow or green', 'OpenSearch cluster is green', 'Cluster setting plu...B2z91_8SF2zRV is deployed', 'Found ingest pipeline documents-ingest at version 2 with model Doz8VqIB2z91_8SF2zRV', ...]

tests/integration/test_pipelines.py:66: AssertionError
------------------------------ Captured log call -------------------------------
INFO     app.bootstrap.steps.cluster:cluster.py:17 Waiting up to 120.0 s for OpenSearch to report yellow or green
INFO     app.bootstrap.steps.cluster:cluster.py:28 OpenSearch cluster is green
INFO     app.bootstrap.steps.cluster:cluster.py:49 Cluster setting plugins.ml_commons.only_run_on_ml_node is already false
INFO     app.bootstrap.steps.cluster:cluster.py:49 Cluster setting action.auto_create_index is already -client-emails*,-clients*,-documents*,+*
INFO     app.bootstrap.steps.embedding_model:embedding_model.py:65 Embedding model Doz8VqIB2z91_8SF2zRV is deployed
INFO     app.bootstrap.steps.pipelines:pipelines.py:46 Found ingest pipeline documents-ingest at version 2 with model Doz8VqIB2z91_8SF2zRV
INFO     app.bootstrap.steps.pipelines:pipelines.py:46 Found search pipeline documents-hybrid at version 1 with model Doz8VqIB2z91_8SF2zRV
INFO     app.bootstrap.steps.indices:indices.py:51 Found index client-emails-v1 behind alias client-emails at schema version 1
INFO     app.bootstrap.steps.indices:indices.py:51 Found index clients-v1 behind alias clients at schema version 1
INFO     app.bootstrap.steps.indices:indices.py:51 Found index documents-v2 behind alias documents at schema version 2
INFO     app.bootstrap.runner:runner.py:95 Startup check passed
______ test_the_ingest_pipeline_embeds_each_uses_phrase_as_one_more_chunk ______

opensearch = <AsyncOpenSearch([{'host': 'opensearch', 'port': 9200}])>
run_steps = <function run_steps.<locals>.run at 0x75d05598d300>

    async def test_the_ingest_pipeline_embeds_each_uses_phrase_as_one_more_chunk(
        opensearch: AsyncOpenSearch, run_steps: RunSteps
    ) -> None:
        await run_steps()
        content = " ".join(WORDS[i % len(WORDS)] for i in range(400))
        uses = ["Proof of payment", "proof of address", "billing information"]
    
        result = await opensearch.ingest.simulate(
            id=INGEST, body={"docs": [{"_source": {"title": TITLE, "content": content, "uses": uses}}]}
        )
    
>       source = result["docs"][0]["doc"]["_source"]
                 ^^^^^^^^^^^^^^^^^^^^^^^^
E       KeyError: 'doc'

tests/integration/test_pipelines.py:104: KeyError
___ test_address_proof_returns_the_bill_through_one_phrase_of_its_uses_line ____

http = <httpx.AsyncClient object at 0x75d05592e540>

    async def test_address_proof_returns_the_bill_through_one_phrase_of_its_uses_line(
        http: httpx.AsyncClient,
    ) -> None:
        items = await search(http, "address proof")
    
>       assert ids(items, "document") == [BILL.id]
E       AssertionError: assert [] == ['a9828450-4d...2fa742d420e4']
E         
E         Right contains one more item: 'a9828450-4d79-4254-a929-2fa742d420e4'
E         Use -v to get more diff

tests/integration/test_search.py:135: AssertionError
------------------------------ Captured log setup ------------------------------
WARNING  opensearch:base.py:280 GET http://opensearch:9200/client-emails [status:404 request:0.001s]
WARNING  opensearch:base.py:280 GET http://opensearch:9200/clients [status:404 request:0.001s]
WARNING  opensearch:base.py:280 GET http://opensearch:9200/documents [status:404 request:0.001s]
=========================== short test summary info ============================
FAILED tests/integration/test_documents.py::test_an_uploaded_bill_gets_its_uses_phrases_embedded_as_its_last_chunks
FAILED tests/integration/test_documents_repository.py::test_a_saved_document_has_chunks_and_vectors_and_is_found_at_once
FAILED tests/integration/test_pipelines.py::test_an_empty_cluster_gets_both_pipelines_at_their_versions_with_the_deployed_model
FAILED tests/integration/test_pipelines.py::test_a_second_run_leaves_both_pipelines_untouched
FAILED tests/integration/test_pipelines.py::test_the_ingest_pipeline_embeds_each_uses_phrase_as_one_more_chunk
FAILED tests/integration/test_search.py::test_address_proof_returns_the_bill_through_one_phrase_of_its_uses_line
========== 6 failed, 75 passed, 1249 deselected in 149.81s (0:02:29) ===========

 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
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
make: *** [Makefile:84: test-integration] Error 1
(exit 2)

````

### `o08-rm-v2.txt`

````
$ rm app/bootstrap/resources/pipelines/documents-ingest.v2.json && ls app/bootstrap/resources/pipelines
documents-hybrid.v1.json
documents-ingest.v3.json
(exit 0)

````

### `o09-green-check.txt`

````
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
133 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 129 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1330 items / 81 deselected / 1249 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ...............                        [  5%]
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
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 48%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 52%]
tests/unit/test_document_service.py ...................                  [ 53%]
tests/unit/test_documents_repository.py .......................          [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ....................                           [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 67%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 68%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 85%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 89%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1560      0    270      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1249 passed, 81 deselected in 41.32s =====================
(exit 0)

````

### `o10-green-integration.txt`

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
 Container nevis-test-ollama-1  Creating
 Container nevis-test-opensearch-1  Creating
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Starting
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
collected 1330 items / 1249 deselected / 81 selected

tests/integration/test_client_mapping.py ...................             [ 23%]
tests/integration/test_clients.py ..                                     [ 25%]
tests/integration/test_documents.py ...                                  [ 29%]
tests/integration/test_documents_repository.py ...FF..                   [ 38%]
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

=================================== FAILURES ===================================
___ test_title_and_content_at_their_maximums_in_one_letter_words_are_stored ____

opensearch = <AsyncOpenSearch([{'host': 'opensearch', 'port': 9200}])>
documents = <app.repositories.documents.OpenSearchDocuments object at 0x7771864facf0>

    async def test_title_and_content_at_their_maximums_in_one_letter_words_are_stored(
        opensearch: AsyncOpenSearch, documents: OpenSearchDocuments
    ) -> None:
        saved = document(one_letter_words(200), one_letter_words(20000))
        assert (len(saved.title), len(saved.content)) == (199, 19999)
    
        await documents.save(saved, USES)
    
        chunks = assert_embedded(await source_of(opensearch, saved))
>       assert len(chunks) == 85
E       AssertionError: assert 87 == 85
E        +  where 87 = len(['a b c d e f g h i j a b c d e f g h i j a b c d e f g h i j a b c d e f g h i j a b c d e f g h i j a b c d e f g h ...e f g h i j a b c d e f g h i j a b c d e f g h i j a b c d e f g h i j a b c d e f g h i j a b c d e f g h i j ', ...])

tests/integration/test_documents_repository.py:109: AssertionError
_ test_title_and_content_at_their_maximums_in_cjk_are_stored_with_the_tail_folded _

opensearch = <AsyncOpenSearch([{'host': 'opensearch', 'port': 9200}])>
documents = <app.repositories.documents.OpenSearchDocuments object at 0x7771864f9580>

    async def test_title_and_content_at_their_maximums_in_cjk_are_stored_with_the_tail_folded(
        opensearch: AsyncOpenSearch, documents: OpenSearchDocuments
    ) -> None:
        saved = document(cjk(200), cjk(20000))
    
        await documents.save(saved, USES)
    
        chunks = assert_embedded(await source_of(opensearch, saved))
>       assert chunks.pop() == USES
E       AssertionError: assert 'proof of address' == 'Proof of pay...f of address.'
E         
E         - Proof of payment, record of energy charges, proof of address.
E         + proof of address

tests/integration/test_documents_repository.py:121: AssertionError
=========================== short test summary info ============================
FAILED tests/integration/test_documents_repository.py::test_title_and_content_at_their_maximums_in_one_letter_words_are_stored
FAILED tests/integration/test_documents_repository.py::test_title_and_content_at_their_maximums_in_cjk_are_stored_with_the_tail_folded
========== 2 failed, 79 passed, 1249 deselected in 154.80s (0:02:34) ===========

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
make: *** [Makefile:84: test-integration] Error 1
(exit 2)

````

### `o11-green-check-2.txt`

````
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
133 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 129 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1330 items / 81 deselected / 1249 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ...............                        [  5%]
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
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 48%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 52%]
tests/unit/test_document_service.py ...................                  [ 53%]
tests/unit/test_documents_repository.py .......................          [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ....................                           [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 67%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 68%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 85%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 89%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1560      0    270      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1249 passed, 81 deselected in 41.80s =====================
(exit 0)

````

### `o12-green-integration-2.txt`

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
 Container nevis-test-ollama-1  Created
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-opensearch-1  Starting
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
collected 1330 items / 1249 deselected / 81 selected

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

=============== 81 passed, 1249 deselected in 149.33s (0:02:29) ================
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopping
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

````

### `o21-eval-run1.txt`

````
$ make eval DOCUMENT_USES_EXPANSION=true RUN=1 EVAL_RESULTS=meta/evaluation/0050 2>&1 | grep -vE '^#[0-9]+ |^ *$|Container |Network |Volume '; echo "make status ${PIPESTATUS[0]}"
docker volume create nevis-test-ollama-models >/dev/null
mkdir -p meta/evaluation/0050/minilm-uses-true-run1
docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v
DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml up -d --build --wait api && { \
	bash scripts/evaluation/memory.sh nevis-eval meta/evaluation/0050/minilm-uses-true-run1/memory.tsv & sampler=$!; \
	DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml run --rm tools python -m scripts.evaluation.run meta/evaluation/0050/minilm-uses-true-run1 0; \
	status=$?; kill $sampler; }; \
	status=${status:-1}; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml logs --no-color --no-log-prefix api > meta/evaluation/0050/minilm-uses-true-run1/api.log; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v; exit $status
 api  Built
0001 attempt 1 status 201 wall 7.259
0002 attempt 1 status 201 wall 7.018
0003 attempt 1 status 201 wall 4.016
0004 attempt 1 status 201 wall 4.016
0005 attempt 1 status 201 wall 5.016
0006 attempt 1 status 201 wall 7.017
0007 attempt 1 status 201 wall 8.019
0008 attempt 1 status 201 wall 6.017
0009 attempt 1 status 201 wall 7.017
0010 attempt 1 status 201 wall 6.021
0011 attempt 1 status 201 wall 7.215
0012 attempt 1 status 201 wall 7.022
0013 attempt 1 status 201 wall 7.021
0014 attempt 1 status 201 wall 6.022
0015 attempt 1 status 201 wall 4.018
0016 attempt 1 status 201 wall 7.017
0017 attempt 1 status 201 wall 6.016
0018 attempt 1 status 201 wall 4.015
0019 attempt 1 status 201 wall 4.015
0020 attempt 1 status 201 wall 6.048
0021 attempt 1 status 201 wall 7.016
0022 attempt 1 status 201 wall 6.016
0023 attempt 1 status 201 wall 5.016
0024 attempt 1 status 201 wall 6.017
0025 attempt 1 status 201 wall 7.014
index ['documents-v2'] uploaded 25 of 25
default threshold 0.45 tuned Tuned(threshold=0.564, errors=33, margin=0.0053)
warm /search ms [25.8, 23.6, 24.3, 24.7, 23.9, 24.7, 24.4, 23.2, 24.7, 24.8] median 24.549999999999997
make status 0
(exit 0)

````

### `o22-eval-run2.txt`

````
$ make eval DOCUMENT_USES_EXPANSION=true RUN=2 EVAL_RESULTS=meta/evaluation/0050 2>&1 | grep -vE '^#[0-9]+ |^ *$|Container |Network |Volume '; echo "make status ${PIPESTATUS[0]}"
docker volume create nevis-test-ollama-models >/dev/null
mkdir -p meta/evaluation/0050/minilm-uses-true-run2
docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v
DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml up -d --build --wait api && { \
	bash scripts/evaluation/memory.sh nevis-eval meta/evaluation/0050/minilm-uses-true-run2/memory.tsv & sampler=$!; \
	DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml run --rm tools python -m scripts.evaluation.run meta/evaluation/0050/minilm-uses-true-run2 0; \
	status=$?; kill $sampler; }; \
	status=${status:-1}; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml logs --no-color --no-log-prefix api > meta/evaluation/0050/minilm-uses-true-run2/api.log; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v; exit $status
 api  Built
0001 attempt 1 status 201 wall 7.228
0002 attempt 1 status 201 wall 6.019
0003 attempt 1 status 201 wall 4.017
0004 attempt 1 status 201 wall 4.018
0005 attempt 1 status 201 wall 5.017
0006 attempt 1 status 201 wall 8.018
0007 attempt 1 status 201 wall 6.017
0008 attempt 1 status 201 wall 6.019
0009 attempt 1 status 201 wall 6.017
0010 attempt 1 status 201 wall 6.029
0011 attempt 1 status 201 wall 7.185
0012 attempt 1 status 201 wall 8.021
0013 attempt 1 status 201 wall 7.019
0014 attempt 1 status 201 wall 4.016
0015 attempt 1 status 201 wall 5.017
0016 attempt 1 status 201 wall 7.02
0017 attempt 1 status 201 wall 6.017
0018 attempt 1 status 201 wall 4.019
0019 attempt 1 status 201 wall 4.016
0020 attempt 1 status 201 wall 6.05
0021 attempt 1 status 201 wall 6.016
0022 attempt 1 status 201 wall 6.016
0023 attempt 1 status 201 wall 5.016
0024 attempt 1 status 201 wall 5.016
0025 attempt 1 status 201 wall 8.017
index ['documents-v2'] uploaded 25 of 25
default threshold 0.45 tuned Tuned(threshold=0.564, errors=36, margin=0.0053)
warm /search ms [27.4, 24.8, 24.9, 23.9, 24.2, 23.6, 23.3, 24.1, 26.7, 24.9] median 24.5
make status 0
(exit 0)

````

### `o23-eval-run3.txt`

````
$ make eval DOCUMENT_USES_EXPANSION=true RUN=3 EVAL_RESULTS=meta/evaluation/0050 2>&1 | grep -vE '^#[0-9]+ |^ *$|Container |Network |Volume '; echo "make status ${PIPESTATUS[0]}"
docker volume create nevis-test-ollama-models >/dev/null
mkdir -p meta/evaluation/0050/minilm-uses-true-run3
docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v
DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml up -d --build --wait api && { \
	bash scripts/evaluation/memory.sh nevis-eval meta/evaluation/0050/minilm-uses-true-run3/memory.tsv & sampler=$!; \
	DOCUMENT_USES_EXPANSION=true docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml run --rm tools python -m scripts.evaluation.run meta/evaluation/0050/minilm-uses-true-run3 0; \
	status=$?; kill $sampler; }; \
	status=${status:-1}; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml logs --no-color --no-log-prefix api > meta/evaluation/0050/minilm-uses-true-run3/api.log; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v; exit $status
 api  Built
0001 attempt 1 status 201 wall 7.225
0002 attempt 1 status 201 wall 6.018
0003 attempt 1 status 201 wall 4.018
0004 attempt 1 status 201 wall 4.017
0005 attempt 1 status 201 wall 5.016
0006 attempt 1 status 201 wall 8.018
0007 attempt 1 status 201 wall 6.018
0008 attempt 1 status 201 wall 6.017
0009 attempt 1 status 201 wall 6.018
0010 attempt 1 status 201 wall 8.022
0011 attempt 1 status 201 wall 6.14
0012 attempt 1 status 201 wall 8.019
0013 attempt 1 status 201 wall 8.018
0014 attempt 1 status 201 wall 4.014
0015 attempt 1 status 201 wall 4.017
0016 attempt 1 status 201 wall 8.02
0017 attempt 1 status 201 wall 6.016
0018 attempt 1 status 201 wall 5.017
0019 attempt 1 status 201 wall 5.017
0020 attempt 1 status 201 wall 5.083
0021 attempt 1 status 201 wall 5.017
0022 attempt 1 status 201 wall 6.017
0023 attempt 1 status 201 wall 7.016
0024 attempt 1 status 201 wall 6.017
0025 attempt 1 status 201 wall 8.018
index ['documents-v2'] uploaded 25 of 25
default threshold 0.45 tuned Tuned(threshold=0.569, errors=35, margin=0.0003)
warm /search ms [26.1, 23.8, 25.8, 25.7, 24.2, 24.8, 23.1, 24.1, 27.1, 26.3] median 25.25
make status 0
(exit 0)

````

### `o24-eval-report.txt`

````
$ make eval-report EVAL_RESULTS=meta/evaluation/0050
docker compose run --rm tools python -m scripts.evaluation.report meta/evaluation/0050
## Quality

| Run | Default T | Errors at T (of judged) | Brief-example errors | Gap (lowest rel - highest irr) | Tuned T, errors, margin | Tuned on 0022's five -> errors on new |
|---|---|---|---|---|---|---|
| minilm-uses-true-run1 | 0.45 | 62 of 526 | 4 | 0.2807 - 1.0000 = -0.7193 | 0.564, 33, 0.0053 | 0.5636 (5 on 0022's) -> 28 of 418 |
| minilm-uses-true-run2 | 0.45 | 66 of 526 | 5 | 0.2391 - 1.0000 = -0.7609 | 0.564, 36, 0.0053 | 0.5636 (8 on 0022's) -> 28 of 418 |
| minilm-uses-true-run3 | 0.45 | 60 of 526 | 4 | 0.2261 - 1.0000 = -0.7739 | 0.569, 35, 0.0003 | 0.5593 (6 on 0022's) -> 31 of 418 |

## Latency

| Run | Uploads ok | Upload wall s (median / p90 / max) | summary_seconds | uses_seconds | save_seconds | Warm /search ms (median of 10) |
|---|---|---|---|---|---|---|
| minilm-uses-true-run1 | 25 of 25 | 6.02 / 7.21 / 8.02 | 4.12 / 5.42 / 5.78 | 1.13 / 1.85 / 2.42 | 0.540 / 1.046 / 1.129 | 24.5 |
| minilm-uses-true-run2 | 25 of 25 | 6.02 / 8.02 / 8.02 | 4.03 / 5.72 / 5.86 | 1.17 / 1.77 / 2.70 | 0.560 / 1.040 / 1.186 | 24.5 |
| minilm-uses-true-run3 | 25 of 25 | 6.02 / 8.02 / 8.02 | 4.06 / 5.74 / 5.87 | 1.14 / 1.77 / 1.87 | 0.737 / 1.085 / 1.189 | 25.2 |

## Memory (MiB, docker stats: last in phase (peak in phase))

| Run | ollama-1 idle | ollama-1 after_ingest | ollama-1 search | opensearch-1 idle | opensearch-1 after_ingest | opensearch-1 search |
|---|---|---|---|---|---|---|
| minilm-uses-true-run1 | 116 (116) | 1676 (1677) | 1676 (1676) | 3049 (3049) | 3249 (3249) | 3288 (3288) |
| minilm-uses-true-run2 | 116 (117) | 1673 (1673) | 1673 (1673) | 3065 (3065) | 3246 (3246) | 3301 (3302) |
| minilm-uses-true-run3 | 179 (179) | 1671 (1672) | 1671 (1671) | 3032 (3032) | 3197 (3197) | 3297 (3298) |

## Gap per query (lowest relevant - highest irrelevant)

| Query | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| address proof | -0.6471 | -0.6710 | -0.6621 |
| utility bill | 0.0703 | 0.0703 | 0.0703 |
| proof of address | -0.7013 | -0.6672 | -0.6869 |
| proof of residence | -0.1270 | -0.3302 | -0.2863 |
| proof of income | -0.5094 | -0.5094 | -0.5094 |
| evidence of earnings | -0.0089 | 0.0000 | 0.0000 |
| salary | -0.1161 | -0.0693 | 0.0000 |
| proof of identity | -0.5999 | -0.5999 | -0.5999 |
| identity document | -0.0191 | -0.0256 | -0.0779 |
| source of wealth | -0.1595 | -0.1595 | -0.2142 |
| tax document | 0.0409 | -0.1400 | 0.0898 |
| insurance cover | 0.5327 | 0.1474 | 0.1727 |
| bank statement | 0.0203 | 0.0203 | 0.0095 |
| electricity bill | 0.1413 | 0.1413 | 0.1413 |
| pension | 0.1349 | 0.1408 | 0.1508 |
| property sale | 0.2306 | 0.0748 | 0.2705 |
| rental agreement | 0.1959 | 0.2633 | 0.2909 |
| investment performance | 0.3080 | 0.2737 | 0.4129 |
| vehicle maintenance | 0.3598 | 0.1116 | 0.3598 |

## Documents returned at the default threshold, GET /search

| Query | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| address proof | 0001 0023 0017 0007 0003 0014 0013 0008 0011 | 0003 0007 0017 0012 0023 0011 0014 0006 0013 0008 | 0007 0006 0001 0023 0003 0014 0008 0013 0011 |
| utility bill | 0001 0017 | 0001 0017 0018 | 0001 0017 |
| NevisWealth | none | none | none |
| cryptocurrency mining rig | none | none | none |
| holiday in Portugal | none | none | none |

## Documents returned at the tuned threshold, the app's document query

| Query | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| address proof | 0001 0023 0017 0007 0003 0014 | 0003 0007 0017 0012 0023 0011 0014 | 0007 0006 0001 0023 0003 0014 |
| utility bill | 0001 | 0001 | 0001 |
| NevisWealth | none | none | none |
| cryptocurrency mining rig | none | none | none |
| holiday in Portugal | none | none | none |

## Errors

- **minilm-uses-true-run1** at 0.45: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.3005); address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4541); address proof -> 0013 Annual pension statement 2025 (irrelevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.2987); proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4777); proof of address -> 0012 Mortgage offer (irrelevant, 0.4572); proof of address -> 0013 Annual pension statement 2025 (irrelevant, 0.4777); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of address -> 0024 Theatre booking confirmation (irrelevant, 0.4701); proof of residence -> 0006 Assured shorthold tenancy agreement (relevant, 0.4424); proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.5505); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5505); proof of residence -> 0013 Annual pension statement 2025 (irrelevant, 0.5505); proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5008); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of residence -> 0024 Theatre booking confirmation (irrelevant, 0.5171); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4527); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5528); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); proof of income -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4778); evidence of earnings -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5419); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6480); evidence of earnings -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4793); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0013 Annual pension statement 2025 (irrelevant, 0.5027); proof of identity -> 0001 Electricity bill, March 2026 (irrelevant, 0.4595); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 0.4595); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0007 Current account statement, February 2026 (irrelevant, 1.0000); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 0.4577); proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4562); proof of identity -> 0017 Gas bill, January 2026 (irrelevant, 0.4595); proof of identity -> 0023 Gym membership confirmation (irrelevant, 0.5545); proof of identity -> 0024 Theatre booking confirmation (irrelevant, 0.4595); identity document -> 0007 Current account statement, February 2026 (irrelevant, 0.4760); identity document -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3656); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0004 Passport scan (irrelevant, 0.4926); tax document -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.5587); bank statement -> 0001 Electricity bill, March 2026 (irrelevant, 0.5493); bank statement -> 0003 Council tax bill 2026/27 (irrelevant, 0.5493); bank statement -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5579); bank statement -> 0012 Mortgage offer (irrelevant, 0.4944); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5493); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5536); bank statement -> 0021 Car service invoice (irrelevant, 0.4895); bank statement -> 0023 Gym membership confirmation (irrelevant, 0.5493); bank statement -> 0024 Theatre booking confirmation (irrelevant, 0.5493); electricity bill -> 0017 Gas bill, January 2026 (irrelevant, 0.4865)
  - at the tuned 0.564: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.3005); address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.2987); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0006 Assured shorthold tenancy agreement (relevant, 0.4424); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6480); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0007 Current account statement, February 2026 (irrelevant, 1.0000); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0004 Passport scan (relevant, 0.4569); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3656); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)
  - new 20 at 0022's tuned 0.5636: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.3005); address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.2987); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0006 Assured shorthold tenancy agreement (relevant, 0.4424); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6480); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0007 Current account statement, February 2026 (irrelevant, 1.0000); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3656); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)
- **minilm-uses-true-run2** at 0.45: address proof -> 0001 Electricity bill, March 2026 (relevant, 0.2766); address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4541); address proof -> 0012 Mortgage offer (irrelevant, 0.9476); address proof -> 0013 Annual pension statement 2025 (irrelevant, 0.4541); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); proof of address -> 0001 Electricity bill, March 2026 (relevant, 0.3328); proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4777); proof of address -> 0012 Mortgage offer (irrelevant, 1.0000); proof of address -> 0013 Annual pension statement 2025 (irrelevant, 0.4777); proof of address -> 0021 Car service invoice (irrelevant, 0.4701); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of address -> 0024 Theatre booking confirmation (irrelevant, 0.4572); proof of residence -> 0001 Electricity bill, March 2026 (relevant, 0.2391); proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.5505); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5693); proof of residence -> 0013 Annual pension statement 2025 (irrelevant, 0.5505); proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5008); proof of residence -> 0021 Car service invoice (irrelevant, 0.5171); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of residence -> 0024 Theatre booking confirmation (irrelevant, 0.5265); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4527); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.5296); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5528); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0021 Car service invoice (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.5367); proof of income -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4778); evidence of earnings -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5419); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); evidence of earnings -> 0017 Gas bill, January 2026 (irrelevant, 0.4670); evidence of earnings -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4793); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0013 Annual pension statement 2025 (irrelevant, 0.4559); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 0.4595); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4562); proof of identity -> 0017 Gas bill, January 2026 (irrelevant, 0.4595); proof of identity -> 0021 Car service invoice (irrelevant, 0.4595); proof of identity -> 0023 Gym membership confirmation (irrelevant, 0.5545); proof of identity -> 0024 Theatre booking confirmation (irrelevant, 0.4577); identity document -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3084); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0010 Home contents insurance renewal (irrelevant, 0.4777); tax document -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4188); tax document -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.5587); bank statement -> 0001 Electricity bill, March 2026 (irrelevant, 0.5485); bank statement -> 0003 Council tax bill 2026/27 (irrelevant, 0.5493); bank statement -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.5579); bank statement -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4983); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5493); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5485); bank statement -> 0021 Car service invoice (irrelevant, 0.5493); bank statement -> 0023 Gym membership confirmation (irrelevant, 0.5493); electricity bill -> 0017 Gas bill, January 2026 (irrelevant, 0.4865); property sale -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.5336); vehicle maintenance -> 0002 Garden maintenance notes (irrelevant, 0.6304)
  - at the tuned 0.564: address proof -> 0001 Electricity bill, March 2026 (relevant, 0.2766); address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.4610); address proof -> 0012 Mortgage offer (irrelevant, 0.9476); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0001 Electricity bill, March 2026 (relevant, 0.3328); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.5059); proof of address -> 0012 Mortgage offer (irrelevant, 1.0000); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0001 Electricity bill, March 2026 (relevant, 0.2391); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5693); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0021 Car service invoice (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0004 Passport scan (relevant, 0.4503); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.2998); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3084); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4188); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); pension -> 0013 Annual pension statement 2025 (relevant, 0.5287); vehicle maintenance -> 0002 Garden maintenance notes (irrelevant, 0.6304)
  - new 20 at 0022's tuned 0.5636: address proof -> 0006 Assured shorthold tenancy agreement (relevant, 0.4610); address proof -> 0012 Mortgage offer (irrelevant, 0.9476); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0006 Assured shorthold tenancy agreement (relevant, 0.5059); proof of address -> 0012 Mortgage offer (irrelevant, 1.0000); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5693); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0017 Gas bill, January 2026 (irrelevant, 0.6497); proof of income -> 0021 Car service invoice (irrelevant, 0.6497); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 1.0000); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.3084); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4188); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); pension -> 0013 Annual pension statement 2025 (relevant, 0.5287)
- **minilm-uses-true-run3** at 0.45: address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4541); address proof -> 0013 Annual pension statement 2025 (irrelevant, 0.4541); address proof -> 0017 Gas bill, January 2026 (relevant, 0.2855); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.4777); proof of address -> 0013 Annual pension statement 2025 (irrelevant, 0.4777); proof of address -> 0017 Gas bill, January 2026 (relevant, 0.3131); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of address -> 0024 Theatre booking confirmation (irrelevant, 0.4701); proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (irrelevant, 0.5505); proof of residence -> 0012 Mortgage offer (irrelevant, 0.5505); proof of residence -> 0013 Annual pension statement 2025 (irrelevant, 0.5505); proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5008); proof of residence -> 0017 Gas bill, January 2026 (relevant, 0.2830); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of residence -> 0024 Theatre booking confirmation (irrelevant, 0.5171); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.6497); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5528); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4843); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); evidence of earnings -> 0025 Stocks and shares ISA annual statement (irrelevant, 0.4793); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); proof of identity -> 0001 Electricity bill, March 2026 (irrelevant, 0.4595); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 1.0000); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0006 Assured shorthold tenancy agreement (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 1.0000); proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5139); proof of identity -> 0023 Gym membership confirmation (irrelevant, 0.5545); proof of identity -> 0024 Theatre booking confirmation (irrelevant, 0.4595); identity document -> 0003 Council tax bill 2026/27 (irrelevant, 0.4760); identity document -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.4760); identity document -> 0012 Mortgage offer (irrelevant, 0.4760); identity document -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.5348); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.3043); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.2261); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); tax document -> 0004 Passport scan (irrelevant, 0.4926); tax document -> 0010 Home contents insurance renewal (irrelevant, 0.4777); bank statement -> 0001 Electricity bill, March 2026 (irrelevant, 0.5493); bank statement -> 0003 Council tax bill 2026/27 (irrelevant, 0.5493); bank statement -> 0005 Portfolio review, first quarter 2026 (irrelevant, 0.4668); bank statement -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.5493); bank statement -> 0009 Payslip, March 2026 (irrelevant, 0.5526); bank statement -> 0011 HMRC tax calculation, 2024 to 2025 (irrelevant, 0.4884); bank statement -> 0016 Completion of sale, Flat 3, 22 Quayside (irrelevant, 0.4983); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5687); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5687); bank statement -> 0023 Gym membership confirmation (irrelevant, 0.5493); bank statement -> 0024 Theatre booking confirmation (irrelevant, 0.5493); electricity bill -> 0017 Gas bill, January 2026 (irrelevant, 0.4865)
  - at the tuned 0.569: address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0017 Gas bill, January 2026 (relevant, 0.2855); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0017 Gas bill, January 2026 (relevant, 0.3131); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0017 Gas bill, January 2026 (relevant, 0.2830); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0001 Electricity bill, March 2026 (irrelevant, 0.6497); proof of income -> 0003 Council tax bill 2026/27 (irrelevant, 0.6497); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0003 Council tax bill 2026/27 (irrelevant, 1.0000); proof of identity -> 0004 Passport scan (relevant, 0.4001); proof of identity -> 0006 Assured shorthold tenancy agreement (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 1.0000); identity document -> 0004 Passport scan (relevant, 0.4569); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0005 Portfolio review, first quarter 2026 (relevant, 0.3043); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.2261); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)
  - new 20 at 0022's tuned 0.5593: address proof -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4541); address proof -> 0017 Gas bill, January 2026 (relevant, 0.2855); address proof -> 0023 Gym membership confirmation (irrelevant, 0.9476); utility bill -> 0017 Gas bill, January 2026 (relevant, 0.4772); proof of address -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.4777); proof of address -> 0017 Gas bill, January 2026 (relevant, 0.3131); proof of address -> 0023 Gym membership confirmation (irrelevant, 1.0000); proof of residence -> 0011 HMRC tax calculation, 2024 to 2025 (relevant, 0.5505); proof of residence -> 0017 Gas bill, January 2026 (relevant, 0.2830); proof of residence -> 0023 Gym membership confirmation (irrelevant, 0.5693); proof of income -> 0006 Assured shorthold tenancy agreement (irrelevant, 0.6497); proof of income -> 0009 Payslip, March 2026 (relevant, 0.4906); proof of income -> 0012 Mortgage offer (irrelevant, 1.0000); proof of income -> 0013 Annual pension statement 2025 (irrelevant, 1.0000); proof of income -> 0023 Gym membership confirmation (irrelevant, 0.6497); proof of income -> 0024 Theatre booking confirmation (irrelevant, 0.6497); evidence of earnings -> 0012 Mortgage offer (irrelevant, 0.6391); evidence of earnings -> 0013 Annual pension statement 2025 (irrelevant, 0.6391); salary -> 0007 Current account statement, February 2026 (relevant, 0.3866); salary -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 (relevant, 0.3866); salary -> 0009 Payslip, March 2026 (relevant, 0.5252); proof of identity -> 0006 Assured shorthold tenancy agreement (irrelevant, 1.0000); proof of identity -> 0012 Mortgage offer (irrelevant, 1.0000); identity document -> 0014 Driving licence, photocard (relevant, 0.4760); source of wealth -> 0013 Annual pension statement 2025 (relevant, 0.4402); source of wealth -> 0016 Completion of sale, Flat 3, 22 Quayside (relevant, 0.2261); source of wealth -> 0025 Stocks and shares ISA annual statement (relevant, 0.2807); insurance cover -> 0010 Home contents insurance renewal (relevant, 0.4751); bank statement -> 0017 Gas bill, January 2026 (irrelevant, 0.5687); bank statement -> 0018 Mobile phone bill, February 2026 (irrelevant, 0.5687); pension -> 0013 Annual pension statement 2025 (relevant, 0.5218)

## Stored uses lines

| Document | minilm-uses-true-run1 | minilm-uses-true-run2 | minilm-uses-true-run3 |
|---|---|---|---|
| 0001 Electricity bill, March 2026 | ['Proof of payment', 'proof of address', 'billing information'] | ['Record of electricity usage', 'billing details', 'payment method'] | ['Proof of payment', 'proof of address', 'bill summary'] |
| 0002 Garden maintenance notes | ['Garden maintenance records', 'daily tasks', 'plant care instructions'] | ['Maintenance records', 'daily tasks', 'gardening log'] | ['Garden maintenance records', 'daily routine', 'plant care instructions'] |
| 0003 Council tax bill 2026/27 | ['Proof of address', 'proof of payment', 'record of charges'] | ['Proof of address', 'proof of payment', 'record of charges'] | ['Proof of payment', 'proof of address', 'proof of identity'] |
| 0004 Passport scan | ['Identification', 'travel authorization', 'document validity'] | ['Identification', 'travel authorization', 'passport validity'] | ['Identification', 'travel authorization', 'document validity'] |
| 0005 Portfolio review, first quarter 2026 | ['Portfolio performance analysis', 'investment strategy adjustment', 'financial report'] | ['Portfolio performance analysis', 'investment strategy adjustment', 'financial report'] | ['Record of investment performance', 'financial analysis', 'market recommendations'] |
| 0006 Assured shorthold tenancy agreement | ['Document type: Assured shorthold tenancy agreement'] | ['Proof of tenancy agreement', 'proof of rent', 'record of property details', 'protection of deposits', 'obligations of both parties'] | ['Proof of tenancy agreement', 'proof of rent', 'proof of payment', 'proof of address', 'proof of identity'] |
| 0007 Current account statement, February 2026 | ['Record of transactions', 'proof of income', 'proof of employment', 'proof of address', 'proof of identity'] | ['Record of transactions', 'proof of income', 'proof of employment', 'proof of address'] | ['Record of transactions', 'proof of income', 'proof of employment', 'proof of address'] |
| 0008 P60 End of Year Certificate, tax year to 5 April 2026 | ['Proof of employment', 'proof of income', 'record of deductions', 'tax return preparation', 'claim tax credits'] | ['Proof of employment', 'proof of income', 'record of deductions', 'tax return', 'claim tax credits'] | ['Proof of employment', 'proof of income', 'record of deductions', 'tax return', 'claim tax credits'] |
| 0009 Payslip, March 2026 | ['Record of earnings', 'tax information', 'deductions', 'net pay'] | ['Record of earnings', 'tax information', 'deductions', 'net pay'] | ['Record of earnings', 'financial information', 'payroll details'] |
| 0010 Home contents insurance renewal | ['document renewal notification', 'premium details', 'policy information', 'policy renewal', 'insurance coverage'] | ['document renewal notice', 'policy details', 'premium information', 'no-claims discount', 'policy renewal process'] | ['document renewal notice', 'policy details', 'premium information', 'renewal process'] |
| 0011 HMRC tax calculation, 2024 to 2025 | ['Proof of income', 'proof of employment', 'record of transactions', 'record of tax payment', 'proof of identity'] | ['Proof of income', 'proof of employment', 'record of transactions', 'proof of address', 'proof of identity'] | ['Proof of income', 'proof of employment', 'record of transactions', 'tax calculation', 'repayment notice'] |
| 0012 Mortgage offer | ['Proof of income', 'proof of purchase', 'record of loan details', 'product fee information', 'mortgage offer details'] | ['Proof of income', 'proof of address', 'loan offer', 'mortgage terms', 'product fee'] | ['Proof of income', 'proof of identity', 'mortgage offer details', 'product fee', 'repayment charges'] |
| 0013 Annual pension statement 2025 | ['Proof of income', 'proof of employment', 'record of transactions', 'estimate of future earnings'] | ['Proof of income', 'proof of employment', 'record of transactions', 'estimate of retirement income'] | ['Proof of income', 'proof of employment', 'record of transactions', 'estimate', 'guarantee'] |
| 0014 Driving licence, photocard | ['Proof of identity', 'permission to drive', 'date of birth', 'address', 'driving history'] | ['Proof of identity', 'permission to drive', 'date of birth', 'address', 'driving history'] | ['Proof of identity', 'permission to drive', 'date of birth', 'address', 'driving history'] |
| 0015 Birth certificate | ['Identification', 'family history', 'registration record'] | ['Proof of identity', 'evidence of birth', 'family relationships', 'registration process'] | ['Proof of identity', 'record of birth', 'family history'] |
| 0016 Completion of sale, Flat 3, 22 Quayside | ['Proof of sale', 'completion date', "seller's ownership history", 'net proceeds', 'tax implications'] | ['Proof of sale', 'completion date', 'property details', "seller's ownership history", 'transaction details'] | ['Proof of sale', 'completion date', 'transaction details', "seller's ownership history", "buyer's identity"] |
| 0017 Gas bill, January 2026 | ['Proof of payment', 'proof of address', 'record of consumption'] | ['Proof of payment', 'proof of address', 'bill summary', 'financial record'] | ['Record of gas usage', 'billing information', 'payment details'] |
| 0018 Mobile phone bill, February 2026 | ['Record of payment', 'billing information', 'financial transaction'] | ['Record of mobile phone usage', 'payment', 'data usage', 'billing details'] | ['Record of mobile phone usage', 'payment details', 'data usage'] |
| 0019 Chickpea and spinach curry | ['Recipe', 'cooking instructions', 'food preparation'] | ['Recipe', 'cooking instructions', 'food preparation', 'meal planning'] | ['Recipe', 'cooking instructions', 'food preparation', 'recipe for curry'] |
| 0020 Team meeting notes, 3 March 2026 | ['Plan', 'task', 'decision', 'action', 'review'] | ['Plan', 'tasks', 'decisions', 'updates', 'meeting records'] | ['Plan', 'task', 'decision', 'action', 'review'] |
| 0021 Car service invoice | ['Record of vehicle maintenance', 'invoice details', 'payment history'] | ['Record of vehicle maintenance', 'proof of payment', 'invoice details'] | ['Record of vehicle maintenance', 'invoice details', 'payment method'] |
| 0022 School report, autumn term 2025 | ['Record of academic performance', 'behavior assessment', 'educational targets'] | ['Record of school performance', 'targets for improvement', 'teacher feedback'] | ['Record of academic performance', 'behavior assessment', 'targets for improvement'] |
| 0023 Gym membership confirmation | ['Proof of membership', 'proof of payment', 'record of gym classes', 'proof of address'] | ['Proof of membership', 'proof of payment', 'record of gym usage', 'proof of address'] | ['Proof of membership', 'proof of payment', 'record of gym usage', 'proof of address'] |
| 0024 Theatre booking confirmation | ['Proof of ticket purchase', 'proof of payment', 'performance details', 'exchange policy', 'theatre information'] | ['Proof of purchase', 'confirmation of event', 'schedule', 'ticket details', 'performance information'] | ['Proof of ticket purchase', 'confirmation of performance details', 'proof of payment', 'scheduling information'] |
| 0025 Stocks and shares ISA annual statement | ['Record of investment performance', 'tax-free returns', 'ISA allowance usage'] | ['Record of investment performance', 'tax-free returns', 'ISA allowance usage'] | ['Record of investment performance', 'tax-exempt gains', 'ISA allowance usage'] |
(exit 0)

````

### `o25-eval-files.txt`

````
$ ls -R meta/evaluation/0050
meta/evaluation/0050:
minilm-uses-true-run1
minilm-uses-true-run2
minilm-uses-true-run3

meta/evaluation/0050/minilm-uses-true-run1:
api.log
memory.tsv
run.json

meta/evaluation/0050/minilm-uses-true-run2:
api.log
memory.tsv
run.json

meta/evaluation/0050/minilm-uses-true-run3:
api.log
memory.tsv
run.json
(exit 0)

````

### `o26-compare.txt`

````
$ docker compose run --rm -T tools python - < /mnt/c/Users/David/AppData/Local/Temp/claude/s/983809239710/scratchpad/t50/compare.py
## 0047/minilm-uses-true-run1
errors at 0.35: 56 (9 missed / 47 false); brief 2
errors at 0.4: 42 (11 missed / 31 false); brief 3
errors at 0.45: 34 (16 missed / 18 false); brief 3
errors at 0.5: 33 (25 missed / 8 false); brief 5
errors at 0.55: 40 (37 missed / 3 false); brief 6
gap -0.6293 (lowest relevant 0.119526, highest irrelevant 0.748807)
tuned 0.4653 errors 28 margin 0.0084
address proof -> 0001: 0.4783 (#4)
address proof -> 0003: 0.6375 (#1)
utility bill -> 0001: 0.5787 (#1)
utility bill -> 0017: 0.4772 (#2)
negative NevisWealth: max 0.2259 (0001)
negative cryptocurrency mining rig: max 0.2303 (0023)
negative holiday in Portugal: max 0.1759 (0025)
cosine >= 0.45 for 'address proof': 0003 0007 0017 0001 0023
cosine >= 0.45 for 'utility bill': 0001 0017
cosine >= 0.45 for 'proof of address': 0003 0017 0007 0023 0001 0014
cosine >= 0.45 for 'NevisWealth': none
cosine >= 0.45 for 'cryptocurrency mining rig': none
cosine >= 0.45 for 'holiday in Portugal': none
false hits at 0.45: address proof -> 0023 Gym membership confirmation 0.4769; proof of address -> 0023 Gym membership confirmation 0.5377; proof of residence -> 0004 Passport scan 0.4750; proof of residence -> 0023 Gym membership confirmation 0.4569; proof of income -> 0001 Electricity bill, March 2026 0.5260; proof of income -> 0003 Council tax bill 2026/27 0.4532; proof of income -> 0013 Annual pension statement 2025 0.7488; proof of income -> 0017 Gas bill, January 2026 0.5196; proof of income -> 0023 Gym membership confirmation 0.4520; evidence of earnings -> 0013 Annual pension statement 2025 0.5760; identity document -> 0007 Current account statement, February 2026 0.4532; tax document -> 0007 Current account statement, February 2026 0.4514; tax document -> 0010 Home contents insurance renewal 0.4528; bank statement -> 0001 Electricity bill, March 2026 0.4534; bank statement -> 0003 Council tax bill 2026/27 0.5058; bank statement -> 0017 Gas bill, January 2026 0.5414; bank statement -> 0018 Mobile phone bill, February 2026 0.5916; electricity bill -> 0017 Gas bill, January 2026 0.4865
missed at 0.45: address proof -> 0006 0.3908; address proof -> 0011 0.2818; proof of address -> 0006 0.4208; proof of address -> 0011 0.3242; proof of residence -> 0011 0.4346; evidence of earnings -> 0007 0.4312; evidence of earnings -> 0008 0.3929; salary -> 0007 0.1803; salary -> 0008 0.3138; proof of identity -> 0004 0.2065; proof of identity -> 0014 0.4449; source of wealth -> 0005 0.1916; source of wealth -> 0013 0.3441; source of wealth -> 0016 0.1195; source of wealth -> 0025 0.2952; tax document -> 0008 0.4142
uses naming proof of address: 0001 0003 0007 0017 0023
chunks per document: [2, 4, 2, 2, 2, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]

## 0047/minilm-uses-true-run2
errors at 0.35: 60 (19 missed / 41 false); brief 5
errors at 0.4: 43 (21 missed / 22 false); brief 5
errors at 0.45: 33 (24 missed / 9 false); brief 4
errors at 0.5: 34 (29 missed / 5 false); brief 5
errors at 0.55: 39 (37 missed / 2 false); brief 5
gap -0.4809 (lowest relevant 0.119526, highest irrelevant 0.60039)
tuned 0.4642 errors 32 margin 0.011
address proof -> 0001: 0.5579 (#2)
address proof -> 0003: 0.6375 (#1)
utility bill -> 0001: 0.5787 (#1)
utility bill -> 0017: 0.4772 (#2)
negative NevisWealth: max 0.2259 (0001)
negative cryptocurrency mining rig: max 0.2172 (0023)
negative holiday in Portugal: max 0.1759 (0025)
cosine >= 0.45 for 'address proof': 0003 0001 0014
cosine >= 0.45 for 'utility bill': 0001 0017
cosine >= 0.45 for 'proof of address': 0003 0001 0014 0023
cosine >= 0.45 for 'NevisWealth': none
cosine >= 0.45 for 'cryptocurrency mining rig': none
cosine >= 0.45 for 'holiday in Portugal': none
false hits at 0.45: proof of address -> 0023 Gym membership confirmation 0.4843; proof of income -> 0001 Electricity bill, March 2026 0.4783; proof of income -> 0003 Council tax bill 2026/27 0.4532; proof of income -> 0013 Annual pension statement 2025 0.6004; evidence of earnings -> 0013 Annual pension statement 2025 0.5073; bank statement -> 0001 Electricity bill, March 2026 0.5215; bank statement -> 0003 Council tax bill 2026/27 0.5058; bank statement -> 0018 Mobile phone bill, February 2026 0.5916; electricity bill -> 0017 Gas bill, January 2026 0.4865
missed at 0.45: address proof -> 0006 0.2957; address proof -> 0007 0.2766; address proof -> 0011 0.3203; address proof -> 0017 0.2147; proof of address -> 0006 0.3020; proof of address -> 0007 0.2952; proof of address -> 0011 0.3098; proof of address -> 0017 0.2459; proof of residence -> 0006 0.4444; proof of residence -> 0007 0.2878; proof of residence -> 0011 0.3123; proof of residence -> 0017 0.2521; proof of income -> 0011 0.3704; evidence of earnings -> 0008 0.3929; evidence of earnings -> 0011 0.3067; salary -> 0007 0.3390; salary -> 0008 0.3138; proof of identity -> 0004 0.2346; source of wealth -> 0005 0.1639; source of wealth -> 0013 0.2990; source of wealth -> 0016 0.1195; source of wealth -> 0025 0.3373; tax document -> 0008 0.4142; tax document -> 0011 0.4188
uses naming proof of address: 0001 0003 0011 0023
chunks per document: [2, 4, 2, 2, 2, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]

## 0047/minilm-uses-true-run3
errors at 0.35: 63 (14 missed / 49 false); brief 5
errors at 0.4: 47 (19 missed / 28 false); brief 4
errors at 0.45: 34 (24 missed / 10 false); brief 4
errors at 0.5: 36 (30 missed / 6 false); brief 5
errors at 0.55: 41 (39 missed / 2 false); brief 5
gap -0.5379 (lowest relevant 0.148332, highest irrelevant 0.686199)
tuned 0.464 errors 32 margin 0.0108
address proof -> 0001: 0.6099 (#2)
address proof -> 0003: 0.6375 (#1)
utility bill -> 0001: 0.5787 (#1)
utility bill -> 0017: 0.4772 (#2)
negative NevisWealth: max 0.2259 (0001)
negative cryptocurrency mining rig: max 0.2151 (0005)
negative holiday in Portugal: max 0.1759 (0025)
cosine >= 0.45 for 'address proof': 0003 0001
cosine >= 0.45 for 'utility bill': 0001 0017
cosine >= 0.45 for 'proof of address': 0003 0001
cosine >= 0.45 for 'NevisWealth': none
cosine >= 0.45 for 'cryptocurrency mining rig': none
cosine >= 0.45 for 'holiday in Portugal': none
false hits at 0.45: proof of residence -> 0012 Mortgage offer 0.4855; proof of residence -> 0015 Birth certificate 0.4517; proof of income -> 0001 Electricity bill, March 2026 0.5315; proof of income -> 0003 Council tax bill 2026/27 0.4532; proof of income -> 0012 Mortgage offer 0.5726; proof of income -> 0013 Annual pension statement 2025 0.6862; evidence of earnings -> 0013 Annual pension statement 2025 0.5409; bank statement -> 0001 Electricity bill, March 2026 0.5267; bank statement -> 0003 Council tax bill 2026/27 0.5058; electricity bill -> 0017 Gas bill, January 2026 0.4865
missed at 0.45: address proof -> 0006 0.2957; address proof -> 0007 0.2766; address proof -> 0011 0.3649; address proof -> 0017 0.2380; proof of address -> 0006 0.3020; proof of address -> 0007 0.2952; proof of address -> 0011 0.3750; proof of address -> 0017 0.2856; proof of residence -> 0006 0.4444; proof of residence -> 0007 0.3466; proof of residence -> 0011 0.4084; proof of residence -> 0017 0.2931; evidence of earnings -> 0007 0.4321; evidence of earnings -> 0008 0.3929; evidence of earnings -> 0011 0.3901; salary -> 0007 0.3338; salary -> 0008 0.3138; proof of identity -> 0004 0.1483; source of wealth -> 0005 0.1793; source of wealth -> 0013 0.3232; source of wealth -> 0016 0.1863; source of wealth -> 0025 0.3574; tax document -> 0008 0.4142; tax document -> 0011 0.4188
uses naming proof of address: 0001 0003 0011 0023
chunks per document: [2, 4, 2, 2, 2, 3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]

## 0050/minilm-uses-true-run1
errors at 0.35: 112 (4 missed / 108 false); brief 8
errors at 0.4: 84 (7 missed / 77 false); brief 7
errors at 0.45: 62 (10 missed / 52 false); brief 4
errors at 0.5: 47 (16 missed / 31 false); brief 4
errors at 0.55: 40 (18 missed / 22 false); brief 4
gap -0.7193 (lowest relevant 0.280706, highest irrelevant 1.0)
tuned 0.564 errors 33 margin 0.0053
address proof -> 0001: 0.9476 (#2)
address proof -> 0003: 0.9476 (#1)
utility bill -> 0001: 0.5787 (#1)
utility bill -> 0017: 0.4772 (#2)
negative NevisWealth: max 0.2299 (0020)
negative cryptocurrency mining rig: max 0.2151 (0005)
negative holiday in Portugal: max 0.2399 (0002)
cosine >= 0.45 for 'address proof': 0001 0003 0007 0017 0023 0014 0008 0011 0013
cosine >= 0.45 for 'utility bill': 0001 0017
cosine >= 0.45 for 'proof of address': 0001 0003 0007 0017 0023 0014 0008 0011 0013 0024 0012
cosine >= 0.45 for 'NevisWealth': none
cosine >= 0.45 for 'cryptocurrency mining rig': none
cosine >= 0.45 for 'holiday in Portugal': none
false hits at 0.45: address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 0.4541; address proof -> 0013 Annual pension statement 2025 0.4541; address proof -> 0023 Gym membership confirmation 0.9476; proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 0.4777; proof of address -> 0012 Mortgage offer 0.4572; proof of address -> 0013 Annual pension statement 2025 0.4777; proof of address -> 0023 Gym membership confirmation 1.0000; proof of address -> 0024 Theatre booking confirmation 0.4701; proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 0.5505; proof of residence -> 0012 Mortgage offer 0.5505; proof of residence -> 0013 Annual pension statement 2025 0.5505; proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside 0.5008; proof of residence -> 0023 Gym membership confirmation 0.5693; proof of residence -> 0024 Theatre booking confirmation 0.5171; proof of income -> 0001 Electricity bill, March 2026 0.6497; proof of income -> 0003 Council tax bill 2026/27 0.6497; proof of income -> 0005 Portfolio review, first quarter 2026 0.4527; proof of income -> 0012 Mortgage offer 1.0000; proof of income -> 0013 Annual pension statement 2025 1.0000; proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside 0.5528; proof of income -> 0017 Gas bill, January 2026 0.6497; proof of income -> 0023 Gym membership confirmation 0.6497; proof of income -> 0024 Theatre booking confirmation 0.6497; proof of income -> 0025 Stocks and shares ISA annual statement 0.4778; evidence of earnings -> 0005 Portfolio review, first quarter 2026 0.5419; evidence of earnings -> 0012 Mortgage offer 0.6391; evidence of earnings -> 0013 Annual pension statement 2025 0.6480; evidence of earnings -> 0025 Stocks and shares ISA annual statement 0.4793; salary -> 0013 Annual pension statement 2025 0.5027; proof of identity -> 0001 Electricity bill, March 2026 0.4595; proof of identity -> 0003 Council tax bill 2026/27 0.4595; proof of identity -> 0007 Current account statement, February 2026 1.0000; proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 1.0000; proof of identity -> 0012 Mortgage offer 0.4577; proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside 0.4562; proof of identity -> 0017 Gas bill, January 2026 0.4595; proof of identity -> 0023 Gym membership confirmation 0.5545; proof of identity -> 0024 Theatre booking confirmation 0.4595; identity document -> 0007 Current account statement, February 2026 0.4760; identity document -> 0011 HMRC tax calculation, 2024 to 2025 0.4760; tax document -> 0004 Passport scan 0.4926; tax document -> 0025 Stocks and shares ISA annual statement 0.5587; bank statement -> 0001 Electricity bill, March 2026 0.5493; bank statement -> 0003 Council tax bill 2026/27 0.5493; bank statement -> 0005 Portfolio review, first quarter 2026 0.5579; bank statement -> 0012 Mortgage offer 0.4944; bank statement -> 0017 Gas bill, January 2026 0.5493; bank statement -> 0018 Mobile phone bill, February 2026 0.5536; bank statement -> 0021 Car service invoice 0.4895; bank statement -> 0023 Gym membership confirmation 0.5493; bank statement -> 0024 Theatre booking confirmation 0.5493; electricity bill -> 0017 Gas bill, January 2026 0.4865
missed at 0.45: address proof -> 0006 0.3005; proof of address -> 0006 0.2987; proof of residence -> 0006 0.4424; salary -> 0007 0.3866; salary -> 0008 0.3866; proof of identity -> 0004 0.4001; source of wealth -> 0005 0.2998; source of wealth -> 0013 0.4402; source of wealth -> 0016 0.3656; source of wealth -> 0025 0.2807
uses naming proof of address: 0001 0003 0007 0017 0023
chunks per document: [4, 6, 4, 4, 4, 3, 6, 6, 5, 6, 6, 6, 5, 6, 4, 6, 4, 4, 4, 6, 4, 4, 5, 6, 4]

## 0050/minilm-uses-true-run2
errors at 0.35: 128 (6 missed / 122 false); brief 11
errors at 0.4: 93 (8 missed / 85 false); brief 7
errors at 0.45: 66 (11 missed / 55 false); brief 5
errors at 0.5: 52 (17 missed / 35 false); brief 5
errors at 0.55: 42 (20 missed / 22 false); brief 5
gap -0.7609 (lowest relevant 0.239121, highest irrelevant 1.0)
tuned 0.564 errors 36 margin 0.0053
address proof -> 0001: 0.2766 (#16)
address proof -> 0003: 0.9476 (#3)
utility bill -> 0001: 0.5787 (#1)
utility bill -> 0017: 0.4772 (#2)
negative NevisWealth: max 0.2259 (0001)
negative cryptocurrency mining rig: max 0.2472 (0006)
negative holiday in Portugal: max 0.2399 (0002)
cosine >= 0.45 for 'address proof': 0003 0007 0011 0012 0017 0023 0014 0006 0008 0013
cosine >= 0.45 for 'utility bill': 0001 0017 0018
cosine >= 0.45 for 'proof of address': 0003 0007 0011 0012 0017 0023 0014 0006 0008 0013 0021 0024
cosine >= 0.45 for 'NevisWealth': none
cosine >= 0.45 for 'cryptocurrency mining rig': none
cosine >= 0.45 for 'holiday in Portugal': none
false hits at 0.45: address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 0.4541; address proof -> 0012 Mortgage offer 0.9476; address proof -> 0013 Annual pension statement 2025 0.4541; address proof -> 0023 Gym membership confirmation 0.9476; proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 0.4777; proof of address -> 0012 Mortgage offer 1.0000; proof of address -> 0013 Annual pension statement 2025 0.4777; proof of address -> 0021 Car service invoice 0.4701; proof of address -> 0023 Gym membership confirmation 1.0000; proof of address -> 0024 Theatre booking confirmation 0.4572; proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 0.5505; proof of residence -> 0012 Mortgage offer 0.5693; proof of residence -> 0013 Annual pension statement 2025 0.5505; proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside 0.5008; proof of residence -> 0021 Car service invoice 0.5171; proof of residence -> 0023 Gym membership confirmation 0.5693; proof of residence -> 0024 Theatre booking confirmation 0.5265; proof of income -> 0003 Council tax bill 2026/27 0.6497; proof of income -> 0005 Portfolio review, first quarter 2026 0.4527; proof of income -> 0006 Assured shorthold tenancy agreement 0.5296; proof of income -> 0012 Mortgage offer 1.0000; proof of income -> 0013 Annual pension statement 2025 1.0000; proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside 0.5528; proof of income -> 0017 Gas bill, January 2026 0.6497; proof of income -> 0021 Car service invoice 0.6497; proof of income -> 0023 Gym membership confirmation 0.6497; proof of income -> 0024 Theatre booking confirmation 0.5367; proof of income -> 0025 Stocks and shares ISA annual statement 0.4778; evidence of earnings -> 0005 Portfolio review, first quarter 2026 0.5419; evidence of earnings -> 0012 Mortgage offer 0.6391; evidence of earnings -> 0013 Annual pension statement 2025 0.6391; evidence of earnings -> 0017 Gas bill, January 2026 0.4670; evidence of earnings -> 0025 Stocks and shares ISA annual statement 0.4793; salary -> 0013 Annual pension statement 2025 0.4559; proof of identity -> 0003 Council tax bill 2026/27 0.4595; proof of identity -> 0011 HMRC tax calculation, 2024 to 2025 1.0000; proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside 0.4562; proof of identity -> 0017 Gas bill, January 2026 0.4595; proof of identity -> 0021 Car service invoice 0.4595; proof of identity -> 0023 Gym membership confirmation 0.5545; proof of identity -> 0024 Theatre booking confirmation 0.4577; identity document -> 0011 HMRC tax calculation, 2024 to 2025 0.4760; tax document -> 0010 Home contents insurance renewal 0.4777; tax document -> 0025 Stocks and shares ISA annual statement 0.5587; bank statement -> 0001 Electricity bill, March 2026 0.5485; bank statement -> 0003 Council tax bill 2026/27 0.5493; bank statement -> 0005 Portfolio review, first quarter 2026 0.5579; bank statement -> 0016 Completion of sale, Flat 3, 22 Quayside 0.4983; bank statement -> 0017 Gas bill, January 2026 0.5493; bank statement -> 0018 Mobile phone bill, February 2026 0.5485; bank statement -> 0021 Car service invoice 0.5493; bank statement -> 0023 Gym membership confirmation 0.5493; electricity bill -> 0017 Gas bill, January 2026 0.4865; property sale -> 0006 Assured shorthold tenancy agreement 0.5336; vehicle maintenance -> 0002 Garden maintenance notes 0.6304
missed at 0.45: address proof -> 0001 0.2766; proof of address -> 0001 0.3328; proof of residence -> 0001 0.2391; salary -> 0007 0.3866; salary -> 0008 0.3866; proof of identity -> 0004 0.4001; source of wealth -> 0005 0.2998; source of wealth -> 0013 0.4402; source of wealth -> 0016 0.3084; source of wealth -> 0025 0.2807; tax document -> 0011 0.4188
uses naming proof of address: 0003 0007 0011 0012 0017 0023
chunks per document: [4, 6, 4, 4, 4, 7, 5, 6, 5, 6, 6, 6, 5, 6, 5, 6, 5, 5, 5, 6, 4, 4, 5, 6, 4]

## 0050/minilm-uses-true-run3
errors at 0.35: 114 (6 missed / 108 false); brief 10
errors at 0.4: 90 (8 missed / 82 false); brief 7
errors at 0.45: 60 (10 missed / 50 false); brief 4
errors at 0.5: 49 (17 missed / 32 false); brief 4
errors at 0.55: 42 (19 missed / 23 false); brief 4
gap -0.7739 (lowest relevant 0.226069, highest irrelevant 1.0)
tuned 0.569 errors 35 margin 0.0003
address proof -> 0001: 0.9476 (#3)
address proof -> 0003: 0.9476 (#2)
utility bill -> 0001: 0.5787 (#1)
utility bill -> 0017: 0.4772 (#2)
negative NevisWealth: max 0.2299 (0020)
negative cryptocurrency mining rig: max 0.2151 (0005)
negative holiday in Portugal: max 0.2356 (0004)
cosine >= 0.45 for 'address proof': 0001 0003 0006 0007 0023 0014 0008 0011 0013
cosine >= 0.45 for 'utility bill': 0001 0017
cosine >= 0.45 for 'proof of address': 0001 0003 0006 0007 0023 0014 0008 0011 0013 0024
cosine >= 0.45 for 'NevisWealth': none
cosine >= 0.45 for 'cryptocurrency mining rig': none
cosine >= 0.45 for 'holiday in Portugal': none
false hits at 0.45: address proof -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 0.4541; address proof -> 0013 Annual pension statement 2025 0.4541; address proof -> 0023 Gym membership confirmation 0.9476; proof of address -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 0.4777; proof of address -> 0013 Annual pension statement 2025 0.4777; proof of address -> 0023 Gym membership confirmation 1.0000; proof of address -> 0024 Theatre booking confirmation 0.4701; proof of residence -> 0008 P60 End of Year Certificate, tax year to 5 April 2026 0.5505; proof of residence -> 0012 Mortgage offer 0.5505; proof of residence -> 0013 Annual pension statement 2025 0.5505; proof of residence -> 0016 Completion of sale, Flat 3, 22 Quayside 0.5008; proof of residence -> 0023 Gym membership confirmation 0.5693; proof of residence -> 0024 Theatre booking confirmation 0.5171; proof of income -> 0001 Electricity bill, March 2026 0.6497; proof of income -> 0003 Council tax bill 2026/27 0.6497; proof of income -> 0006 Assured shorthold tenancy agreement 0.6497; proof of income -> 0012 Mortgage offer 1.0000; proof of income -> 0013 Annual pension statement 2025 1.0000; proof of income -> 0016 Completion of sale, Flat 3, 22 Quayside 0.5528; proof of income -> 0023 Gym membership confirmation 0.6497; proof of income -> 0024 Theatre booking confirmation 0.6497; evidence of earnings -> 0005 Portfolio review, first quarter 2026 0.4843; evidence of earnings -> 0012 Mortgage offer 0.6391; evidence of earnings -> 0013 Annual pension statement 2025 0.6391; evidence of earnings -> 0025 Stocks and shares ISA annual statement 0.4793; proof of identity -> 0001 Electricity bill, March 2026 0.4595; proof of identity -> 0003 Council tax bill 2026/27 1.0000; proof of identity -> 0006 Assured shorthold tenancy agreement 1.0000; proof of identity -> 0012 Mortgage offer 1.0000; proof of identity -> 0016 Completion of sale, Flat 3, 22 Quayside 0.5139; proof of identity -> 0023 Gym membership confirmation 0.5545; proof of identity -> 0024 Theatre booking confirmation 0.4595; identity document -> 0003 Council tax bill 2026/27 0.4760; identity document -> 0006 Assured shorthold tenancy agreement 0.4760; identity document -> 0012 Mortgage offer 0.4760; identity document -> 0016 Completion of sale, Flat 3, 22 Quayside 0.5348; tax document -> 0004 Passport scan 0.4926; tax document -> 0010 Home contents insurance renewal 0.4777; bank statement -> 0001 Electricity bill, March 2026 0.5493; bank statement -> 0003 Council tax bill 2026/27 0.5493; bank statement -> 0005 Portfolio review, first quarter 2026 0.4668; bank statement -> 0006 Assured shorthold tenancy agreement 0.5493; bank statement -> 0009 Payslip, March 2026 0.5526; bank statement -> 0011 HMRC tax calculation, 2024 to 2025 0.4884; bank statement -> 0016 Completion of sale, Flat 3, 22 Quayside 0.4983; bank statement -> 0017 Gas bill, January 2026 0.5687; bank statement -> 0018 Mobile phone bill, February 2026 0.5687; bank statement -> 0023 Gym membership confirmation 0.5493; bank statement -> 0024 Theatre booking confirmation 0.5493; electricity bill -> 0017 Gas bill, January 2026 0.4865
missed at 0.45: address proof -> 0017 0.2855; proof of address -> 0017 0.3131; proof of residence -> 0017 0.2830; salary -> 0007 0.3866; salary -> 0008 0.3866; proof of identity -> 0004 0.4001; source of wealth -> 0005 0.3043; source of wealth -> 0013 0.4402; source of wealth -> 0016 0.2261; source of wealth -> 0025 0.2807
uses naming proof of address: 0001 0003 0006 0007 0023
chunks per document: [4, 6, 4, 4, 4, 7, 5, 6, 4, 5, 6, 6, 6, 6, 4, 6, 4, 4, 5, 6, 4, 4, 5, 5, 4]

(exit 0)

````

### `o31-smoke-stack.txt`

````
$ git branch --show-current
ticket/0050-per-phrase-uses-chunks
(exit 0)

$ make clean
docker compose down -v
 Container nevis-api-1  Stopping
 Container nevis-api-1  Stopped
 Container nevis-api-1  Removing
 Container nevis-api-1  Removed
 Container nevis-ollama-1  Stopping
 Container nevis-opensearch-1  Stopping
 Container nevis-ollama-1  Stopped
 Container nevis-ollama-1  Removing
 Container nevis-ollama-1  Removed
 Container nevis-opensearch-1  Stopped
 Container nevis-opensearch-1  Removing
 Container nevis-opensearch-1  Removed
 Volume nevis_opensearch-data  Removing
 Network nevis_search  Removing
 Volume nevis_ollama-models  Removing
 Network nevis_llm  Removing
 Volume nevis_opensearch-data  Removed
 Volume nevis_ollama-models  Removed
 Network nevis_search  Removed
 Network nevis_llm  Removed
(exit 0)

$ make up
docker compose build api
#1 [internal] load local bake definitions
#1 reading from stdin 410B done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 853B 0.1s done
#2 DONE 0.1s

#3 [internal] load metadata for docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#3 DONE 0.0s

#4 [internal] load metadata for ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#4 DONE 0.4s

#5 [internal] load .dockerignore
#5 transferring context: 406B 0.1s done
#5 DONE 0.1s

#6 FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#6 DONE 0.0s

#7 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 DONE 0.0s

#8 [internal] load build context
#8 transferring context: 3.18kB 0.4s done
#8 DONE 0.4s

#9 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#9 CACHED

#10 [runtime 2/4] WORKDIR /app
#10 CACHED

#11 [base 2/3] WORKDIR /app
#11 CACHED

#12 [base 3/3] COPY pyproject.toml uv.lock ./
#12 CACHED

#13 [runtime 1/4] RUN useradd --system --uid 10001 app
#13 CACHED

#14 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#14 CACHED

#15 [build 1/1] RUN uv sync --locked --no-dev
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:aa80a9aa021b917dffdd1f604ae145b0fb63498f76fd5e9e01fc034834c22309 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Network nevis_llm  Creating
 Network nevis_llm  Created
 Network nevis_search  Creating
 Network nevis_search  Created
 Volume "nevis_ollama-models"  Creating
 Volume "nevis_ollama-models"  Created
 Volume "nevis_opensearch-data"  Creating
 Volume "nevis_opensearch-data"  Created
 Container nevis-ollama-1  Creating
 Container nevis-opensearch-1  Creating
 Container nevis-ollama-1  Created
 Container nevis-opensearch-1  Created
 Container nevis-api-1  Creating
 Container nevis-api-1  Created
 Container nevis-opensearch-1  Starting
 Container nevis-ollama-1  Starting
 Container nevis-ollama-1  Started
 Container nevis-opensearch-1  Started
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
docker compose up -d --wait
 Container nevis-opensearch-1  Running
 Container nevis-ollama-1  Running
 Container nevis-api-1  Running
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)

$ curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/health
200
(exit 0)

$ curl -s http://127.0.0.1:9200/_ingest/pipeline/documents-ingest | python3 -c 'import json,sys; p=json.load(sys.stdin)["documents-ingest"]; print(p["version"], [x["script"]["source"] for x in p["processors"] if "script" in x][1])'
3 if (ctx.uses != null) { ctx.embedding_chunks.addAll(ctx.uses) }
(exit 0)

````

### `smoke/03-client-john.txt`

````
$ curl -X POST http://127.0.0.1:8000/clients -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"first_name": "John", "last_name": "Doe", "email": "john.doe@neviswealth.com", "description": "Advisor at Nevis Wealth", "social_links": ["https://www.linkedin.com/in/johndoe"]}'
status: 201
{"id":"bb9f6490-a928-4978-b404-3c498dac719f","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}
(exit 0)
````

### `smoke/04-client-anika.txt`

````
$ curl -X POST http://127.0.0.1:8000/clients -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"first_name": "Anika", "last_name": "Patel", "email": "anika.patel@example.com", "description": "Retired teacher in Leeds, moving to a balanced portfolio"}'
status: 201
{"id":"5f58162a-f137-4f87-b37c-3eae323cb1c1","first_name":"Anika","last_name":"Patel","email":"anika.patel@example.com","description":"Retired teacher in Leeds, moving to a balanced portfolio","social_links":[]}
(exit 0)
````

### `smoke/05-client-mary.txt`

````
$ curl -X POST http://127.0.0.1:8000/clients -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"first_name": "Mary", "last_name": "Smith", "email": "mary.smith@example.com", "description": "Sent a utility bill as proof of her new address"}'
status: 201
{"id":"4fedc5ae-b174-43cf-93d5-57ea6f7394a1","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}
(exit 0)
````

### `smoke/06-doc-bill.txt`

````
$ curl -X POST http://127.0.0.1:8000/clients/5f58162a-f137-4f87-b37c-3eae323cb1c1/documents -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"title": "Electricity bill, March 2026", "content": "Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026."}'
status: 201
{"id":"f374ce11-6fc7-4455-9068-e8ec9cb76b5b","client_id":"5f58162a-f137-4f87-b37c-3eae323cb1c1","title":"Electricity bill, March 2026","content":"Northgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026.","created_at":"2026-12-08T19:15:35.834817Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6 pence per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on April 15, 2026."}
(exit 0)
````

### `smoke/07-doc-passport.txt`

````
$ curl -X POST http://127.0.0.1:8000/clients/5f58162a-f137-4f87-b37c-3eae323cb1c1/documents -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"title": "Passport scan", "content": "United Kingdom of Great Britain and Northern Ireland. Passport number 533401872. Surname: Patel. Given names: Anika. Nationality: British citizen. Date of birth: 12 May 1984. Place of birth: Leeds. Date of issue: 3 June 2021. Date of expiry: 3 June 2031. Issuing authority: HMPO."}'
status: 201
{"id":"8f111806-54a9-4a0f-ace8-30f4ebe92aba","client_id":"5f58162a-f137-4f87-b37c-3eae323cb1c1","title":"Passport scan","content":"United Kingdom of Great Britain and Northern Ireland. Passport number 533401872. Surname: Patel. Given names: Anika. Nationality: British citizen. Date of birth: 12 May 1984. Place of birth: Leeds. Date of issue: 3 June 2021. Date of expiry: 3 June 2031. Issuing authority: HMPO.","created_at":"2026-12-08T19:15:39.290352Z","summary":"The document is a British passport for Anika Patel, issued on June 3, 2021, with a validity until June 3, 2031."}
(exit 0)
````

### `smoke/08-doc-portfolio.txt`

````
$ curl -X POST http://127.0.0.1:8000/clients/5f58162a-f137-4f87-b37c-3eae323cb1c1/documents -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"title": "Portfolio review, first quarter 2026", "content": "Holdings at 31 March 2026: global equity fund 58%, UK government gilts 22%, corporate bonds 12%, cash 8%. Return for the quarter 2.4% against a benchmark of 2.1%. Recommendation: reduce equities by 3 points and add to gilts. Next review in July 2026."}'
status: 201
{"id":"743236d3-1cf6-4aaa-80fa-4a022cdbd992","client_id":"5f58162a-f137-4f87-b37c-3eae323cb1c1","title":"Portfolio review, first quarter 2026","content":"Holdings at 31 March 2026: global equity fund 58%, UK government gilts 22%, corporate bonds 12%, cash 8%. Return for the quarter 2.4% against a benchmark of 2.1%. Recommendation: reduce equities by 3 points and add to gilts. Next review in July 2026.","created_at":"2026-12-08T19:15:43.851531Z","summary":"The global equity fund holds 58% of the portfolio, followed by UK government gilts at 22%, corporate bonds at 12%, and cash at 8%. The return for the quarter was 2.4%, which was 0.3% higher than the benchmark. The recommendation is to reduce equities by 3 points and add to gilts. The next review is scheduled for July 2026."}
(exit 0)
````

### `smoke/09-doc-garden.txt`

````
$ curl -X POST http://127.0.0.1:8000/clients/5f58162a-f137-4f87-b37c-3eae323cb1c1/documents -H 'X-API-Key: <key>' -H 'Content-Type: application/json' -d '{"title": "Garden maintenance notes", "content": "Trim the beech hedge back to shape in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out."}'
status: 201
{"id":"d2e33b4e-103d-46c6-901a-981e9bb59a2e","client_id":"5f58162a-f137-4f87-b37c-3eae323cb1c1","title":"Garden maintenance notes","content":"Trim the beech hedge back to shape in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out.","created_at":"2026-12-08T19:15:46.907833Z","summary":"Trim the beech hedge back in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out."}
(exit 0)
````

### `smoke/10-search-neviswealth.txt`

````
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=NevisWealth'
status: 200
[{"type":"client","client":{"id":"bb9f6490-a928-4978-b404-3c498dac719f","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
(exit 0)
````

### `smoke/11-search-address-proof.txt`

````
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=address%20proof'
status: 200
[{"type":"client","client":{"id":"4fedc5ae-b174-43cf-93d5-57ea6f7394a1","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}}]
(exit 0)
````

### `smoke/12-search-utility-bill.txt`

````
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=utility%20bill'
status: 200
[{"type":"client","client":{"id":"4fedc5ae-b174-43cf-93d5-57ea6f7394a1","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"f374ce11-6fc7-4455-9068-e8ec9cb76b5b","client_id":"5f58162a-f137-4f87-b37c-3eae323cb1c1","title":"Electricity bill, March 2026","created_at":"2026-12-08T19:15:35.834817Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6 pence per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on April 15, 2026."}}]
(exit 0)
````

### `smoke/13-search-holiday.txt`

````
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=holiday%20in%20Portugal'
status: 200
[]
(exit 0)
````

### `smoke/20-uses-phrases.txt`

````
$ curl -s "http://127.0.0.1:9200/documents/_search?_source_includes=title,uses,embedding_chunks&size=10"
{"took":4,"timed_out":false,"_shards":{"total":1,"successful":1,"skipped":0,"failed":0},"hits":{"total":{"value":4,"relation":"eq"},"max_score":1.0,"hits":[{"_index":"documents-v2","_id":"f374ce11-6fc7-4455-9068-e8ec9cb76b5b","_score":1.0,"_source":{"embedding_chunks":["Electricity bill, March 2026\n\nNorthgrid Energy. Customer: Ms Anika Patel. Account number 4417 2290 18. Billing period 1 to 31 March 2026. Supply at 14 Elm Street, Leeds LS6 2QT. Electricity used: 312 kWh at 28.6p per kWh. Standing charge £14.20. Amount due £103.43, collected by direct debit on 15 April 2026.","Record of electricity usage","billing details","payment method"],"uses":["Record of electricity usage","billing details","payment method"],"title":"Electricity bill, March 2026"}},{"_index":"documents-v2","_id":"8f111806-54a9-4a0f-ace8-30f4ebe92aba","_score":1.0,"_source":{"embedding_chunks":["Passport scan\n\nUnited Kingdom of Great Britain and Northern Ireland. Passport number 533401872. Surname: Patel. Given names: Anika. Nationality: British citizen. Date of birth: 12 May 1984. Place of birth: Leeds. Date of issue: 3 June 2021. Date of expiry: 3 June 2031. Issuing authority: HMPO.","Identification","travel authorization","document validity","holder information"],"uses":["Identification","travel authorization","document validity","holder information"],"title":"Passport scan"}},{"_index":"documents-v2","_id":"743236d3-1cf6-4aaa-80fa-4a022cdbd992","_score":1.0,"_source":{"embedding_chunks":["Portfolio review, first quarter 2026\n\nHoldings at 31 March 2026: global equity fund 58%, UK government gilts 22%, corporate bonds 12%, cash 8%. Return for the quarter 2.4% against a benchmark of 2.1%. Recommendation: reduce equities by 3 points and add to gilts. Next review in July 2026.","Portfolio performance analysis","investment strategy adjustment","financial data"],"uses":["Portfolio performance analysis","investment strategy adjustment","financial data"],"title":"Portfolio review, first quarter 2026"}},{"_index":"documents-v2","_id":"d2e33b4e-103d-46c6-901a-981e9bb59a2e","_score":1.0,"_source":{"embedding_chunks":["Garden maintenance notes\n\nTrim the beech hedge back to shape in late summer and clear the clippings from the borders. Sow tomato and pepper seedlings indoors in early spring and harden them off before planting out.","instructions","maintenance schedule","gardening tasks"],"uses":["instructions","maintenance schedule","gardening tasks"],"title":"Garden maintenance notes"}}]}}
(exit 0)
````

### `smoke/21-up.txt`

````
docker compose build api
#1 [internal] load local bake definitions
#1 reading from stdin 410B done
#1 DONE 0.0s

#2 [internal] load build definition from Dockerfile
#2 transferring dockerfile: 853B 0.1s done
#2 DONE 0.1s

#3 [internal] load metadata for docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#3 DONE 0.0s

#4 [internal] load metadata for ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#4 DONE 0.0s

#5 [internal] load .dockerignore
#5 transferring context: 33B
#5 transferring context: 406B 0.1s done
#5 DONE 0.1s

#6 FROM ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f
#6 DONE 0.0s

#7 [python 1/1] FROM docker.io/library/python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
#7 DONE 0.0s

#8 [internal] load build context
#8 transferring context: 3.18kB 0.4s done
#8 DONE 0.4s

#9 [base 2/3] WORKDIR /app
#9 CACHED

#10 [runtime 3/4] COPY --from=build /opt/venv /opt/venv
#10 CACHED

#11 [runtime 1/4] RUN useradd --system --uid 10001 app
#11 CACHED

#12 [base 3/3] COPY pyproject.toml uv.lock ./
#12 CACHED

#13 [build 1/1] RUN uv sync --locked --no-dev
#13 CACHED

#14 [runtime 2/4] WORKDIR /app
#14 CACHED

#15 [base 1/3] COPY --from=ghcr.io/astral-sh/uv:0.13.10@sha256:a3ea1357342c1a4bf9a0c53a3deb1b55379aefa037338d8113d5771efa01774f /uv /usr/local/bin/uv
#15 CACHED

#16 [runtime 4/4] COPY app ./app
#16 CACHED

#17 exporting to image
#17 exporting layers done
#17 writing image sha256:aa80a9aa021b917dffdd1f604ae145b0fb63498f76fd5e9e01fc034834c22309 done
#17 naming to docker.io/library/nevis-search-api:runtime done
#17 DONE 0.0s

#18 resolving provenance for metadata file
#18 DONE 0.0s
 api  Built
docker compose up -d --wait --force-recreate api
 Container nevis-opensearch-1  Running
 Container nevis-ollama-1  Running
 Container nevis-api-1  Recreate
 Container nevis-api-1  Recreated
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-api-1  Starting
 Container nevis-api-1  Started
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
docker compose up -d --wait
 Container nevis-ollama-1  Running
 Container nevis-opensearch-1  Running
 Container nevis-api-1  Running
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
 Container nevis-opensearch-1  Healthy
(exit 0)
````

### `smoke/22-cosine.txt`

````
model MxQSV6IBlCfuYN5o9V4K; cosine of each stored uses phrase with q='address proof' and q='utility bill'
Electricity bill, March 2026 | Record of electricity usage | address proof 0.094 | utility bill 0.424
Electricity bill, March 2026 | billing details | address proof 0.277 | utility bill 0.458
Electricity bill, March 2026 | payment method | address proof 0.103 | utility bill 0.319
Passport scan | Identification | address proof 0.195 | utility bill 0.187
Passport scan | travel authorization | address proof 0.232 | utility bill 0.155
Passport scan | document validity | address proof 0.175 | utility bill 0.051
Passport scan | holder information | address proof 0.287 | utility bill 0.124
Portfolio review, first quarter 2026 | Portfolio performance analysis | address proof 0.090 | utility bill 0.050
Portfolio review, first quarter 2026 | investment strategy adjustment | address proof 0.075 | utility bill 0.028
Portfolio review, first quarter 2026 | financial data | address proof 0.140 | utility bill 0.248
Garden maintenance notes | instructions | address proof 0.221 | utility bill 0.043
Garden maintenance notes | maintenance schedule | address proof 0.065 | utility bill 0.206
Garden maintenance notes | gardening tasks | address proof 0.055 | utility bill 0.098
(exit 0)
````

### `smoke/18-api-logs.txt`

````
api-1  | {"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Started server process [1]", "timestamp": "2026-12-08T19:13:08.235696+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Waiting for application startup.", "timestamp": "2026-12-08T19:13:08.236011+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Waiting up to 120.0 s for OpenSearch to report yellow or green", "timestamp": "2026-12-08T19:13:08.259827+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "OpenSearch cluster is green", "timestamp": "2026-12-08T19:13:08.268425+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Set cluster setting plugins.ml_commons.only_run_on_ml_node to false", "timestamp": "2026-12-08T19:13:08.358254+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.cluster", "event": "Set cluster setting action.auto_create_index to -client-emails*,-clients*,-documents*,+*", "timestamp": "2026-12-08T19:13:08.410734+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Registering embedding model huggingface/sentence-transformers/all-MiniLM-L6-v2 version 1.0.2", "timestamp": "2026-12-08T19:13:08.438918+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task MRQSV6IBlCfuYN5o8F7P not ready (attempt 1, task CREATED); retrying in 0.5 s", "timestamp": "2026-12-08T19:13:08.851810+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task MRQSV6IBlCfuYN5o8F7P not ready (attempt 2, task CREATED); retrying in 1.0 s", "timestamp": "2026-12-08T19:13:09.358208+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task MRQSV6IBlCfuYN5o8F7P not ready (attempt 3, task CREATED); retrying in 2.0 s", "timestamp": "2026-12-08T19:13:10.364187+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task MRQSV6IBlCfuYN5o8F7P not ready (attempt 4, task CREATED); retrying in 4.0 s", "timestamp": "2026-12-08T19:13:12.371319+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task MRQSV6IBlCfuYN5o8F7P not ready (attempt 5, task CREATED); retrying in 5.0 s", "timestamp": "2026-12-08T19:13:16.380114+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task MRQSV6IBlCfuYN5o8F7P not ready (attempt 6, task CREATED); retrying in 5.0 s", "timestamp": "2026-12-08T19:13:21.390382+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task MRQSV6IBlCfuYN5o8F7P not ready (attempt 7, task CREATED); retrying in 5.0 s", "timestamp": "2026-12-08T19:13:26.396955+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Deploying embedding model MxQSV6IBlCfuYN5o9V4K", "timestamp": "2026-12-08T19:13:31.416476+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task NRQTV6IBlCfuYN5oSV4h not ready (attempt 1, task CREATED); retrying in 0.5 s", "timestamp": "2026-12-08T19:13:31.460611+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task NRQTV6IBlCfuYN5oSV4h not ready (attempt 2, task RUNNING); retrying in 1.0 s", "timestamp": "2026-12-08T19:13:31.967255+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task NRQTV6IBlCfuYN5oSV4h not ready (attempt 3, task RUNNING); retrying in 2.0 s", "timestamp": "2026-12-08T19:13:32.973137+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task NRQTV6IBlCfuYN5oSV4h not ready (attempt 4, task RUNNING); retrying in 4.0 s", "timestamp": "2026-12-08T19:13:34.979429+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task NRQTV6IBlCfuYN5oSV4h not ready (attempt 5, task RUNNING); retrying in 5.0 s", "timestamp": "2026-12-08T19:13:38.987702+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "ML Commons task NRQTV6IBlCfuYN5oSV4h not ready (attempt 6, task RUNNING); retrying in 5.0 s", "timestamp": "2026-12-08T19:13:43.996062+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.embedding_model", "event": "Embedding model MxQSV6IBlCfuYN5o9V4K is deployed", "timestamp": "2026-12-08T19:13:49.010182+00:00"}
api-1  | {"request_id": null, "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/_ingest/pipeline/documents-ingest [status:404 request:0.003s]", "timestamp": "2026-12-08T19:13:49.013064+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.pipelines", "event": "Created ingest pipeline documents-ingest version 3 with model MxQSV6IBlCfuYN5o9V4K", "timestamp": "2026-12-08T19:13:49.253741+00:00"}
api-1  | {"request_id": null, "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/_search/pipeline/documents-hybrid [status:404 request:0.003s]", "timestamp": "2026-12-08T19:13:49.257150+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.pipelines", "event": "Created search pipeline documents-hybrid version 1 with model MxQSV6IBlCfuYN5o9V4K", "timestamp": "2026-12-08T19:13:49.303401+00:00"}
api-1  | {"request_id": null, "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/client-emails [status:404 request:0.005s]", "timestamp": "2026-12-08T19:13:49.308698+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.indices", "event": "Created index client-emails-v1 with alias client-emails at schema version 1", "timestamp": "2026-12-08T19:13:49.474219+00:00"}
api-1  | {"request_id": null, "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/clients [status:404 request:0.003s]", "timestamp": "2026-12-08T19:13:49.477575+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.indices", "event": "Created index clients-v1 with alias clients at schema version 1", "timestamp": "2026-12-08T19:13:49.658383+00:00"}
api-1  | {"request_id": null, "level": "WARNING", "logger": "opensearch", "event": "GET http://opensearch:9200/documents [status:404 request:0.003s]", "timestamp": "2026-12-08T19:13:49.661175+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.indices", "event": "Created index documents-v2 with alias documents at schema version 2", "timestamp": "2026-12-08T19:13:49.865655+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling summary model qwen2.5:1.5b into Ollama (up to 900.0 s)", "timestamp": "2026-12-08T19:13:49.883887+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling manifest", "timestamp": "2026-12-08T19:13:49.885972+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589", "timestamp": "2026-12-08T19:13:51.189463+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 110 of 986 MB (11%)", "timestamp": "2026-12-08T19:14:01.208598+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 226 of 986 MB (23%)", "timestamp": "2026-12-08T19:14:11.228642+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 339 of 986 MB (34%)", "timestamp": "2026-12-08T19:14:21.248422+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 455 of 986 MB (46%)", "timestamp": "2026-12-08T19:14:31.268571+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 572 of 986 MB (58%)", "timestamp": "2026-12-08T19:14:41.288566+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 685 of 986 MB (70%)", "timestamp": "2026-12-08T19:14:51.309036+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 803 of 986 MB (81%)", "timestamp": "2026-12-08T19:15:01.328652+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 183715c43589: 916 of 986 MB (93%)", "timestamp": "2026-12-08T19:15:11.348512+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 66b9ea09bd5b", "timestamp": "2026-12-08T19:15:17.659267+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling eb4402837c78", "timestamp": "2026-12-08T19:15:18.205870+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 832dd9e00a68", "timestamp": "2026-12-08T19:15:18.760823+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: pulling 377ac4d7aeef: 0 of 0 MB (100%)", "timestamp": "2026-12-08T19:15:19.061976+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: verifying sha256 digest", "timestamp": "2026-12-08T19:15:19.062314+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: writing manifest", "timestamp": "2026-12-08T19:15:21.252425+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulling qwen2.5:1.5b: success", "timestamp": "2026-12-08T19:15:21.254409+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.steps.summary_model", "event": "Pulled summary model qwen2.5:1.5b", "timestamp": "2026-12-08T19:15:21.313575+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "app.bootstrap.runner", "event": "Startup check passed", "timestamp": "2026-12-08T19:15:21.313874+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Application startup complete.", "timestamp": "2026-12-08T19:15:21.314158+00:00"}
api-1  | {"request_id": null, "level": "INFO", "logger": "uvicorn.error", "event": "Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)", "timestamp": "2026-12-08T19:15:21.314508+00:00"}
api-1  | {"request_id": "5da9941c-a06a-455b-ae54-f6e1204fee86", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients", "status": 201, "duration_ms": 733.41, "timestamp": "2026-12-08T19:15:27.582856+00:00"}
api-1  | {"request_id": "5fab47c6-1910-49d9-853b-7e6b55704571", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients", "status": 201, "duration_ms": 990.9, "timestamp": "2026-12-08T19:15:28.596223+00:00"}
api-1  | {"request_id": "57d33c14-4bc8-444b-bf53-1384c8e65feb", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients", "status": 201, "duration_ms": 988.29, "timestamp": "2026-12-08T19:15:29.608255+00:00"}
api-1  | {"request_id": "1c60d055-6f96-42cc-a822-ed775bc73f75", "level": "INFO", "logger": "app.services.documents", "event": "Document created", "context": {"client_id": "5f58162a-f137-4f87-b37c-3eae323cb1c1", "document_id": "f374ce11-6fc7-4455-9068-e8ec9cb76b5b"}, "summary_seconds": 4.867, "uses_seconds": 1.331, "save_seconds": 0.995, "timestamp": "2026-12-08T19:15:36.829911+00:00"}
api-1  | {"request_id": "1c60d055-6f96-42cc-a822-ed775bc73f75", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/5f58162a-f137-4f87-b37c-3eae323cb1c1/documents", "status": 201, "duration_ms": 7202.88, "timestamp": "2026-12-08T19:15:36.830629+00:00"}
api-1  | {"request_id": "aee7b413-cf0b-4731-a2a6-cbc9df47906d", "level": "INFO", "logger": "app.services.documents", "event": "Document created", "context": {"client_id": "5f58162a-f137-4f87-b37c-3eae323cb1c1", "document_id": "8f111806-54a9-4a0f-ace8-30f4ebe92aba"}, "summary_seconds": 1.688, "uses_seconds": 0.739, "save_seconds": 0.557, "timestamp": "2026-12-08T19:15:39.847407+00:00"}
api-1  | {"request_id": "aee7b413-cf0b-4731-a2a6-cbc9df47906d", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/5f58162a-f137-4f87-b37c-3eae323cb1c1/documents", "status": 201, "duration_ms": 2990.3, "timestamp": "2026-12-08T19:15:39.848070+00:00"}
api-1  | {"request_id": "04c7c55e-543d-41a6-9f55-f52f2ca49347", "level": "INFO", "logger": "app.services.documents", "event": "Document created", "context": {"client_id": "5f58162a-f137-4f87-b37c-3eae323cb1c1", "document_id": "743236d3-1cf6-4aaa-80fa-4a022cdbd992"}, "summary_seconds": 3.222, "uses_seconds": 0.753, "save_seconds": 1.015, "timestamp": "2026-12-08T19:15:44.866473+00:00"}
api-1  | {"request_id": "04c7c55e-543d-41a6-9f55-f52f2ca49347", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/5f58162a-f137-4f87-b37c-3eae323cb1c1/documents", "status": 201, "duration_ms": 4995.77, "timestamp": "2026-12-08T19:15:44.867098+00:00"}
api-1  | {"request_id": "560822a3-72e3-47e1-a094-c3821a079a63", "level": "INFO", "logger": "app.services.documents", "event": "Document created", "context": {"client_id": "5f58162a-f137-4f87-b37c-3eae323cb1c1", "document_id": "d2e33b4e-103d-46c6-901a-981e9bb59a2e"}, "summary_seconds": 1.542, "uses_seconds": 0.467, "save_seconds": 0.974, "timestamp": "2026-12-08T19:15:47.881747+00:00"}
api-1  | {"request_id": "560822a3-72e3-47e1-a094-c3821a079a63", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "POST", "path": "/clients/5f58162a-f137-4f87-b37c-3eae323cb1c1/documents", "status": 201, "duration_ms": 2988.48, "timestamp": "2026-12-08T19:15:47.882483+00:00"}
api-1  | {"request_id": "ef0b7bc8-ebbb-40ad-99c4-5fae5d8e7e79", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 106.63, "timestamp": "2026-12-08T19:15:48.008512+00:00"}
api-1  | {"request_id": "c433ab2c-6662-4677-8082-d568ae8ae1ac", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 28.21, "timestamp": "2026-12-08T19:15:48.054426+00:00"}
api-1  | {"request_id": "738debe4-ca50-412b-99b6-3357e664d5be", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 49.6, "timestamp": "2026-12-08T19:15:48.122615+00:00"}
api-1  | {"request_id": "a0a5e710-aed5-42c0-b79c-71f2167d6ac7", "level": "INFO", "logger": "app.api.middleware", "event": "Request handled", "method": "GET", "path": "/search", "status": 200, "duration_ms": 28.92, "timestamp": "2026-12-08T19:15:48.170238+00:00"}
````

### `smoke/19-log-check.txt`

````
api log lines: 69
'john.doe@neviswealth.com' (case-insensitive): 0
'anika.patel@example.com' (case-insensitive): 0
'mary.smith@example.com' (case-insensitive): 0
'Northgrid' (case-insensitive): 0
'Elm Street' (case-insensitive): 0
'proof of address' (case-insensitive): 0
'Proof of' (case-insensitive): 0
'address proof' (case-insensitive): 0
'Portugal' (case-insensitive): 0
key in any output file: 0
````

### `o40-final.txt`

````
$ make check 2>&1 | tail -n 8

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1560      0    270      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1249 passed, 81 deselected in 40.75s =====================
(exit 0)

$ git status --short; git branch --show-current
 M README.md
 M app/bootstrap/pipelines.py
 D app/bootstrap/resources/pipelines/documents-ingest.v2.json
 M app/repositories/documents.py
 M meta/research/2026-12-01-search-api-architecture.md
 M tests/integration/test_documents.py
 M tests/integration/test_documents_repository.py
 M tests/integration/test_pipelines.py
 M tests/integration/test_search.py
 M tests/unit/test_documents_repository.py
 M tests/unit/test_pipelines.py
?? app/bootstrap/resources/pipelines/documents-ingest.v3.json
?? meta/evaluation/0050/
?? meta/notes/2026-12-08-0050-per-phrase-uses-chunks.md
?? meta/plans/2026-12-08-0050-per-phrase-uses-chunks.md
?? meta/tickets/0050-per-phrase-uses-chunks.md
ticket/0050-per-phrase-uses-chunks
(exit 0)

$ docker compose ps --format '{{.Name}} {{.Status}}'
nevis-api-1 Up About a minute (healthy)
nevis-ollama-1 Up 5 minutes (healthy)
nevis-opensearch-1 Up 5 minutes (healthy)
(exit 0)

````

## Threshold 0.56

Added after the evaluation: the user chose per-phrase chunks with
`SEARCH_DOCUMENT_MIN_SIMILARITY=0.56`. Run after commit `8821c2b`.

| Check | Expected | Got | Output |
|---|---|---|---|
| `make check` with the three default tests moved to 0.56 | red | 4 failed: `test_search_returns_both_kinds_merged`, `test_defaults_follow_the_design`, `test_env_example_lists_every_setting_with_its_default`, `test_both_searches_run_with_the_settings_and_their_results_merge` (the `(exit 0)` is `grep`'s, at the end of the pipe; make printed `Error 1`) | `o50` |
| `make check` with 0.56 in `app/config.py` and `.env.example` | pass | 1249 passed, 100% coverage | `o51` |
| `make test-integration` | pass, including the seeded "address proof" test | 81 passed; `test_address_proof_returns_the_bill_through_one_phrase_of_its_uses_line` passes at 0.56 (the "proof of address" chunk scores 0.948) | `o52` |
| `make up` on the dev stack (no clean, v3 data from the smoke test) | healthy, 0.56 | `/health` 200; the api's settings give 0.56 | `smoke056/01` |
| `q=NevisWealth` | John Doe | John Doe only | `smoke056/10` |
| `q=address proof` | the bill only if its line names the use | Mary Smith only (the bill's phrases don't name it; best 0.277) | `smoke056/11` |
| `q=utility bill` | Mary, then the bill | Mary, then the bill (the bill's content chunk scores 0.58) | `smoke056/12` |
| `q=holiday in Portugal` | `[]` | `[]` | `smoke056/13` |

The four searches give the same results as at 0.45 (section above). The
dev stack's `.env` has no `SEARCH_DOCUMENT_MIN_SIMILARITY` line, so the new
default applies.

### `o50-red-056.txt`

````
$ git log --oneline -1; git status --short
8821c2b Per-phrase uses chunks with evaluation and smoke test (ticket 0050, not yet accepted)
 M tests/component/test_search.py
 M tests/unit/test_config.py
 M tests/unit/test_search_service.py
(exit 0)

$ make check 2>&1 | grep -E '^(FAILED|ERROR)|passed|failed|Error'
All checks passed!
E       AssertionError: assert [('John Doe', 10, 0.45)] == [('John Doe', 10, 0.56)]
tests/component/test_search.py:93: AssertionError
E       AssertionError: assert {'api_keys': ...': 120.0, ...} == {'api_keys': ...ds': 120, ...}
tests/unit/test_config.py:69: AssertionError
E       AssertionError: assert {'api_keys': ...': 120.0, ...} == {'api_keys': ...ds': 120, ...}
tests/unit/test_config.py:484: AssertionError
E       AssertionError: assert [('utility bill', 10, 0.45)] == [('utility bill', 10, 0.56)]
tests/unit/test_search_service.py:97: AssertionError
FAILED tests/component/test_search.py::test_search_returns_both_kinds_merged
FAILED tests/unit/test_config.py::test_defaults_follow_the_design - Assertion...
FAILED tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default
FAILED tests/unit/test_search_service.py::test_both_searches_run_with_the_settings_and_their_results_merge
================ 4 failed, 1245 passed, 81 deselected in 42.54s ================
make: *** [Makefile:89: check] Error 1
(exit 0)

````

### `o51-green-check-056.txt`

````
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
133 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 129 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1330 items / 81 deselected / 1249 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  4%]
tests/component/test_documents.py ...............                        [  5%]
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
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 48%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 52%]
tests/unit/test_document_service.py ...................                  [ 53%]
tests/unit/test_documents_repository.py .......................          [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 58%]
tests/unit/test_fake_repositories.py ............                        [ 59%]
tests/unit/test_health.py ....................                           [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 65%]
tests/unit/test_middleware.py ...............                            [ 67%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 68%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 77%]
...................                                                      [ 79%]
tests/unit/test_repositories.py ........................................ [ 82%]
.............................                                            [ 85%]
tests/unit/test_rrf.py ........                                          [ 85%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 89%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1560      0    270      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1249 passed, 81 deselected in 41.24s =====================
(exit 0)

````

### `o52-green-integration-056.txt`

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
 Container nevis-test-opensearch-1  Created
 Container nevis-test-ollama-1  Created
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
collected 1330 items / 1249 deselected / 81 selected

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

=============== 81 passed, 1249 deselected in 148.23s (0:02:28) ================
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-opensearch-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Container nevis-test-opensearch-1  Stopped
 Container nevis-test-opensearch-1  Removing
 Container nevis-test-opensearch-1  Removed
 Network nevis-test_search  Removing
 Network nevis-test_llm  Removing
 Volume nevis-test_opensearch-data  Removing
 Volume nevis-test_opensearch-data  Removed
 Network nevis-test_search  Removed
 Network nevis-test_llm  Removed
(exit 0)

````

### `smoke056/01-up.txt`

````
$ make up 2>&1 | tail -n 6
 Container nevis-opensearch-1  Waiting
 Container nevis-ollama-1  Waiting
 Container nevis-api-1  Waiting
 Container nevis-opensearch-1  Healthy
 Container nevis-api-1  Healthy
 Container nevis-ollama-1  Healthy
(exit 0)

health after 1 tries: 200
$ docker compose exec -T api python -c 'from app.config import Settings; print(Settings().search_document_min_similarity)'
0.56
(exit 0)

````

### `smoke056/10-search-neviswealth.txt`

````
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=NevisWealth'
status: 200
[{"type":"client","client":{"id":"bb9f6490-a928-4978-b404-3c498dac719f","first_name":"John","last_name":"Doe","email":"john.doe@neviswealth.com","description":"Advisor at Nevis Wealth","social_links":["https://www.linkedin.com/in/johndoe"]}}]
(exit 0)
````

### `smoke056/11-search-address-proof.txt`

````
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=address%20proof'
status: 200
[{"type":"client","client":{"id":"4fedc5ae-b174-43cf-93d5-57ea6f7394a1","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}}]
(exit 0)
````

### `smoke056/12-search-utility-bill.txt`

````
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=utility%20bill'
status: 200
[{"type":"client","client":{"id":"4fedc5ae-b174-43cf-93d5-57ea6f7394a1","first_name":"Mary","last_name":"Smith","email":"mary.smith@example.com","description":"Sent a utility bill as proof of her new address","social_links":[]}},{"type":"document","document":{"id":"f374ce11-6fc7-4455-9068-e8ec9cb76b5b","client_id":"5f58162a-f137-4f87-b37c-3eae323cb1c1","title":"Electricity bill, March 2026","created_at":"2026-12-08T19:15:35.834817Z","summary":"Ms Anika Patel's electricity bill for March 2026 shows usage of 312 kWh at 28.6 pence per kWh, standing charge of £14.20, and an amount due of £103.43 collected by direct debit on April 15, 2026."}}]
(exit 0)
````

### `smoke056/13-search-holiday.txt`

````
$ curl -H 'X-API-Key: <key>' 'http://127.0.0.1:8000/search?q=holiday%20in%20Portugal'
status: 200
[]
(exit 0)
````

### `smoke056/19-key-check.txt`

````
key in any output file: 0
````
