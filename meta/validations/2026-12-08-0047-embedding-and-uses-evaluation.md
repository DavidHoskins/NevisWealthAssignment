---
date: "2026-12-08"
type: validation
ticket: "0047"
plan: meta/plans/2026-12-08-0047-embedding-and-uses-evaluation.md
---

# 0047: Defaults and bge-m3 Removal (validation)

Phase 5 of the plan, after the user's decision (notes, "Decision"): the
default `SEARCH_DOCUMENT_MIN_SIMILARITY` from 0.35 to 0.45, test first, and
bge-m3 (0046) removed. The evaluation runs themselves are recorded in
`meta/notes/2026-12-08-0047-evaluation.md`.

Every block below is an output file, pasted as written. Each script `cd`s
to the repo and uses `run() { printf '$ %s\n' "$1"; eval "$1"; printf
'\n(exit %s)\n\n' "$?"; }`; each WSL call was `MSYS_NO_PATHCONV=1 wsl -d
Ubuntu -- bash <script>`. Scripts in
`C:\Users\David\AppData\Local\Temp\claude\s\983809239710\scratchpad\t47b\`.

## Results

| Check | Result |
|---|---|
| Red: four tests expect 0.45, config still 0.35 | 5 failed (the four tests, plus the `.env.example` check), 1301 passed, exit 2 |
| Green: 0.45 in `app/config.py` and `.env.example` | 1306 passed, coverage 100%, exit 0 |
| 0046's code diff reverse-applied | 3 hunks rejected (context changed by the threshold), fixed by hand; the code then differs from `89fd471^1` only by the threshold |
| `make check` after the removal | 1242 passed, coverage 100%, exit 0 |
| bge-m3 removed from `nevis-test-ollama-models` | `deleted 'bge-m3'`; qwen2.5:1.5b kept, exit 0 |
| `make test-integration` | 81 passed, exit 0 |
| `make -n eval` with only `DOCUMENT_USES_EXPANSION`; eval compose file valid | exit 0, exit 0 |

## Commands and outputs

### 1. Red: the default assertions changed to 0.45

Script `s02-red.sh`. The four tests that pin the default threshold expect 0.45; `app/config.py` still says 0.35. The `wsl :` and `At line:1` lines are the Windows shell's wrapper around WSL's stderr, not part of make's output.

```text
$ git status --short
 M tests/component/test_search.py
 M tests/unit/test_config.py
 M tests/unit/test_embedding_profiles.py
 M tests/unit/test_search_service.py

(exit 0)

