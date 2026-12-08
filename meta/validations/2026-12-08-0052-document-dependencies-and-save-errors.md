---
date: "2026-12-08T23:59:00+00:00"
type: validation
ticket: "0052"
---

# 0052: Document Dependencies and Save Errors, Validation

Run in WSL Ubuntu in the lane A worktree `/mnt/f/Nevis-lanes/lane-a`, on
branch `ticket/0052-document-dependencies-and-save-errors` (from `master`
`f8d99f5`), from scripts in
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\l52\`,
each run as `MSYS_NO_PATHCONV=1 wsl -d Ubuntu -- bash <script>`. Each script
sources `pre.sh`, which `cd`s to the worktree, sets `GIT_DIR` and
`GIT_WORK_TREE`, and defines
`run() { printf '$ %s\n' "$1"; eval "$1" 2>&1; printf '(exit %s)\n\n' "$?"; }`.
Every WSL call exited 0. Each block below is an output file, copied verbatim
by `s05-validation.sh`. The user chose option 1 (every OpenSearch error
answer stays `503`), so the plan's option-2 phase was not run.

## Results

| Check | Expected | Got | Output |
|---|---|---|---|
| Branch | from `f8d99f5`, only tests changed | yes | `o01` |
| `make check`, tests first | red | lint: one line too long in a new test | `o02` |
| `make test-unit`, `make test-component`, tests first | red | collection errors: `ImportError: cannot import name 'get_summarizer' from 'app.api.dependencies'` | `o03`, `o04` |
| Stub `get_summarizer` raising `NotImplementedError` in `app/api/dependencies.py`, so the other tests run | stub only | diff of the stub | `o05` |
| `make check` with the stub | red | `ruff format --check`: one test to reformat | `o06` |
| `make test-unit` with the stub | red for the intended reasons | 9 failed: dependency stub, service outcome-unknown log line, `SerializationError` escaped, 4 answers not `created` accepted, timed-out and dropped save not `WriteOutcomeUnknown` | `o07` |
| `make test-component` with the stub | red | 14 failed: every `POST /clients/{id}/documents` test, as the route still used its own `get_documents` and `get_summarizer`, so the overrides on `app.api.dependencies` had no effect | `o08` |
| `make check` after the code | pass | 1256 passed, 100% coverage, ruff and mypy clean | `o09` |
| `make test-integration` after the code | pass | 81 passed; `nevis-test` stack removed | `o10` |
| Dev stack `nevis` untouched, files changed | running, as listed | api, ollama, opensearch healthy; 10 files modified, this record new | `o11` |

The two integration tests in `tests/integration/test_documents_repository.py`
that asserted the removed `fields` (`status_code`, `opensearch_error`) were
changed to assert the same values on the kept cause, a `TransportError`, and
that the error is a plain `DependencyUnavailable`. They were changed after
the code, before the one integration run, so no red integration run exists.

## Outputs

### o01-branch

````text
$ git rev-parse --abbrev-ref HEAD && git log -1 --format=%h
ticket/0052-document-dependencies-and-save-errors
f8d99f5
(exit 0)

$ git status --short
 M tests/component/test_documents.py
 M tests/fakes.py
 M tests/unit/test_document_dependencies.py
 M tests/unit/test_document_service.py
 M tests/unit/test_documents_repository.py
(exit 0)

````

### o02-red-check

````text
$ make check
docker compose run --rm tools ruff check
E501 Line too long (101 > 100)
   --> tests/unit/test_documents_repository.py:253:101
    |
253 | async def save_against(settings_for: SettingsFor, url: str, seconds: float) -> DependencyUnavailable:
    |                                                                                                     ^
254 |     async with build_opensearch(settings_for(url, seconds)) as client:
255 |         with pytest.raises(DependencyUnavailable) as raised:
    |

Found 1 error.

make: *** [Makefile:67: lint] Error 1
(exit 2)

````

### o03-red-unit

````text
$ make test-unit
docker compose run --rm tools pytest -m unit
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1320 items / 2 errors / 224 deselected / 1096 selected

==================================== ERRORS ====================================
______________ ERROR collecting tests/component/test_documents.py ______________
ImportError while importing test module '/app/tests/component/test_documents.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/component/test_documents.py:9: in <module>
    from app.api.dependencies import get_clients, get_documents, get_summarizer
E   ImportError: cannot import name 'get_summarizer' from 'app.api.dependencies' (/app/app/api/dependencies.py). Did you mean: 'summarizer'?
__________ ERROR collecting tests/unit/test_document_dependencies.py ___________
ImportError while importing test module '/app/tests/unit/test_document_dependencies.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_document_dependencies.py:4: in <module>
    from app.api.dependencies import get_documents, get_summarizer
E   ImportError: cannot import name 'get_summarizer' from 'app.api.dependencies' (/app/app/api/dependencies.py). Did you mean: 'summarizer'?
=========================== short test summary info ============================
ERROR tests/component/test_documents.py
ERROR tests/unit/test_document_dependencies.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 224 deselected, 2 errors in 12.29s ======================

make: *** [Makefile:77: test-unit] Error 2
(exit 2)

````

### o04-red-component

````text
$ make test-component
docker compose run --rm tools pytest -m component
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1320 items / 2 errors / 1177 deselected / 143 selected

==================================== ERRORS ====================================
______________ ERROR collecting tests/component/test_documents.py ______________
ImportError while importing test module '/app/tests/component/test_documents.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/component/test_documents.py:9: in <module>
    from app.api.dependencies import get_clients, get_documents, get_summarizer
E   ImportError: cannot import name 'get_summarizer' from 'app.api.dependencies' (/app/app/api/dependencies.py). Did you mean: 'summarizer'?
__________ ERROR collecting tests/unit/test_document_dependencies.py ___________
ImportError while importing test module '/app/tests/unit/test_document_dependencies.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests/unit/test_document_dependencies.py:4: in <module>
    from app.api.dependencies import get_documents, get_summarizer
E   ImportError: cannot import name 'get_summarizer' from 'app.api.dependencies' (/app/app/api/dependencies.py). Did you mean: 'summarizer'?
=========================== short test summary info ============================
ERROR tests/component/test_documents.py
ERROR tests/unit/test_document_dependencies.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!!
====================== 1177 deselected, 2 errors in 8.49s ======================

make: *** [Makefile:80: test-component] Error 2
(exit 2)

````

### o05-stub-diff

````text
$ git diff -- app/
diff --git a/app/api/dependencies.py b/app/api/dependencies.py
index fd99f78..51978a3 100644
--- a/app/api/dependencies.py
+++ b/app/api/dependencies.py
@@ -9,6 +9,7 @@ from app.config import Settings
 from app.repositories.clients import Clients, OpenSearchClients
 from app.repositories.documents import Documents, OpenSearchDocuments
 from app.repositories.emails import EmailReservations, OpenSearchEmailReservations
+from app.summarizer.protocol import Summarizer
 
 API_KEY_HEADER = APIKeyHeader(name="X-API-Key", scheme_name="ApiKey", auto_error=False)
 
@@ -37,6 +38,10 @@ def get_documents(startup: Annotated[StartupContext, Depends(get_startup)]) -> D
     return OpenSearchDocuments(startup.opensearch)
 
 
+def get_summarizer(startup: Annotated[StartupContext, Depends(get_startup)]) -> Summarizer:
+    raise NotImplementedError
+
+
 async def require_api_key(
     api_key: Annotated[str | None, Security(API_KEY_HEADER)],
     settings: Annotated[Settings, Depends(get_settings)],
(exit 0)

````

### o06-red-check-stub

````text
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
unformatted: File would be reformatted
   --> tests/unit/test_documents_repository.py:206:26
    |
205 |
    - @pytest.mark.parametrize(
    -     "answer", [{}, {"_id": "x", "result": "updated"}, [], "created"], ids=str
    - )
206 + @pytest.mark.parametrize("answer", [{}, {"_id": "x", "result": "updated"}, [], "created"], ids=str)
207 | async def test_an_answer_that_is_not_created_is_unexpected(answer: object) -> None:
    |

1 file would be reformatted, 132 files already formatted

make: *** [Makefile:68: lint] Error 1
(exit 2)

````

### o07-red-unit-stub

````text
$ make test-unit
docker compose run --rm tools pytest -m unit
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1337 items / 240 deselected / 1097 selected

tests/unit/steps/test_cluster.py ....................................    [  3%]
tests/unit/steps/test_embedding_model.py ........................        [  5%]
tests/unit/steps/test_indices.py ......................                  [  7%]
tests/unit/steps/test_order.py .                                         [  7%]
tests/unit/steps/test_pipelines.py .................                     [  9%]
tests/unit/steps/test_summary_model.py ................                  [ 10%]
tests/unit/test_asgi.py .......                                          [ 11%]
tests/unit/test_client_schemas.py ...................................... [ 14%]
........................................................................ [ 21%]
..........................                                               [ 23%]
tests/unit/test_client_service.py ..........                             [ 24%]
tests/unit/test_config.py .............................................. [ 28%]
........................................................................ [ 35%]
...........................................................              [ 40%]
tests/unit/test_context.py ..                                            [ 40%]
tests/unit/test_dependencies.py ............                             [ 41%]
tests/unit/test_document_dependencies.py F                               [ 42%]
tests/unit/test_document_schemas.py ...................................  [ 45%]
tests/unit/test_document_service.py ...................F.                [ 47%]
tests/unit/test_documents_repository.py ...............FFFFF.FF....      [ 49%]
tests/unit/test_domain_errors.py ..........                              [ 50%]
tests/unit/test_errors.py ...............                                [ 51%]
tests/unit/test_evaluation_report.py ...............                     [ 53%]
tests/unit/test_fake_repositories.py ............                        [ 54%]
tests/unit/test_health.py ....................                           [ 56%]
tests/unit/test_indices.py .........................                     [ 58%]
tests/unit/test_logging.py ...................                           [ 60%]
tests/unit/test_main.py ..........                                       [ 61%]
tests/unit/test_middleware.py ...............                            [ 62%]
tests/unit/test_ollama.py ........                                       [ 63%]
tests/unit/test_opensearch.py .....                                      [ 63%]
tests/unit/test_pipelines.py .........                                   [ 64%]
tests/unit/test_redaction.py ........................................... [ 68%]
........................................................................ [ 74%]
...................                                                      [ 76%]
tests/unit/test_repositories.py ........................................ [ 80%]
.............................                                            [ 82%]
tests/unit/test_rrf.py ........                                          [ 83%]
tests/unit/test_runner.py ........                                       [ 84%]
tests/unit/test_search_queries.py .............                          [ 85%]
tests/unit/test_search_query.py .....................                    [ 87%]
tests/unit/test_search_repositories.py ................................  [ 90%]
tests/unit/test_search_service.py ........                               [ 91%]
tests/unit/test_summarizer.py .......................................... [ 94%]
.......................................................                  [100%]

=================================== FAILURES ===================================
________________ test_the_dependencies_use_the_startup_clients _________________

settings = Settings(api_keys=(SecretStr('**********'),), request_body_max_bytes=262144, opensearch_url='http://opensearch:9200', ...ct', 'embedding_chunks': 'redact', 'q': 'redact', 'query': 'redact', 'query_text': 'redact'}, log_redact_hmac_key=None)

    async def test_the_dependencies_use_the_startup_clients(settings: Settings) -> None:
        async with (
            AsyncOpenSearch(hosts=["http://opensearch.invalid:9200"]) as opensearch,
            httpx.AsyncClient() as ollama,
        ):
            context = StartupContext(settings, opensearch, ollama)
            documents = get_documents(context)
>           summarizer = get_summarizer(context)
                         ^^^^^^^^^^^^^^^^^^^^^^^

tests/unit/test_document_dependencies.py:18: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

startup = StartupContext(settings=Settings(api_keys=(SecretStr('**********'),), request_body_max_bytes=262144, opensearch_url='h...: 'opensearch.invalid', 'port': 9200}])>, ollama=<httpx.AsyncClient object at 0x7e9fd9c37500>, embedding_model_id=None)

    def get_summarizer(startup: Annotated[StartupContext, Depends(get_startup)]) -> Summarizer:
>       raise NotImplementedError
E       NotImplementedError

app/api/dependencies.py:42: NotImplementedError
________ test_a_failed_save_is_raised_and_logs_the_ids[outcome-unknown] ________

client_id = 'd0af3efa-94d3-4ea1-801b-c60a84366450'
clients = <tests.fakes.FakeClients object at 0x7e9fd9c36060>
summarizer = <tests.fakes.FakeSummarizer object at 0x7e9fd9c353d0>
documents = <tests.fakes.FakeDocuments object at 0x7e9fd9c34260>
caplog = <_pytest.logging.LogCaptureFixture object at 0x7e9fd9c35730>
error = WriteOutcomeUnknown('opensearch')
message = 'Document save outcome unknown; it may be stored'

    @pytest.mark.parametrize(
        ("error", "message"),
        [
            (DependencyUnavailable("opensearch"), "Document not saved"),
            (WriteOutcomeUnknown("opensearch"), "Document save outcome unknown; it may be stored"),
            (RuntimeError("boom"), "Document not saved"),
        ],
        ids=["failed", "outcome-unknown", "other"],
    )
    async def test_a_failed_save_is_raised_and_logs_the_ids(
        client_id: str,
        clients: FakeClients,
        summarizer: FakeSummarizer,
        documents: FakeDocuments,
        caplog: pytest.LogCaptureFixture,
        error: Exception,
        message: str,
    ) -> None:
        documents.error = error
    
        with pytest.raises(type(error)) as raised:
            await create_document(client_id, DATA, clients, summarizer, documents)
    
        assert raised.value is error
        [attempted] = documents.calls
        assert documents.saved == {}
        [record] = service_records(caplog, logging.ERROR)
>       assert record.getMessage() == message
E       AssertionError: assert 'Document not saved' == 'Document sav...may be stored'
E         
E         - Document save outcome unknown; it may be stored
E         + Document not saved

tests/unit/test_document_service.py:276: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.services.documents:documents.py:59 Document not saved
_ test_an_error_answer_or_other_failure_is_unavailable_not_outcome_unknown[serialization] _

error = SerializationError('cannot serialize')

    @pytest.mark.parametrize("error", ERROR_ANSWERS)
    async def test_an_error_answer_or_other_failure_is_unavailable_not_outcome_unknown(
        error: Exception,
    ) -> None:
        fake = FakeOpenSearch()
        fake.error = error
    
        with pytest.raises(DependencyUnavailable) as raised:
>           await repository(fake).save(document(), USES)

tests/unit/test_documents_repository.py:199: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
app/repositories/documents.py:33: in save
    await self.opensearch.create(
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <tests.unit.test_documents_repository.FakeOpenSearch object at 0x7e9fd9aaa210>
index = 'documents', id = 'ec05ade6-00e8-464b-a570-39730c86d279'
body = {'id': 'ec05ade6-00e8-464b-a570-39730c86d279', 'client_id': '29bfd0b7-3a00-49bc-861d-326ea2b0bfad', 'title': 'Quarterly statement marker-7f3a', 'content': 'The supply rate rose marker-9c1d.', ...}
params = {'refresh': 'wait_for'}

    async def create(
        self, *, index: str, id: str, body: dict[str, Any], params: dict[str, str]
    ) -> object:
        self.calls.append({"index": index, "id": id, "body": body, "params": params})
        if self.error is not None:
>           raise self.error
E           opensearchpy.exceptions.SerializationError: cannot serialize

tests/unit/test_documents_repository.py:47: SerializationError
_____________ test_an_answer_that_is_not_created_is_unexpected[{}] _____________

answer = {}

    @pytest.mark.parametrize(
        "answer", [{}, {"_id": "x", "result": "updated"}, [], "created"], ids=str
    )
    async def test_an_answer_that_is_not_created_is_unexpected(answer: object) -> None:
        fake = FakeOpenSearch()
        fake.answer = answer
    
>       with pytest.raises(DependencyUnavailable) as raised:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE DependencyUnavailable

tests/unit/test_documents_repository.py:213: Failed
_ test_an_answer_that_is_not_created_is_unexpected[{'_id': 'x', 'result': 'updated'}] _

answer = {'_id': 'x', 'result': 'updated'}

    @pytest.mark.parametrize(
        "answer", [{}, {"_id": "x", "result": "updated"}, [], "created"], ids=str
    )
    async def test_an_answer_that_is_not_created_is_unexpected(answer: object) -> None:
        fake = FakeOpenSearch()
        fake.answer = answer
    
>       with pytest.raises(DependencyUnavailable) as raised:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE DependencyUnavailable

tests/unit/test_documents_repository.py:213: Failed
_____________ test_an_answer_that_is_not_created_is_unexpected[[]] _____________

answer = []

    @pytest.mark.parametrize(
        "answer", [{}, {"_id": "x", "result": "updated"}, [], "created"], ids=str
    )
    async def test_an_answer_that_is_not_created_is_unexpected(answer: object) -> None:
        fake = FakeOpenSearch()
        fake.answer = answer
    
>       with pytest.raises(DependencyUnavailable) as raised:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE DependencyUnavailable

tests/unit/test_documents_repository.py:213: Failed
__________ test_an_answer_that_is_not_created_is_unexpected[created] ___________

answer = 'created'

    @pytest.mark.parametrize(
        "answer", [{}, {"_id": "x", "result": "updated"}, [], "created"], ids=str
    )
    async def test_an_answer_that_is_not_created_is_unexpected(answer: object) -> None:
        fake = FakeOpenSearch()
        fake.answer = answer
    
>       with pytest.raises(DependencyUnavailable) as raised:
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE DependencyUnavailable

tests/unit/test_documents_repository.py:213: Failed
_______ test_a_save_sent_without_an_answer_is_outcome_unknown[timed-out] _______

settings_for = <function settings_for.<locals>.build at 0x7e9fd9adc680>
handler = <function slow at 0x7e9fda39ca40>, seconds = 0.3
cause = <class 'opensearchpy.exceptions.ConnectionTimeout'>

    @pytest.mark.parametrize(
        ("handler", "seconds", "cause"),
        [(slow, 0.3, ConnectionTimeout), (drop, 15, ConnectionError)],
        ids=["timed-out", "dropped"],
    )
    async def test_a_save_sent_without_an_answer_is_outcome_unknown(
        settings_for: SettingsFor, handler: Handler, seconds: float, cause: type[Exception]
    ) -> None:
        seen: list[str] = []
    
        async def counted(request: web.Request) -> web.StreamResponse:
            seen.append(request.method)
            return await handler(request)
    
        async with serve(counted) as url:
            error = await save_against(settings_for, url, seconds)
    
>       assert isinstance(error, WriteOutcomeUnknown)
E       AssertionError: assert False
E        +  where False = isinstance(DependencyUnavailable('opensearch'), WriteOutcomeUnknown)

tests/unit/test_documents_repository.py:280: AssertionError
------------------------------ Captured log call -------------------------------
WARNING  opensearch:base.py:280 PUT http://127.0.0.1:43605/documents/_create/9ef1a97f-d9dd-4848-ae4f-a78da95092dc?refresh=wait_for [status:N/A request:0.301s]
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/client_reqrep.py", line 745, in start
    message, payload = await protocol.read()  # type: ignore[union-attr]
                       ^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/streams.py", line 716, in read
    await self._waiter
asyncio.exceptions.CancelledError

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/opensearchpy/_async/http_aiohttp.py", line 294, in perform_request
    async with self.session.request(
               ^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/client.py", line 1756, in __aenter__
    self._resp: _RetType_co = await self._coro
                              ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/client.py", line 900, in _request
    resp = await handler(req)
           ^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/client.py", line 878, in _connect_and_send_request
    await resp.start(conn)
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/client_reqrep.py", line 740, in start
    with self._timer:
         ^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/helpers.py", line 759, in __exit__
    raise asyncio.TimeoutError from exc_val
TimeoutError
________ test_a_save_sent_without_an_answer_is_outcome_unknown[dropped] ________

settings_for = <function settings_for.<locals>.build at 0x7e9fd9adc860>
handler = <function drop at 0x7e9fda39cae0>, seconds = 15
cause = <class 'opensearchpy.exceptions.ConnectionError'>

    @pytest.mark.parametrize(
        ("handler", "seconds", "cause"),
        [(slow, 0.3, ConnectionTimeout), (drop, 15, ConnectionError)],
        ids=["timed-out", "dropped"],
    )
    async def test_a_save_sent_without_an_answer_is_outcome_unknown(
        settings_for: SettingsFor, handler: Handler, seconds: float, cause: type[Exception]
    ) -> None:
        seen: list[str] = []
    
        async def counted(request: web.Request) -> web.StreamResponse:
            seen.append(request.method)
            return await handler(request)
    
        async with serve(counted) as url:
            error = await save_against(settings_for, url, seconds)
    
>       assert isinstance(error, WriteOutcomeUnknown)
E       AssertionError: assert False
E        +  where False = isinstance(DependencyUnavailable('opensearch'), WriteOutcomeUnknown)

tests/unit/test_documents_repository.py:280: AssertionError
------------------------------ Captured log call -------------------------------
WARNING  opensearch:base.py:280 PUT http://127.0.0.1:44141/documents/_create/5da87733-9b99-4131-b090-d2144cb832dc?refresh=wait_for [status:N/A request:0.002s]
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/opensearchpy/_async/http_aiohttp.py", line 294, in perform_request
    async with self.session.request(
               ^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/client.py", line 1756, in __aenter__
    self._resp: _RetType_co = await self._coro
                              ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/client.py", line 900, in _request
    resp = await handler(req)
           ^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/client.py", line 878, in _connect_and_send_request
    await resp.start(conn)
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/client_reqrep.py", line 745, in start
    message, payload = await protocol.read()  # type: ignore[union-attr]
                       ^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/aiohttp/streams.py", line 716, in read
    await self._waiter
aiohttp.client_exceptions.ServerDisconnectedError: Server disconnected
=========================== short test summary info ============================
FAILED tests/unit/test_document_dependencies.py::test_the_dependencies_use_the_startup_clients
FAILED tests/unit/test_document_service.py::test_a_failed_save_is_raised_and_logs_the_ids[outcome-unknown]
FAILED tests/unit/test_documents_repository.py::test_an_error_answer_or_other_failure_is_unavailable_not_outcome_unknown[serialization]
FAILED tests/unit/test_documents_repository.py::test_an_answer_that_is_not_created_is_unexpected[{}]
FAILED tests/unit/test_documents_repository.py::test_an_answer_that_is_not_created_is_unexpected[{'_id': 'x', 'result': 'updated'}]
FAILED tests/unit/test_documents_repository.py::test_an_answer_that_is_not_created_is_unexpected[[]]
FAILED tests/unit/test_documents_repository.py::test_an_answer_that_is_not_created_is_unexpected[created]
FAILED tests/unit/test_documents_repository.py::test_a_save_sent_without_an_answer_is_outcome_unknown[timed-out]
FAILED tests/unit/test_documents_repository.py::test_a_save_sent_without_an_answer_is_outcome_unknown[dropped]
=============== 9 failed, 1088 passed, 240 deselected in 34.41s ================

make: *** [Makefile:77: test-unit] Error 1
(exit 2)

````

### o08-red-component-stub

````text
$ make test-component
docker compose run --rm tools pytest -m component
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1337 items / 1178 deselected / 159 selected

tests/component/test_app.py .....                                        [  3%]
tests/component/test_auth.py ..................                          [ 14%]
tests/component/test_body_limit.py .................                     [ 25%]
tests/component/test_clients.py ............                             [ 32%]
tests/component/test_documents.py FFFFFFFFFFFFFF..                       [ 42%]
tests/component/test_domain_errors.py ................                   [ 52%]
tests/component/test_errors.py ........................                  [ 67%]
tests/component/test_health.py ...........                               [ 74%]
tests/component/test_request_id.py ...........................           [ 91%]
tests/component/test_search.py .............                             [100%]

=================================== FAILURES ===================================
________________ test_a_new_document_returns_201_with_every_key ________________

client = <httpx.AsyncClient object at 0x7db6bcd2af00>
client_id = '0618c7ea-45b2-462a-9bfd-87595a379848'
summarizer = <tests.fakes.FakeSummarizer object at 0x7db6bcd2a600>
documents = <tests.fakes.FakeDocuments object at 0x7db6bcd2a8a0>

    async def test_a_new_document_returns_201_with_every_key(
        client: httpx.AsyncClient,
        client_id: str,
        summarizer: FakeSummarizer,
        documents: FakeDocuments,
    ) -> None:
        response = await client.post(
            path(client_id), json={"title": f"  {TITLE} ", "content": CONTENT}, headers=KEY
        )
    
>       assert response.status_code == 201
E       assert 500 == 201
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:91: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
____________________ test_the_logs_hold_the_ids_and_no_text ____________________

client = <httpx.AsyncClient object at 0x7db6bce0a210>
client_id = '7aa98709-1799-41d6-9808-0a6f51544907'
logs = <function logs.<locals>.read at 0x7db6bcd1ed40>
output = <_io.StringIO object at 0x7db6bce42bc0>

    async def test_the_logs_hold_the_ids_and_no_text(
        client: httpx.AsyncClient, client_id: str, logs: Lines, output: io.StringIO
    ) -> None:
        response = await client.post(path(client_id), json=BODY, headers=KEY)
    
>       [line] = [line for line in logs() if line["event"] == "Document created"]
        ^^^^^^
E       ValueError: not enough values to unpack (expected 1, got 0)

tests/component/test_documents.py:109: ValueError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
INFO     app.api.middleware:middleware.py:69 Request handled
__________ test_a_non_uuid_or_unknown_client_returns_404[not-a-uuid] ___________

client = <httpx.AsyncClient object at 0x7db6bcc83e60>
summarizer = <tests.fakes.FakeSummarizer object at 0x7db6bcc83470>
documents = <tests.fakes.FakeDocuments object at 0x7db6bcc83770>
client_id_sent = 'not-a-uuid'

    @pytest.mark.parametrize("client_id_sent", ["not-a-uuid", str(uuid4()).upper(), str(uuid4())])
    async def test_a_non_uuid_or_unknown_client_returns_404(
        client: httpx.AsyncClient,
        summarizer: FakeSummarizer,
        documents: FakeDocuments,
        client_id_sent: str,
    ) -> None:
        response = await client.post(path(client_id_sent), json=BODY, headers=KEY)
    
>       assert_problem(response, 404, "Client not found")

tests/component/test_documents.py:125: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

response = <Response [500 Internal Server Error]>, status = 404
detail = 'Client not found'

    def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 404
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:72: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
_ test_a_non_uuid_or_unknown_client_returns_404[76FA74A5-2649-4238-9B74-3B00B5288B59] _

client = <httpx.AsyncClient object at 0x7db6bccd72c0>
summarizer = <tests.fakes.FakeSummarizer object at 0x7db6bccd69c0>
documents = <tests.fakes.FakeDocuments object at 0x7db6bccd6c60>
client_id_sent = '76FA74A5-2649-4238-9B74-3B00B5288B59'

    @pytest.mark.parametrize("client_id_sent", ["not-a-uuid", str(uuid4()).upper(), str(uuid4())])
    async def test_a_non_uuid_or_unknown_client_returns_404(
        client: httpx.AsyncClient,
        summarizer: FakeSummarizer,
        documents: FakeDocuments,
        client_id_sent: str,
    ) -> None:
        response = await client.post(path(client_id_sent), json=BODY, headers=KEY)
    
>       assert_problem(response, 404, "Client not found")

tests/component/test_documents.py:125: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

response = <Response [500 Internal Server Error]>, status = 404
detail = 'Client not found'

    def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 404
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:72: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
_ test_a_non_uuid_or_unknown_client_returns_404[93c98735-da66-4eaa-945b-b516f6482ac0] _

client = <httpx.AsyncClient object at 0x7db6bd7ce900>
summarizer = <tests.fakes.FakeSummarizer object at 0x7db6bd7a6b10>
documents = <tests.fakes.FakeDocuments object at 0x7db6bd792660>
client_id_sent = '93c98735-da66-4eaa-945b-b516f6482ac0'

    @pytest.mark.parametrize("client_id_sent", ["not-a-uuid", str(uuid4()).upper(), str(uuid4())])
    async def test_a_non_uuid_or_unknown_client_returns_404(
        client: httpx.AsyncClient,
        summarizer: FakeSummarizer,
        documents: FakeDocuments,
        client_id_sent: str,
    ) -> None:
        response = await client.post(path(client_id_sent), json=BODY, headers=KEY)
    
>       assert_problem(response, 404, "Client not found")

tests/component/test_documents.py:125: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

response = <Response [500 Internal Server Error]>, status = 404
detail = 'Client not found'

    def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 404
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:72: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
_____________ test_an_invalid_body_returns_422_without_its_values ______________

client = <httpx.AsyncClient object at 0x7db6bcc5a8d0>
client_id = 'c90f75d9-386c-479d-82d6-9dc308af2d28'
documents = <tests.fakes.FakeDocuments object at 0x7db6bcedb1a0>

    async def test_an_invalid_body_returns_422_without_its_values(
        client: httpx.AsyncClient, client_id: str, documents: FakeDocuments
    ) -> None:
        response = await client.post(
            path(client_id), json={"title": "   ", "content": CONTENT, "summary": SUMMARY}, headers=KEY
        )
    
>       assert_problem(response, 422, "The request is not valid")

tests/component/test_documents.py:137: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

response = <Response [500 Internal Server Error]>, status = 422
detail = 'The request is not valid'

    def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 422
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:72: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
______________ test_the_content_cap_comes_from_the_app_s_settings ______________

settings = Settings(api_keys=(SecretStr('**********'),), request_body_max_bytes=262144, opensearch_url='http://opensearch:9200', ...ct', 'embedding_chunks': 'redact', 'q': 'redact', 'query': 'redact', 'query_text': 'redact'}, log_redact_hmac_key=None)
client_id = '6f873cda-70e0-46f5-8d1c-3f7ed44cab0a'
clients = <tests.fakes.FakeClients object at 0x7db6bcc9ee40>

    async def test_the_content_cap_comes_from_the_app_s_settings(
        settings: Settings, client_id: str, clients: FakeClients
    ) -> None:
        app = create_app(settings.model_copy(update={"document_content_max_chars": 10}))
        app.dependency_overrides[get_clients] = lambda: clients
        app.dependency_overrides[get_summarizer] = lambda: FakeSummarizer(SUMMARY)
        app.dependency_overrides[get_documents] = FakeDocuments
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as small:
            fits = await small.post(path(client_id), json={**BODY, "content": "x" * 10}, headers=KEY)
            over = await small.post(path(client_id), json={**BODY, "content": "x" * 11}, headers=KEY)
            document = (await small.get("/openapi.json")).json()
    
>       assert fits.status_code == 201
E       assert 500 == 201
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:157: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
_____________ test_uses_expansion_follows_the_app_s_settings[True] _____________

settings = Settings(api_keys=(SecretStr('**********'),), request_body_max_bytes=262144, opensearch_url='http://opensearch:9200', ...ct', 'embedding_chunks': 'redact', 'q': 'redact', 'query': 'redact', 'query_text': 'redact'}, log_redact_hmac_key=None)
client_id = 'eaefe971-cf6d-47c4-ba86-1fdf8495ffab'
clients = <tests.fakes.FakeClients object at 0x7db6bcb686e0>, enabled = True

    @pytest.mark.parametrize("enabled", [True, False])
    async def test_uses_expansion_follows_the_app_s_settings(
        settings: Settings, client_id: str, clients: FakeClients, enabled: bool
    ) -> None:
        summarizer, documents = FakeSummarizer(SUMMARY), FakeDocuments()
        app = create_app(settings.model_copy(update={"document_uses_expansion": enabled}))
        app.dependency_overrides[get_clients] = lambda: clients
        app.dependency_overrides[get_summarizer] = lambda: summarizer
        app.dependency_overrides[get_documents] = lambda: documents
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
            response = await api.post(path(client_id), json=BODY, headers=KEY)
    
>       assert response.status_code == 201
E       assert 500 == 201
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:176: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
____________ test_uses_expansion_follows_the_app_s_settings[False] _____________

settings = Settings(api_keys=(SecretStr('**********'),), request_body_max_bytes=262144, opensearch_url='http://opensearch:9200', ...ct', 'embedding_chunks': 'redact', 'q': 'redact', 'query': 'redact', 'query_text': 'redact'}, log_redact_hmac_key=None)
client_id = '18464957-3266-4c6b-a245-d51dbc9b7a06'
clients = <tests.fakes.FakeClients object at 0x7db6bcc58500>, enabled = False

    @pytest.mark.parametrize("enabled", [True, False])
    async def test_uses_expansion_follows_the_app_s_settings(
        settings: Settings, client_id: str, clients: FakeClients, enabled: bool
    ) -> None:
        summarizer, documents = FakeSummarizer(SUMMARY), FakeDocuments()
        app = create_app(settings.model_copy(update={"document_uses_expansion": enabled}))
        app.dependency_overrides[get_clients] = lambda: clients
        app.dependency_overrides[get_summarizer] = lambda: summarizer
        app.dependency_overrides[get_documents] = lambda: documents
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
            response = await api.post(path(client_id), json=BODY, headers=KEY)
    
>       assert response.status_code == 201
E       assert 500 == 201
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:176: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
______ test_a_summary_failure_returns_its_status_and_stores_nothing[502] _______

client = <httpx.AsyncClient object at 0x7db6bcba67b0>
client_id = '6b479726-51f5-4bb4-95c9-572ec18b18ff'
summarizer = <tests.fakes.FakeSummarizer object at 0x7db6bcba6090>
documents = <tests.fakes.FakeDocuments object at 0x7db6bcba6150>
output = <_io.StringIO object at 0x7db6bcbcfdc0>
logs = <function logs.<locals>.read at 0x7db6bcbcaa20>
error = DependencyFailed('ollama'), status = 502, detail = 'A dependency failed'

    @pytest.mark.parametrize(
        ("error", "status", "detail"),
        [
            (DependencyFailed("ollama", "The summary is empty"), 502, "A dependency failed"),
            (DependencyUnavailable("ollama"), 503, "A dependency is unavailable"),
            (DependencyTimeout("ollama"), 504, "A dependency timed out"),
        ],
        ids=["502", "503", "504"],
    )
    async def test_a_summary_failure_returns_its_status_and_stores_nothing(
        client: httpx.AsyncClient,
        client_id: str,
        summarizer: FakeSummarizer,
        documents: FakeDocuments,
        output: io.StringIO,
        logs: Lines,
        error: Exception,
        status: int,
        detail: str,
    ) -> None:
        summarizer.error = error
    
        response = await client.post(path(client_id), json=BODY, headers=KEY)
    
>       assert_problem(response, status, detail)

tests/component/test_documents.py:205: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

response = <Response [500 Internal Server Error]>, status = 502
detail = 'A dependency failed'

    def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 502
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:72: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
INFO     app.api.middleware:middleware.py:69 Request handled
______ test_a_summary_failure_returns_its_status_and_stores_nothing[503] _______

client = <httpx.AsyncClient object at 0x7db6bca4e360>
client_id = 'bf203557-f624-446a-9307-b5bf5376b158'
summarizer = <tests.fakes.FakeSummarizer object at 0x7db6bca4dc40>
documents = <tests.fakes.FakeDocuments object at 0x7db6bca4dd00>
output = <_io.StringIO object at 0x7db6bcbbb400>
logs = <function logs.<locals>.read at 0x7db6bcb61d00>
error = DependencyUnavailable('ollama'), status = 503
detail = 'A dependency is unavailable'

    @pytest.mark.parametrize(
        ("error", "status", "detail"),
        [
            (DependencyFailed("ollama", "The summary is empty"), 502, "A dependency failed"),
            (DependencyUnavailable("ollama"), 503, "A dependency is unavailable"),
            (DependencyTimeout("ollama"), 504, "A dependency timed out"),
        ],
        ids=["502", "503", "504"],
    )
    async def test_a_summary_failure_returns_its_status_and_stores_nothing(
        client: httpx.AsyncClient,
        client_id: str,
        summarizer: FakeSummarizer,
        documents: FakeDocuments,
        output: io.StringIO,
        logs: Lines,
        error: Exception,
        status: int,
        detail: str,
    ) -> None:
        summarizer.error = error
    
        response = await client.post(path(client_id), json=BODY, headers=KEY)
    
>       assert_problem(response, status, detail)

tests/component/test_documents.py:205: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

response = <Response [500 Internal Server Error]>, status = 503
detail = 'A dependency is unavailable'

    def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 503
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:72: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
INFO     app.api.middleware:middleware.py:69 Request handled
______ test_a_summary_failure_returns_its_status_and_stores_nothing[504] _______

client = <httpx.AsyncClient object at 0x7db6bcc9a090>
client_id = 'aa19b407-86b4-4ce1-b5ca-f53035b527ff'
summarizer = <tests.fakes.FakeSummarizer object at 0x7db6bcc98f20>
documents = <tests.fakes.FakeDocuments object at 0x7db6bcc98da0>
output = <_io.StringIO object at 0x7db6bccb16c0>
logs = <function logs.<locals>.read at 0x7db6bcd1fa60>
error = DependencyTimeout('ollama'), status = 504
detail = 'A dependency timed out'

    @pytest.mark.parametrize(
        ("error", "status", "detail"),
        [
            (DependencyFailed("ollama", "The summary is empty"), 502, "A dependency failed"),
            (DependencyUnavailable("ollama"), 503, "A dependency is unavailable"),
            (DependencyTimeout("ollama"), 504, "A dependency timed out"),
        ],
        ids=["502", "503", "504"],
    )
    async def test_a_summary_failure_returns_its_status_and_stores_nothing(
        client: httpx.AsyncClient,
        client_id: str,
        summarizer: FakeSummarizer,
        documents: FakeDocuments,
        output: io.StringIO,
        logs: Lines,
        error: Exception,
        status: int,
        detail: str,
    ) -> None:
        summarizer.error = error
    
        response = await client.post(path(client_id), json=BODY, headers=KEY)
    
>       assert_problem(response, status, detail)

tests/component/test_documents.py:205: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

response = <Response [500 Internal Server Error]>, status = 504
detail = 'A dependency timed out'

    def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 504
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:72: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
INFO     app.api.middleware:middleware.py:69 Request handled
_______ test_a_failed_save_returns_503_and_logs_the_document_id[failed] ________

client = <httpx.AsyncClient object at 0x7db6bd7ef7d0>
client_id = '56e757b8-5d88-487a-87d2-48344528283b'
documents = <tests.fakes.FakeDocuments object at 0x7db6bd7ec590>
logs = <function logs.<locals>.read at 0x7db6bce491c0>
output = <_io.StringIO object at 0x7db6bce9c400>
error = DependencyUnavailable('opensearch'), event = 'Document not saved'

    @pytest.mark.parametrize(
        ("error", "event"),
        [
            (DependencyUnavailable("opensearch"), "Document not saved"),
            (WriteOutcomeUnknown("opensearch"), "Document save outcome unknown; it may be stored"),
        ],
        ids=["failed", "outcome-unknown"],
    )
    async def test_a_failed_save_returns_503_and_logs_the_document_id(
        client: httpx.AsyncClient,
        client_id: str,
        documents: FakeDocuments,
        logs: Lines,
        output: io.StringIO,
        error: Exception,
        event: str,
    ) -> None:
        documents.error = error
    
        response = await client.post(path(client_id), json=BODY, headers=KEY)
    
>       assert_problem(response, 503, "A dependency is unavailable")

tests/component/test_documents.py:233: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

response = <Response [500 Internal Server Error]>, status = 503
detail = 'A dependency is unavailable'

    def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 503
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:72: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
INFO     app.api.middleware:middleware.py:69 Request handled
___ test_a_failed_save_returns_503_and_logs_the_document_id[outcome-unknown] ___

client = <httpx.AsyncClient object at 0x7db6bd72a750>
client_id = '1a70c019-fad2-45be-b2bc-e6d469f5c6c4'
documents = <tests.fakes.FakeDocuments object at 0x7db6bd72b530>
logs = <function logs.<locals>.read at 0x7db6bd7e0a40>
output = <_io.StringIO object at 0x7db6bce40dc0>
error = WriteOutcomeUnknown('opensearch')
event = 'Document save outcome unknown; it may be stored'

    @pytest.mark.parametrize(
        ("error", "event"),
        [
            (DependencyUnavailable("opensearch"), "Document not saved"),
            (WriteOutcomeUnknown("opensearch"), "Document save outcome unknown; it may be stored"),
        ],
        ids=["failed", "outcome-unknown"],
    )
    async def test_a_failed_save_returns_503_and_logs_the_document_id(
        client: httpx.AsyncClient,
        client_id: str,
        documents: FakeDocuments,
        logs: Lines,
        output: io.StringIO,
        error: Exception,
        event: str,
    ) -> None:
        documents.error = error
    
        response = await client.post(path(client_id), json=BODY, headers=KEY)
    
>       assert_problem(response, 503, "A dependency is unavailable")

tests/component/test_documents.py:233: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

response = <Response [500 Internal Server Error]>, status = 503
detail = 'A dependency is unavailable'

    def assert_problem(response: httpx.Response, status: int, detail: str) -> None:
>       assert response.status_code == status
E       assert 500 == 503
E        +  where 500 = <Response [500 Internal Server Error]>.status_code

tests/component/test_documents.py:72: AssertionError
------------------------------ Captured log call -------------------------------
ERROR    app.api.middleware:middleware.py:66 Unhandled error
Traceback (most recent call last):
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 696, in __getattr__
    return self._state[key]
           ~~~~~~~~~~~^^^^^
KeyError: 'startup'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/app/app/api/middleware.py", line 62, in __call__
    await self.app(scope, receive, send_with_id)
  File "/app/app/api/middleware.py", line 38, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 186, in __call__
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/errors.py", line 164, in __call__
    await self.app(scope, receive, _send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/telemetry/_asgi.py", line 151, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 80, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 89, in __call__
    await self.app(scope, self.receive_with_limit, self.send_with_limit)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/exceptions.py", line 63, in __call__
    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/middleware/asyncexitstack.py", line 18, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/routing.py", line 683, in __call__
    await self.middleware_stack(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 2929, in app
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1930, in _handle_selected
    await route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1916, in handle
    await self.original_router.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 3015, in handle
    await included_router._handle_selected(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1945, in _handle_selected
    await original_route.handle(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 1373, in handle
    await effective_context.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 42, in __call__
    await responder(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/middleware/body_limit.py", line 80, in __call__
    return await self.app(scope, receive, send)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/_body_limit.py", line 67, in __call__
    await self.app(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 175, in app
    await wrap_app_handling_exceptions(app, request)(scope, receive, send)
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 53, in wrapped_app
    raise exc
  File "/opt/venv/lib/python3.12/site-packages/starlette/_exception_handler.py", line 42, in wrapped_app
    await app(scope, receive, sender)
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 161, in app
    response = await f(request)
               ^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/routing.py", line 528, in app
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 726, in solve_dependencies
    solved_result = await solve_dependencies(
                    ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/fastapi/dependencies/utils.py", line 768, in solve_dependencies
    solved = await run_in_threadpool(call, **solved_result.values)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/concurrency.py", line 34, in run_in_threadpool
    return await anyio.to_thread.run_sync(func)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/to_thread.py", line 65, in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 2779, in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 1124, in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
  File "/app/app/api/dependencies.py", line 23, in get_startup
    context: StartupContext = request.app.state.startup
                              ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/venv/lib/python3.12/site-packages/starlette/datastructures.py", line 699, in __getattr__
    raise AttributeError(message.format(self.__class__.__name__, key))
AttributeError: 'State' object has no attribute 'startup'
INFO     app.api.middleware:middleware.py:69 Request handled
=========================== short test summary info ============================
FAILED tests/component/test_documents.py::test_a_new_document_returns_201_with_every_key
FAILED tests/component/test_documents.py::test_the_logs_hold_the_ids_and_no_text
FAILED tests/component/test_documents.py::test_a_non_uuid_or_unknown_client_returns_404[not-a-uuid]
FAILED tests/component/test_documents.py::test_a_non_uuid_or_unknown_client_returns_404[76FA74A5-2649-4238-9B74-3B00B5288B59]
FAILED tests/component/test_documents.py::test_a_non_uuid_or_unknown_client_returns_404[93c98735-da66-4eaa-945b-b516f6482ac0]
FAILED tests/component/test_documents.py::test_an_invalid_body_returns_422_without_its_values
FAILED tests/component/test_documents.py::test_the_content_cap_comes_from_the_app_s_settings
FAILED tests/component/test_documents.py::test_uses_expansion_follows_the_app_s_settings[True]
FAILED tests/component/test_documents.py::test_uses_expansion_follows_the_app_s_settings[False]
FAILED tests/component/test_documents.py::test_a_summary_failure_returns_its_status_and_stores_nothing[502]
FAILED tests/component/test_documents.py::test_a_summary_failure_returns_its_status_and_stores_nothing[503]
FAILED tests/component/test_documents.py::test_a_summary_failure_returns_its_status_and_stores_nothing[504]
FAILED tests/component/test_documents.py::test_a_failed_save_returns_503_and_logs_the_document_id[failed]
FAILED tests/component/test_documents.py::test_a_failed_save_returns_503_and_logs_the_document_id[outcome-unknown]
=============== 14 failed, 145 passed, 1178 deselected in 21.17s ===============

make: *** [Makefile:80: test-component] Error 1
(exit 2)

````

### o09-green-check

````text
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
collected 1337 items / 81 deselected / 1256 selected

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
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 37%]
........................................................................ [ 43%]
...........................................................              [ 48%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 52%]
tests/unit/test_document_service.py .....................                [ 53%]
tests/unit/test_documents_repository.py ...........................      [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_errors.py ...............                                [ 57%]
tests/unit/test_evaluation_report.py ...............                     [ 59%]
tests/unit/test_fake_repositories.py ............                        [ 60%]
tests/unit/test_health.py ....................                           [ 61%]
tests/unit/test_indices.py .........................                     [ 63%]
tests/unit/test_logging.py ...................                           [ 65%]
tests/unit/test_main.py ..........                                       [ 66%]
tests/unit/test_middleware.py ...............                            [ 67%]
tests/unit/test_ollama.py ........                                       [ 67%]
tests/unit/test_opensearch.py .....                                      [ 68%]
tests/unit/test_pipelines.py .........                                   [ 68%]
tests/unit/test_redaction.py ........................................... [ 72%]
........................................................................ [ 78%]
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
TOTAL    1551      0    272      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
================ 1256 passed, 81 deselected in 74.79s (0:01:14) ================
(exit 0)

````

### o10-integration

````text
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
collected 1337 items / 1256 deselected / 81 selected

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

=============== 81 passed, 1256 deselected in 168.36s (0:02:48) ================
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
(exit 0)

````

### o11-after

````text
$ docker compose -p nevis ps --format '{{.Name}} {{.Status}}'
nevis-api-1 Up 35 minutes (healthy)
nevis-ollama-1 Up About an hour (healthy)
nevis-opensearch-1 Up About an hour (healthy)
(exit 0)

$ git status --short
 M app/api/dependencies.py
 M app/api/routes/documents.py
 M app/repositories/documents.py
 M app/services/documents.py
 M tests/component/test_documents.py
 M tests/fakes.py
 M tests/integration/test_documents_repository.py
 M tests/unit/test_document_dependencies.py
 M tests/unit/test_document_service.py
 M tests/unit/test_documents_repository.py
?? meta/validations/2026-12-08-0052-document-dependencies-and-save-errors.md
(exit 0)

````