$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
139 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 135 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1390 items / 84 deselected / 1306 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  3%]
tests/component/test_documents.py ...............                        [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py F............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 14%]
tests/unit/steps/test_embedding_cluster_settings.py ..........           [ 15%]
tests/unit/steps/test_embedding_model.py ........................        [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_remote_embedding_model.py ........................ [ 22%]
.......                                                                  [ 22%]
tests/unit/steps/test_summary_model.py ................                  [ 24%]
tests/unit/test_asgi.py .......                                          [ 24%]
tests/unit/test_client_schemas.py ...................................... [ 27%]
........................................................................ [ 33%]
..........................                                               [ 35%]
tests/unit/test_client_service.py ..........                             [ 35%]
tests/unit/test_config.py F............................................. [ 39%]
........................................................................ [ 44%]
..........................................................F              [ 49%]
tests/unit/test_context.py ..                                            [ 49%]
tests/unit/test_dependencies.py ............                             [ 50%]
tests/unit/test_document_dependencies.py .                               [ 50%]
tests/unit/test_document_schemas.py ...................................  [ 53%]
tests/unit/test_document_service.py ...................                  [ 54%]
tests/unit/test_documents_repository.py ................                 [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_embedding_profiles.py .F.....................            [ 58%]
tests/unit/test_errors.py ...............                                [ 59%]
tests/unit/test_evaluation_report.py ...............                     [ 60%]
tests/unit/test_fake_repositories.py ............                        [ 61%]
tests/unit/test_health.py ....................                           [ 63%]
tests/unit/test_indices.py .........................                     [ 65%]
tests/unit/test_logging.py ...................                           [ 66%]
tests/unit/test_main.py ..........                                       [ 67%]
tests/unit/test_middleware.py ...............                            [ 68%]
tests/unit/test_ollama.py ........                                       [ 69%]
tests/unit/test_opensearch.py .....                                      [ 69%]
tests/unit/test_pipelines.py .........                                   [ 70%]
tests/unit/test_redaction.py ........................................... [ 73%]
........................................................................ [ 78%]
...................                                                      [ 80%]
tests/unit/test_repositories.py ........................................ [ 83%]
.............................                                            [ 85%]
tests/unit/test_rrf.py ........                                          [ 86%]
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 89%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py F.......                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

=================================== FAILURES ===================================
____________________ test_search_returns_both_kinds_merged _____________________

client = <httpx.AsyncClient object at 0x7f18a6d14140>
clients = <tests.fakes.FakeClients object at 0x7f18a6d14560>
documents = <tests.fakes.FakeDocuments object at 0x7f18a6d146e0>

    async def test_search_returns_both_kinds_merged(
        client: httpx.AsyncClient, clients: FakeClients, documents: FakeDocuments
    ) -> None:
        clients.found = [CLIENT]
        documents.found = [SUMMARY]
    
        response = await client.get("/search", params={"q": "  John Doe "}, headers=KEY)
    
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        assert response.json() == [CLIENT_ITEM, DOCUMENT_ITEM]
        assert clients.searches == [("John Doe", 10)]
>       assert documents.searches == [("John Doe", 10, 0.45)]
E       AssertionError: assert [('John Doe', 10, 0.35)] == [('John Doe', 10, 0.45)]
E         
E         At index 0 diff: ('John Doe', 10, 0.35) != ('John Doe', 10, 0.45)
E         Use -v to get more diff

tests/component/test_search.py:93: AssertionError
_______________________ test_defaults_follow_the_design ________________________

    def test_defaults_follow_the_design() -> None:
>       assert Settings().model_dump() == DEFAULTS
E       AssertionError: assert {'api_keys': ...': 120.0, ...} == {'api_keys': ...ds': 120, ...}
E         
E         Omitting 32 identical items, use -vv to show
E         Differing items:
E         {'search_document_min_similarity': 0.35} != {'search_document_min_similarity': 0.45}
E         Use -v to get more diff

tests/unit/test_config.py:73: AssertionError
____________ test_env_example_lists_every_setting_with_its_default _____________

monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7f18a5e14050>

    def test_env_example_lists_every_setting_with_its_default(
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        lines = ENV_EXAMPLE.read_text().splitlines()
        variables = {name: value for name, _, value in (line.partition("=") for line in lines)}
    
        assert {name.lower() for name in variables} == set(Settings.model_fields)
        for name, value in variables.items():
            monkeypatch.setenv(name, value)
        placeholder = (SecretStr("replace-with-a-random-key"),)
>       assert Settings().model_dump() == DEFAULTS | {"api_keys": placeholder}
E       AssertionError: assert {'api_keys': ...': 120.0, ...} == {'api_keys': ...ds': 120, ...}
E         
E         Omitting 32 identical items, use -vv to show
E         Differing items:
E         {'search_document_min_similarity': 0.35} != {'search_document_min_similarity': 0.45}
E         Use -v to get more diff

tests/unit/test_config.py:488: AssertionError
_________________ test_the_embedding_model_defaults_to_minilm __________________

    def test_the_embedding_model_defaults_to_minilm() -> None:
        settings = Settings()
    
        assert settings.embedding_model == "minilm"
        assert settings.embedding_profile is MINILM
>       assert settings.document_min_similarity == 0.45
E       AssertionError: assert 0.35 == 0.45
E        +  where 0.35 = Settings(api_keys=(SecretStr('**********'),), request_body_max_bytes=262144, opensearch_url='http://opensearch:9200', ...ct', 'embedding_chunks': 'redact', 'q': 'redact', 'query': 'redact', 'query_text': 'redact'}, log_redact_hmac_key=None).document_min_similarity

tests/unit/test_embedding_profiles.py:45: AssertionError
_______ test_both_searches_run_with_the_settings_and_their_results_merge _______

settings = Settings(api_keys=(SecretStr('**********'),), request_body_max_bytes=262144, opensearch_url='http://opensearch:9200', ...ct', 'embedding_chunks': 'redact', 'q': 'redact', 'query': 'redact', 'query_text': 'redact'}, log_redact_hmac_key=None)

    async def test_both_searches_run_with_the_settings_and_their_results_merge(
        settings: Settings,
    ) -> None:
        clients, documents = FakeClients(), FakeDocuments()
        clients.found = [client(1), client(2)]
        documents.found = [summary(1)]
    
        results = await search(Q, clients, documents, settings)
    
        assert results == [
            ClientResult(client=client(1)),
            DocumentResult(document=summary(1)),
            ClientResult(client=client(2)),
        ]
        assert clients.searches == [(Q, 10)]
>       assert documents.searches == [(Q, 10, 0.45)]
E       AssertionError: assert [('utility bill', 10, 0.35)] == [('utility bill', 10, 0.45)]
E         
E         At index 0 diff: ('utility bill', 10, 0.35) != ('utility bill', 10, 0.45)
E         Use -v to get more diff

tests/unit/test_search_service.py:97: AssertionError
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1727      0    312      0   100%

54 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
=========================== short test summary info ============================
FAILED tests/component/test_search.py::test_search_returns_both_kinds_merged
FAILED tests/unit/test_config.py::test_defaults_follow_the_design - Assertion...
FAILED tests/unit/test_config.py::test_env_example_lists_every_setting_with_its_default
FAILED tests/unit/test_embedding_profiles.py::test_the_embedding_model_defaults_to_minilm
FAILED tests/unit/test_search_service.py::test_both_searches_run_with_the_settings_and_their_results_merge
================ 5 failed, 1301 passed, 84 deselected in 43.79s ================
wsl : 
At line:1 char:327
+ ... PATHCONV=1; wsl -d Ubuntu -- bash "/mnt/c/Users/David/AppData/Local/T ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
make: *** [Makefile:90: check] Error 1

(exit 2)

```

### 2. Green: 0.45 in `app/config.py` and `.env.example`

Script `s03-green-a.sh`.

```text
$ make check
docker compose run --rm tools ruff check
All checks passed!
docker compose run --rm tools ruff format --check
139 files already formatted
docker compose run --rm tools mypy
Success: no issues found in 135 source files
docker compose run --rm tools pytest -m "unit or component" --cov
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: /app
configfile: pyproject.toml
testpaths: tests
plugins: respx-0.23.1, anyio-4.16.0, cov-7.1.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collected 1390 items / 84 deselected / 1306 selected

tests/component/test_app.py .....                                        [  0%]
tests/component/test_auth.py ..................                          [  1%]
tests/component/test_body_limit.py .................                     [  3%]
tests/component/test_clients.py ............                             [  3%]
tests/component/test_documents.py ...............                        [  5%]
tests/component/test_domain_errors.py ................                   [  6%]
tests/component/test_errors.py ........................                  [  8%]
tests/component/test_health.py ...........                               [  9%]
tests/component/test_request_id.py ...........................           [ 11%]
tests/component/test_search.py .............                             [ 12%]
tests/unit/steps/test_cluster.py ....................................    [ 14%]
tests/unit/steps/test_embedding_cluster_settings.py ..........           [ 15%]
tests/unit/steps/test_embedding_model.py ........................        [ 17%]
tests/unit/steps/test_indices.py ......................                  [ 19%]
tests/unit/steps/test_order.py .                                         [ 19%]
tests/unit/steps/test_pipelines.py .................                     [ 20%]
tests/unit/steps/test_remote_embedding_model.py ........................ [ 22%]
.......                                                                  [ 22%]
tests/unit/steps/test_summary_model.py ................                  [ 24%]
tests/unit/test_asgi.py .......                                          [ 24%]
tests/unit/test_client_schemas.py ...................................... [ 27%]
........................................................................ [ 33%]
..........................                                               [ 35%]
tests/unit/test_client_service.py ..........                             [ 35%]
tests/unit/test_config.py .............................................. [ 39%]
........................................................................ [ 44%]
...........................................................              [ 49%]
tests/unit/test_context.py ..                                            [ 49%]
tests/unit/test_dependencies.py ............                             [ 50%]
tests/unit/test_document_dependencies.py .                               [ 50%]
tests/unit/test_document_schemas.py ...................................  [ 53%]
tests/unit/test_document_service.py ...................                  [ 54%]
tests/unit/test_documents_repository.py ................                 [ 55%]
tests/unit/test_domain_errors.py ..........                              [ 56%]
tests/unit/test_embedding_profiles.py .......................            [ 58%]
tests/unit/test_errors.py ...............                                [ 59%]
tests/unit/test_evaluation_report.py ...............                     [ 60%]
tests/unit/test_fake_repositories.py ............                        [ 61%]
tests/unit/test_health.py ....................                           [ 63%]
tests/unit/test_indices.py .........................                     [ 65%]
tests/unit/test_logging.py ...................                           [ 66%]
tests/unit/test_main.py ..........                                       [ 67%]
tests/unit/test_middleware.py ...............                            [ 68%]
tests/unit/test_ollama.py ........                                       [ 69%]
tests/unit/test_opensearch.py .....                                      [ 69%]
tests/unit/test_pipelines.py .........                                   [ 70%]
tests/unit/test_redaction.py ........................................... [ 73%]
........................................................................ [ 78%]
...................                                                      [ 80%]
tests/unit/test_repositories.py ........................................ [ 83%]
.............................                                            [ 85%]
tests/unit/test_rrf.py ........                                          [ 86%]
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
TOTAL    1727      0    312      0   100%

54 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1306 passed, 84 deselected in 43.36s =====================

(exit 0)

```

### 3. Reverse of 0046's code diff

Script `s04-revert.sh`. Three hunks were rejected because Task A had changed their context (the 0.35 line) and one deleted test file had been edited; they were fixed by hand: the bge-m3 threshold, `embedding_profile` and `document_min_similarity` removed from `app/config.py`, their lines from `.env.example` and `tests/unit/test_config.py`, and `tests/unit/test_embedding_profiles.py` deleted.

```text
$ git diff 89fd471^1 89fd471 -- app tests docker-compose.yml .env.example | git apply -R --reject
wsl : Checking patch tests/unit/test_embedding_profiles.py...
At line:1 char:327
+ ... PATHCONV=1; wsl -d Ubuntu -- bash "/mnt/c/Users/David/AppData/Local/T ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (Checking patch ..._profiles.py...:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
error: while searching for:
from typing import Any

import pytest
from pydantic import ValidationError

from app.bootstrap.embedding import BGE_M3, MINILM, PROFILES, EmbeddingModel, EmbeddingProfile
from app.bootstrap.indices import MAPPINGS, IndexMapping, mappings_for
from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE
from app.config import Settings
from app.services.search import search
from tests.fakes import FakeClients, FakeDocuments

pytestmark = pytest.mark.usefixtures("environment")


def knn_dimensions(body: dict[str, Any]) -> list[int]:
    found: list[int] = []

    def walk(properties: dict[str, Any]) -> None:
        for field in properties.values():
            if field.get("type") == "knn_vector":
                found.append(field["dimension"])
            walk(field.get("properties", {}))

    walk(body["mappings"]["properties"])
    return found


def documents_mapping(profile: EmbeddingProfile) -> IndexMapping:
    [mapping] = [mapping for mapping in mappings_for(profile) if mapping.alias == "documents"]
    return mapping


def test_each_model_has_a_profile() -> None:
    assert PROFILES == {"minilm": MINILM, "bge-m3": BGE_M3}
    assert (MINILM.dimension, MINILM.suffix, MINILM.remote) == (384, "", False)
    assert (BGE_M3.dimension, BGE_M3.suffix, BGE_M3.remote) == (1024, "-bge-m3", True)


def test_the_embedding_model_defaults_to_minilm() -> None:
    settings = Settings()

    assert settings.embedding_model == "minilm"
    assert settings.embedding_profile is MINILM
    assert settings.document_min_similarity == 0.35


@pytest.mark.parametrize("value", ["bge-m3", " BGE-M3 ", "Bge-M3"])
def test_bge_m3_is_chosen_by_the_setting(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("EMBEDDING_MODEL", value)

    settings = Settings()

    assert settings.embedding_model == "bge-m3"
    assert settings.embedding_profile is BGE_M3
    assert settings.document_min_similarity == 0.375


@pytest.mark.parametrize("value", ["", "mpnet", "bge_m3", "minilm,bge-m3"])
def test_rejects_another_embedding_model(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("EMBEDDING_MODEL", value)

    with pytest.raises(ValidationError) as caught:
        Settings()

    assert [error["loc"] for error in caught.value.errors()] == [("embedding_model",)]


def test_the_new_settings_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMBEDDING_OLLAMA_MODEL", " bge-m3:567m ")
    monkeypatch.setenv("EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS", "60.5")
    monkeypatch.setenv("SEARCH_DOCUMENT_MIN_SIMILARITY", "0.2")
    monkeypatch.setenv("SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3", "0.41")

    settings = Settings()

    assert settings.embedding_ollama_model == "bge-m3:567m"
    assert settings.embedding_model_pull_timeout_seconds == 60.5
    assert settings.document_min_similarity == 0.2
    assert Settings(embedding_model="bge-m3").document_min_similarity == 0.41


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("EMBEDDING_OLLAMA_MODEL", " "),
        ("EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS", "0"),
        ("EMBEDDING_MODEL_PULL_TIMEOUT_SECONDS", "inf"),
        ("SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3", "1.5"),
        ("SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3", "nan"),
    ],
)
def test_rejects_an_invalid_new_setting(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    with pytest.raises(ValidationError) as caught:
        Settings()

    assert [error["loc"] for error in caught.value.errors()] == [(variable.lower(),)]


def test_minilm_leaves_every_mapping_as_it_is() -> None:
    profiled = mappings_for(MINILM)

    assert [mapping.index for mapping in profiled] == [mapping.index for mapping in MAPPINGS]
    assert [mapping.definition() for mapping in profiled] == [
        mapping.definition() for mapping in MAPPINGS
    ]
    assert documents_mapping(MINILM).index == "documents-v2"


def test_bge_m3_changes_only_the_documents_index_name_dimen
error: patch failed: tests/unit/test_embedding_profiles.py:1
error: removal patch leaves file contents
error: tests/unit/test_embedding_profiles.py: patch does not apply
Checking patch tests/unit/test_config.py...
error: while searching for:
    "search_max_results": 20,
    "search_rrf_k": 60,
    "search_document_min_similarity": 0.35,
    "search_document_min_similarity_bge_m3": 0.375,
    "log_level": "INFO",
    "log_redact_fields": {
        "email": "mask",

error: patch failed: tests/unit/test_config.py:40
Checking patch tests/unit/steps/test_remote_embedding_model.py...
Checking patch tests/unit/steps/test_order.py...
Checking patch tests/unit/steps/test_embedding_cluster_settings.py...
Checking patch tests/integration/test_bge_m3.py...
Checking patch docker-compose.yml...
Checking patch app/services/search.py...
Checking patch app/config.py...
error: while searching for:
    search_max_results: PositiveInt = 20
    search_rrf_k: PositiveInt = 60
    search_document_min_similarity: Similarity = 0.35
    search_document_min_similarity_bge_m3: Similarity = 0.375
    log_level: LogLevel = "INFO"
    log_redact_fields: RedactFields = DEFAULT_REDACT_FIELDS
    log_redact_hmac_key: Annotated[SecretStr | None, BeforeValidator(_blank_as_none)] = Field(
        default=None, validate_default=True
    )

    @property
    def embedding_profile(self) -> EmbeddingProfile:
        return PROFILES[self.embedding_model]

    @property
    def document_min_similarity(self) -> float:
        if self.embedding_model == "bge-m3":
            return self.search_document_min_similarity_bge_m3
        return self.search_document_min_similarity

    @field_validator("summary_max_tokens")
    @classmethod
    def _tokens_fit_the_context(cls, value: int, info: ValidationInfo) -> int:

error: patch failed: app/config.py:147
Checking patch app/bootstrap/steps/summary_model.py...
Checking patch app/bootstrap/steps/remote_embedding_model.py...
Checking patch app/bootstrap/steps/pipelines.py...
Checking patch app/bootstrap/steps/indices.py...
Checking patch app/bootstrap/steps/embedding_model.py...
Checking patch app/bootstrap/steps/cluster.py...
Checking patch app/bootstrap/steps/__init__.py...
Checking patch app/bootstrap/pipelines.py...
Checking patch app/bootstrap/ollama.py...
Checking patch app/bootstrap/indices.py...
Checking patch app/bootstrap/embedding.py...
Checking patch .env.example...
error: while searching for:
SEARCH_MAX_RESULTS=20
SEARCH_RRF_K=60
SEARCH_DOCUMENT_MIN_SIMILARITY=0.35
SEARCH_DOCUMENT_MIN_SIMILARITY_BGE_M3=0.375
LOG_LEVEL=INFO
LOG_REDACT_FIELDS=email:mask,first_name,last_name,full_name,description,social_links,title,content,summary,embedding_ch
unks,q,query,query_text
LOG_REDACT_HMAC_KEY=

error: patch failed: .env.example:27
Applying patch tests/unit/test_config.py with 1 reject...
Hunk #1 applied cleanly.
Rejected hunk #2.
Applied patch tests/unit/steps/test_remote_embedding_model.py cleanly.
Applied patch tests/unit/steps/test_order.py cleanly.
Applied patch tests/unit/steps/test_embedding_cluster_settings.py cleanly.
Applied patch tests/integration/test_bge_m3.py cleanly.
Applied patch docker-compose.yml cleanly.
Applied patch app/services/search.py cleanly.
Applying patch app/config.py with 1 reject...
Hunk #1 applied cleanly.
Hunk #2 applied cleanly.
Hunk #3 applied cleanly.
Rejected hunk #4.
Applied patch app/bootstrap/steps/summary_model.py cleanly.
Applied patch app/bootstrap/steps/remote_embedding_model.py cleanly.
Applied patch app/bootstrap/steps/pipelines.py cleanly.
Applied patch app/bootstrap/steps/indices.py cleanly.
Applied patch app/bootstrap/steps/embedding_model.py cleanly.
Applied patch app/bootstrap/steps/cluster.py cleanly.
Applied patch app/bootstrap/steps/__init__.py cleanly.
Applied patch app/bootstrap/pipelines.py cleanly.
Applied patch app/bootstrap/ollama.py cleanly.
Applied patch app/bootstrap/indices.py cleanly.
Applied patch app/bootstrap/embedding.py cleanly.
Applying patch .env.example with 1 reject...
Hunk #1 applied cleanly.
Rejected hunk #2.

(exit 1)

$ git status --short
 M .env.example
 D app/bootstrap/embedding.py
 M app/bootstrap/indices.py
 M app/bootstrap/ollama.py
 M app/bootstrap/pipelines.py
 M app/bootstrap/steps/__init__.py
 M app/bootstrap/steps/cluster.py
 M app/bootstrap/steps/embedding_model.py
 M app/bootstrap/steps/indices.py
 M app/bootstrap/steps/pipelines.py
 D app/bootstrap/steps/remote_embedding_model.py
 M app/bootstrap/steps/summary_model.py
 M app/config.py
 M app/services/search.py
 M docker-compose.yml
 M tests/component/test_search.py
 D tests/integration/test_bge_m3.py
 D tests/unit/steps/test_embedding_cluster_settings.py
 M tests/unit/steps/test_order.py
 D tests/unit/steps/test_remote_embedding_model.py
 M tests/unit/test_config.py
 M tests/unit/test_embedding_profiles.py
 M tests/unit/test_search_service.py
?? .env.example.rej
?? app/config.py.rej
?? tests/unit/test_config.py.rej

(exit 0)

$ find . -name '*.rej' -not -path './.git/*'
./.env.example.rej
./app/config.py.rej
./tests/unit/test_config.py.rej

(exit 0)

```

### 4. Reject files removed; the code compared with master before 0046

Script `s05-cleanup.sh`. Against `89fd471^1`, the app, compose file and `.env.example` differ only by the threshold; the tests differ by the threshold and 0047's `test_evaluation_report.py`.

```text
$ rm .env.example.rej app/config.py.rej tests/unit/test_config.py.rej tests/unit/test_embedding_profiles.py

(exit 0)

$ git status --short
 M .env.example
 M Makefile
 D app/bootstrap/embedding.py
 M app/bootstrap/indices.py
 M app/bootstrap/ollama.py
 M app/bootstrap/pipelines.py
 M app/bootstrap/steps/__init__.py
 M app/bootstrap/steps/cluster.py
 M app/bootstrap/steps/embedding_model.py
 M app/bootstrap/steps/indices.py
 M app/bootstrap/steps/pipelines.py
 D app/bootstrap/steps/remote_embedding_model.py
 M app/bootstrap/steps/summary_model.py
 M app/config.py
 M app/services/search.py
 M docker-compose.eval.yml
 M docker-compose.yml
 M scripts/evaluation/run.py
 M tests/component/test_search.py
 D tests/integration/test_bge_m3.py
 D tests/unit/steps/test_embedding_cluster_settings.py
 M tests/unit/steps/test_order.py
 D tests/unit/steps/test_remote_embedding_model.py
 M tests/unit/test_config.py
 D tests/unit/test_embedding_profiles.py
 M tests/unit/test_search_service.py

(exit 0)

$ git diff --stat 89fd471^1 -- app tests docker-compose.yml .env.example
 .env.example                         |   2 +-
 app/config.py                        |   2 +-
 tests/component/test_search.py       |   2 +-
 tests/unit/test_config.py            |   2 +-
 tests/unit/test_evaluation_report.py | 113 +++++++++++++++++++++++++++++++++++
 tests/unit/test_search_service.py    |   2 +-
 6 files changed, 118 insertions(+), 5 deletions(-)

(exit 0)

$ git diff 89fd471^1 -- app docker-compose.yml .env.example
diff --git a/.env.example b/.env.example
index 2dcc4ca..3f87310 100644
--- a/.env.example
+++ b/.env.example
@@ -23,7 +23,7 @@ SEARCH_MAX_CLIENTS=10
 SEARCH_MAX_DOCUMENTS=10
 SEARCH_MAX_RESULTS=20
 SEARCH_RRF_K=60
-SEARCH_DOCUMENT_MIN_SIMILARITY=0.35
+SEARCH_DOCUMENT_MIN_SIMILARITY=0.45
 LOG_LEVEL=INFO
 LOG_REDACT_FIELDS=email:mask,first_name,last_name,full_name,description,social_links,title,content,summary,embedding_chunks,q,query,query_text
 LOG_REDACT_HMAC_KEY=
diff --git a/app/config.py b/app/config.py
index 16667fd..95915a2 100644
--- a/app/config.py
+++ b/app/config.py
@@ -137,7 +137,7 @@ class Settings(BaseSettings):
     search_max_documents: PositiveInt = 10
     search_max_results: PositiveInt = 20
     search_rrf_k: PositiveInt = 60
-    search_document_min_similarity: Similarity = 0.35
+    search_document_min_similarity: Similarity = 0.45
     log_level: LogLevel = "INFO"
     log_redact_fields: RedactFields = DEFAULT_REDACT_FIELDS
     log_redact_hmac_key: Annotated[SecretStr | None, BeforeValidator(_blank_as_none)] = Field(

(exit 0)

```

### 5. `make check`

Script `s06-check.sh`, after every code change.

```text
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
collected 1323 items / 81 deselected / 1242 selected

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
tests/unit/steps/test_summary_model.py ................                  [ 22%]
tests/unit/test_asgi.py .......                                          [ 22%]
tests/unit/test_client_schemas.py ...................................... [ 25%]
........................................................................ [ 31%]
..........................                                               [ 33%]
tests/unit/test_client_service.py ..........                             [ 34%]
tests/unit/test_config.py .............................................. [ 38%]
........................................................................ [ 43%]
...........................................................              [ 48%]
tests/unit/test_context.py ..                                            [ 48%]
tests/unit/test_dependencies.py ............                             [ 49%]
tests/unit/test_document_dependencies.py .                               [ 49%]
tests/unit/test_document_schemas.py ...................................  [ 52%]
tests/unit/test_document_service.py ...................                  [ 54%]
tests/unit/test_documents_repository.py ................                 [ 55%]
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
tests/unit/test_runner.py ........                                       [ 86%]
tests/unit/test_search_queries.py .............                          [ 87%]
tests/unit/test_search_query.py .....................                    [ 88%]
tests/unit/test_search_repositories.py ................................  [ 91%]
tests/unit/test_search_service.py ........                               [ 92%]
tests/unit/test_summarizer.py .......................................... [ 95%]
.......................................................                  [100%]

================================ tests coverage ================================
_______________ coverage: platform linux, python 3.12.16-final-0 _______________

Name    Stmts   Miss Branch BrPart  Cover   Missing
---------------------------------------------------
TOTAL    1552      0    266      0   100%

52 files skipped due to complete coverage.
Required test coverage of 90.0% reached. Total coverage: 100.00%
===================== 1242 passed, 81 deselected in 41.34s =====================

(exit 0)

```

### 6. bge-m3 removed from the test stack's Ollama volume

Script `s06-check.sh`. The volume `nevis-test-ollama-models` is shared by the test and eval stacks.

```text
$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml up -d --wait ollama
 Network nevis-test_llm  Creating
 Network nevis-test_llm  Created
 Container nevis-test-ollama-1  Creating
 Container nevis-test-ollama-1  Created
 Container nevis-test-ollama-1  Starting
 Container nevis-test-ollama-1  Started
 Container nevis-test-ollama-1  Waiting
 Container nevis-test-ollama-1  Healthy

(exit 0)

$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml exec -T ollama ollama list
NAME                            ID              SIZE      MODIFIED     
nevis-test-pull-cache:latest    1b226e2802db    45 MB     2 hours ago     
all-minilm:22m                  1b226e2802db    45 MB     2 hours ago     
bge-m3:latest                   790764642607    1.2 GB    2 hours ago     
qwen2.5:1.5b                    65ec06548149    986 MB    26 hours ago    

(exit 0)

$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml exec -T ollama ollama rm bge-m3
[?2026h[?25l[1G[K[?25h[?2026l[?25l[2K[1G[?25hdeleted 'bge-m3'

(exit 0)

$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml exec -T ollama ollama list
NAME                            ID              SIZE      MODIFIED     
nevis-test-pull-cache:latest    1b226e2802db    45 MB     2 hours ago     
all-minilm:22m                  1b226e2802db    45 MB     2 hours ago     
qwen2.5:1.5b                    65ec06548149    986 MB    26 hours ago    

(exit 0)

$ docker compose -p nevis-test -f docker-compose.yml -f docker-compose.test.yml down -v
 Container nevis-test-ollama-1  Stopping
 Container nevis-test-ollama-1  Stopped
 Container nevis-test-ollama-1  Removing
 Container nevis-test-ollama-1  Removed
 Network nevis-test_llm  Removing
 Network nevis-test_llm  Removed

(exit 0)

```

### 7. `make test-integration`

Script `s06-check.sh`.

```text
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
collected 1323 items / 1242 deselected / 81 selected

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

=============== 81 passed, 1242 deselected in 148.27s (0:02:28) ================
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

### 8. `make eval` without `EMBEDDING_MODEL` (dry run) and the eval compose file

Script `s06-check.sh`. `make -n` prints the commands without running them; no eval stack was started.

```text
$ make -n eval DOCUMENT_USES_EXPANSION=false RUN=9
docker volume create nevis-test-ollama-models >/dev/null
mkdir -p meta/evaluation/0047/minilm-uses-false-run9
docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v
DOCUMENT_USES_EXPANSION=false docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml up -d --build --wait api && { \
	bash scripts/evaluation/memory.sh nevis-eval meta/evaluation/0047/minilm-uses-false-run9/memory.tsv & sampler=$!; \
	DOCUMENT_USES_EXPANSION=false docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml run --rm tools python -m scripts.evaluation.run meta/evaluation/0047/minilm-uses-false-run9 0; \
	status=$?; kill $sampler; }; \
	status=${status:-1}; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml logs --no-color --no-log-prefix api > meta/evaluation/0047/minilm-uses-false-run9/api.log; \
	docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml down -v; exit $status

(exit 0)

$ docker compose -p nevis-eval -f docker-compose.yml -f docker-compose.eval.yml config --quiet

(exit 0)

$ docker ps --format '{{.Names}}'

(exit 0)

```

