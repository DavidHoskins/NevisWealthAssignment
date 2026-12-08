import copy
import json
import logging
from collections.abc import AsyncIterator, Iterator
from typing import Any

import httpx
import pytest
import respx
from opensearchpy import RequestError

from app.bootstrap.context import StartupContext
from app.bootstrap.embedding import BGE_M3, MINILM, EmbeddingModel
from app.bootstrap.indices import MAPPINGS, IndexMapping, mappings_for
from app.bootstrap.ollama import PULL_PATH, TAGS_PATH
from app.bootstrap.runner import StartupCheckError
from app.bootstrap.steps.embedding_model import ensure_embedding_model
from app.bootstrap.steps.indices import ensure_indices
from app.bootstrap.steps.pipelines import ensure_ingest_pipeline, ensure_search_pipeline
from app.bootstrap.steps.remote_embedding_model import (
    CHECK_TEXT,
    connector,
    ensure_embedding_ollama_model,
    remote_model_name,
)
from app.config import Settings
from tests.fakes import FakeCluster, FakeClusterFactory, FakeOllama, tags
from tests.logs import messages

pytestmark = pytest.mark.usefixtures("short_delays", "environment")

OLLAMA_URL = "http://ollama.invalid:11434"
NAME = "ollama/bge-m3"
URL = "http://ollama:11434/v1/embeddings"
FOUND_ID = "remote-found"
PULLED = [{"status": "pulling manifest"}, {"status": "success"}]


def bge_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "embedding_model": "bge-m3",
        "opensearch_startup_timeout_seconds": 0.2,
        "embedding_model_deploy_timeout_seconds": 0.3,
    }
    return Settings(**(values | overrides))


def stored_connector(sent: dict[str, Any]) -> dict[str, Any]:
    found = copy.deepcopy(sent)
    found["version"] = str(found["version"])
    found["client_config"] |= {"max_connection": 30, "retry_backoff_millis": 200}
    for action in found["actions"]:
        action["action_type"] = action["action_type"].upper()
    return found


def remote_model(
    state: str, settings: Settings | None = None, *, algorithm: str = "REMOTE", **changes: Any
) -> dict[str, Any]:
    sent = connector(settings or bge_settings())
    sent["actions"][0] |= changes.pop("action", {})
    sent |= changes
    return {
        "name": remote_model_name(settings or bge_settings()),
        "algorithm": algorithm,
        "model_state": state,
        "connector": stored_connector(sent),
    }


def vectors(count: int, dimension: int = 1024) -> dict[str, Any]:
    output = [
        {
            "name": "sentence_embedding",
            "data_type": "FLOAT32",
            "shape": [dimension],
            "data": [0.01] * dimension,
        }
        for _ in range(count)
    ]
    return {"inference_results": [{"output": output, "status_code": 200}]}


class RemoteML:
    def __init__(self) -> None:
        self.models: dict[str, dict[str, Any]] = {}
        self.tasks: dict[str, dict[str, str]] = {}
        self.searches: list[dict[str, Any]] = []
        self.registered: list[dict[str, Any]] = []
        self.deployed: list[str] = []
        self.predictions: list[tuple[str, str, dict[str, Any]]] = []
        self.prediction: object = None

    def task(self, task_type: str, model_id: str) -> dict[str, str]:
        task_id = f"task-{len(self.tasks) + 1}"
        self.tasks[task_id] = {"task_type": task_type, "model_id": model_id}
        return {"task_id": task_id, "status": "CREATED", "model_id": model_id}

    async def search_models(self, *, body: dict[str, Any], **_: object) -> dict[str, Any]:
        self.searches.append(body)
        hits = [{"_id": key, "_source": copy.deepcopy(value)} for key, value in self.models.items()]
        return {"hits": {"hits": hits}}

    async def register_model(self, *, body: dict[str, Any], **_: object) -> dict[str, str]:
        self.registered.append(copy.deepcopy(body))
        model_id = f"remote-{len(self.models) + 1}"
        self.models[model_id] = {
            "name": body["name"],
            "algorithm": body["function_name"].upper(),
            "model_state": "REGISTERED",
            "connector": stored_connector(body["connector"]),
        }
        return self.task("REGISTER_MODEL", model_id)

    async def deploy_model(self, *, model_id: str, **_: object) -> dict[str, str]:
        self.deployed.append(model_id)
        return self.task("DEPLOY_MODEL", model_id)

    async def get_task(self, *, task_id: str, **_: object) -> dict[str, str]:
        task = self.tasks[task_id]
        if task["task_type"] == "DEPLOY_MODEL":
            self.models[task["model_id"]]["model_state"] = "DEPLOYED"
        return {"state": "COMPLETED"} | task

    async def get_model(self, *, model_id: str, **_: object) -> dict[str, Any]:
        return copy.deepcopy(self.models[model_id])

    async def predict(
        self, *, algorithm_name: str, model_id: str, body: dict[str, Any], **_: object
    ) -> object:
        self.predictions.append((algorithm_name, model_id, copy.deepcopy(body)))
        if isinstance(self.prediction, BaseException):
            raise self.prediction
        return self.prediction if self.prediction is not None else vectors(len(body["text_docs"]))


@pytest.fixture
def remote(
    fake_cluster: FakeClusterFactory, fake_ollama: FakeOllama, monkeypatch: pytest.MonkeyPatch
) -> Any:
    def build(settings: Settings | None = None) -> tuple[StartupContext, RemoteML]:
        cluster = fake_cluster("green")
        ml = RemoteML()
        for method in (
            "search_models",
            "register_model",
            "deploy_model",
            "get_task",
            "get_model",
            "predict",
        ):
            monkeypatch.setattr(cluster.client.plugins.ml, method, getattr(ml, method))
        context = StartupContext(settings or bge_settings(), cluster.client, fake_ollama.client)
        return context, ml

    return build


async def test_an_empty_cluster_gets_the_remote_model_registered_deployed_and_checked(
    remote: Any, logs: pytest.LogCaptureFixture
) -> None:
    context, ml = remote()

    await ensure_embedding_model(context)

    [model_id] = ml.models
    assert ml.registered == [
        {
            "name": NAME,
            "function_name": "remote",
            "description": "bge-m3 embeddings from Ollama",
            "connector": connector(context.settings),
        }
    ]
    assert ml.deployed == [model_id]
    assert ml.predictions == [
        (
            "text_embedding",
            model_id,
            {
                "text_docs": [CHECK_TEXT],
                "return_number": True,
                "target_response": ["sentence_embedding"],
            },
        )
    ]
    assert context.embedding_model_id == model_id
    info = messages(logs, logging.INFO)
    assert f"Registering embedding model {NAME} (remote, {URL})" in info
    assert f"Embedding model {model_id} answered with a 1024-dimension vector" in info
    assert info[-1] == f"Embedding model {model_id} is deployed"


def test_the_connector_posts_to_ollamas_openai_embeddings_endpoint(environment: None) -> None:
    assert connector(bge_settings(ollama_url="http://embed.internal:8080")) == {
        "name": f"{NAME} connector",
        "description": "bge-m3 embeddings from Ollama",
        "version": 1,
        "protocol": "http",
        "parameters": {"model": "bge-m3"},
        "client_config": {"read_timeout": 60, "connection_timeout": 10},
        "actions": [
            {
                "action_type": "predict",
                "method": "POST",
                "url": "http://embed.internal:8080/v1/embeddings",
                "headers": {"content-type": "application/json"},
                "request_body": '{ "model": "${parameters.model}", "input": ${parameters.input} }',
                "pre_process_function": "connector.pre_process.openai.embedding",
                "post_process_function": "connector.post_process.openai.embedding",
            }
        ],
    }


async def test_a_deployed_matching_model_is_reused_and_checked_again(remote: Any) -> None:
    context, ml = remote()
    ml.models[FOUND_ID] = remote_model("DEPLOYED")

    await ensure_embedding_model(context)

    assert ml.registered == []
    assert ml.deployed == []
    assert [model_id for _, model_id, _ in ml.predictions] == [FOUND_ID]
    assert context.embedding_model_id == FOUND_ID


async def test_a_registered_matching_model_is_deployed_then_checked(remote: Any) -> None:
    context, ml = remote()
    ml.models[FOUND_ID] = remote_model("UNDEPLOYED")

    await ensure_embedding_model(context)

    assert ml.registered == []
    assert ml.deployed == [FOUND_ID]
    assert len(ml.predictions) == 1


async def test_the_remote_model_is_looked_up_by_its_exact_name(remote: Any) -> None:
    context, ml = remote(bge_settings(embedding_ollama_model="bge-m3:567m"))

    await ensure_embedding_model(context)

    [search] = ml.searches
    assert search["query"]["bool"]["filter"] == [{"term": {"name.keyword": "ollama/bge-m3:567m"}}]
    assert ml.registered[0]["connector"]["parameters"] == {"model": "bge-m3:567m"}


@pytest.mark.parametrize(
    ("changes", "part"),
    [
        ({"action": {"url": "http://ollama:11434/api/embed"}}, "url"),
        ({"parameters": {"model": "mxbai-embed-large"}}, "model"),
        ({"action": {"request_body": '{"input": ${parameters.input}}'}}, "request body"),
        (
            {"action": {"pre_process_function": "connector.pre_process.default.embedding"}},
            "pre-process",
        ),
        ({"action": {"post_process_function": "return params;"}}, "post-process"),
        ({"actions": []}, "one predict action"),
    ],
    ids=["url", "model", "body", "pre-process", "post-process", "no-action"],
)
async def test_a_found_model_with_another_connector_stops_startup(
    remote: Any, changes: dict[str, Any], part: str
) -> None:
    context, ml = remote()
    ml.models[FOUND_ID] = remote_model("DEPLOYED", **changes)

    with pytest.raises(StartupCheckError) as raised:
        await ensure_embedding_model(context)

    message = str(raised.value)
    assert FOUND_ID in message
    assert part in message
    undeploy = message.find(f"POST _plugins/_ml/models/{FOUND_ID}/_undeploy")
    assert 0 <= undeploy < message.find(f"DELETE _plugins/_ml/models/{FOUND_ID}")
    assert ml.deployed == []
    assert ml.predictions == []


async def test_a_found_model_that_is_not_remote_stops_startup(remote: Any) -> None:
    context, ml = remote()
    ml.models[FOUND_ID] = remote_model("DEPLOYED", algorithm="TEXT_EMBEDDING")

    with pytest.raises(StartupCheckError, match=rf"{FOUND_ID}.*TEXT_EMBEDDING.*REMOTE"):
        await ensure_embedding_model(context)

    assert ml.predictions == []


async def test_a_found_model_in_another_state_stops_startup(remote: Any) -> None:
    context, ml = remote()
    ml.models[FOUND_ID] = remote_model("DEPLOY_FAILED")

    with pytest.raises(StartupCheckError, match=rf"{FOUND_ID} is DEPLOY_FAILED"):
        await ensure_embedding_model(context)

    assert ml.predictions == []


async def test_two_remote_models_with_the_name_stop_startup(remote: Any) -> None:
    context, ml = remote()
    ml.models = {"remote-a": remote_model("DEPLOYED"), "remote-b": remote_model("REGISTERED")}

    with pytest.raises(StartupCheckError, match=r"Found 2 models named ollama/bge-m3"):
        await ensure_embedding_model(context)


@pytest.mark.parametrize(
    ("reply", "described"),
    [
        (vectors(1, 512), "a 512-dimension vector"),
        (vectors(2), "2 vectors"),
        ({"inference_results": []}, "no vector"),
    ],
    ids=["dimension", "two", "none"],
)
async def test_a_wrong_check_vector_stops_startup(
    remote: Any, reply: dict[str, Any], described: str
) -> None:
    context, ml = remote()
    ml.prediction = reply

    with pytest.raises(StartupCheckError) as raised:
        await ensure_embedding_model(context)

    message = str(raised.value)
    assert described in message
    assert "one 1024-dimension vector" in message
    assert "EMBEDDING_OLLAMA_MODEL" in message
    assert context.embedding_model_id is None


async def test_a_failed_check_call_stops_startup(remote: Any) -> None:
    context, ml = remote()
    error = RequestError(400, "illegal_argument_exception", "private ip address")
    ml.prediction = error

    with pytest.raises(StartupCheckError, match=r"embed a test text.*400") as raised:
        await ensure_embedding_model(context)

    assert raised.value.__cause__ is error
    assert context.embedding_model_id is None


@pytest.fixture
def ollama_mock() -> Iterator[respx.MockRouter]:
    with respx.mock(base_url=OLLAMA_URL, assert_all_called=False) as router:
        yield router


@pytest.fixture
async def ollama() -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(base_url=OLLAMA_URL) as client:
        yield client


def pull_context(
    fake_cluster: FakeClusterFactory, ollama: httpx.AsyncClient, model: EmbeddingModel
) -> StartupContext:
    settings = Settings(embedding_model=model, ollama_url=OLLAMA_URL)
    return StartupContext(settings, fake_cluster("green").client, ollama)


async def test_with_minilm_nothing_is_pulled(
    fake_cluster: FakeClusterFactory, ollama: httpx.AsyncClient, ollama_mock: respx.MockRouter
) -> None:
    tags_route = ollama_mock.get(TAGS_PATH)

    await ensure_embedding_ollama_model(pull_context(fake_cluster, ollama, "minilm"))

    assert not tags_route.called


async def test_with_bge_m3_a_listed_model_is_not_pulled(
    fake_cluster: FakeClusterFactory,
    ollama: httpx.AsyncClient,
    ollama_mock: respx.MockRouter,
    logs: pytest.LogCaptureFixture,
) -> None:
    ollama_mock.get(TAGS_PATH).mock(return_value=httpx.Response(200, json=tags("bge-m3:latest")))
    pull_route = ollama_mock.post(PULL_PATH)

    await ensure_embedding_ollama_model(pull_context(fake_cluster, ollama, "bge-m3"))

    assert not pull_route.called
    assert "Found embedding model bge-m3 in Ollama" in messages(logs)


async def test_with_bge_m3_a_missing_model_is_pulled(
    fake_cluster: FakeClusterFactory,
    ollama: httpx.AsyncClient,
    ollama_mock: respx.MockRouter,
    logs: pytest.LogCaptureFixture,
) -> None:
    ollama_mock.get(TAGS_PATH).mock(
        side_effect=[
            httpx.Response(200, json=tags("qwen2.5:1.5b")),
            httpx.Response(200, json=tags("qwen2.5:1.5b", "bge-m3:latest")),
        ]
    )
    pull_route = ollama_mock.post(PULL_PATH).mock(
        return_value=httpx.Response(
            200, content=b"".join(json.dumps(line).encode() + b"\n" for line in PULLED)
        )
    )

    await ensure_embedding_ollama_model(pull_context(fake_cluster, ollama, "bge-m3"))

    assert json.loads(pull_route.calls.last.request.content) == {"model": "bge-m3"}
    logged = messages(logs)
    assert "Pulling embedding model bge-m3 into Ollama (up to 900.0 s)" in logged
    assert logged[-1] == "Pulled embedding model bge-m3"


async def test_a_failed_embedding_model_pull_names_its_setting(
    fake_cluster: FakeClusterFactory, ollama: httpx.AsyncClient, ollama_mock: respx.MockRouter
) -> None:
    ollama_mock.get(TAGS_PATH).mock(return_value=httpx.Response(200, json=tags()))
    ollama_mock.post(PULL_PATH).mock(return_value=httpx.Response(400, json={"error": "invalid"}))

    with pytest.raises(StartupCheckError, match="EMBEDDING_OLLAMA_MODEL"):
        await ensure_embedding_ollama_model(pull_context(fake_cluster, ollama, "bge-m3"))


def profile_context(
    cluster: FakeCluster, ollama: FakeOllama, model: EmbeddingModel
) -> StartupContext:
    return StartupContext(
        Settings(embedding_model=model), cluster.client, ollama.client, "remote-1"
    )


async def test_with_bge_m3_the_pipelines_are_created_under_their_own_names(
    fake_cluster: FakeClusterFactory, fake_ollama: FakeOllama, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    context = profile_context(cluster, fake_ollama, "bge-m3")

    await ensure_ingest_pipeline(context)
    await ensure_search_pipeline(context)

    assert [name for name, _ in cluster.ingest.writes] == ["documents-ingest-bge-m3"]
    assert [name for name, _ in cluster.search_pipeline.writes] == ["documents-hybrid-bge-m3"]
    assert cluster.ingest.reads == ["documents-ingest-bge-m3"]
    info = messages(logs, logging.INFO)
    assert "Created ingest pipeline documents-ingest-bge-m3 version 2 with model remote-1" in info


def documents(model: EmbeddingModel) -> IndexMapping:
    profile = BGE_M3 if model == "bge-m3" else MINILM
    [mapping] = [mapping for mapping in mappings_for(profile) if mapping.alias == "documents"]
    return mapping


@pytest.fixture
def aliased_cluster(fake_cluster: FakeClusterFactory, monkeypatch: pytest.MonkeyPatch) -> Any:
    def build() -> tuple[FakeCluster, list[dict[str, Any]]]:
        cluster = fake_cluster("green")
        for mapping in MAPPINGS:
            if mapping.alias != "documents":
                cluster.indices.add(mapping.index, mapping.definition())
        updates: list[dict[str, Any]] = []

        async def update_aliases(*, body: dict[str, Any], **_: object) -> dict[str, bool]:
            updates.append(copy.deepcopy(body))
            for action in body["actions"]:
                [(kind, target)] = action.items()
                aliases = cluster.indices.indices[target["index"]]["aliases"]
                if kind == "remove":
                    del aliases[target["alias"]]
                else:
                    aliases[target["alias"]] = {}
            return {"acknowledged": True}

        monkeypatch.setattr(cluster.client.indices, "update_aliases", update_aliases)
        return cluster, updates

    return build


async def test_with_bge_m3_an_empty_cluster_gets_the_bge_m3_documents_index(
    aliased_cluster: Any, fake_ollama: FakeOllama
) -> None:
    cluster, updates = aliased_cluster()

    await ensure_indices(profile_context(cluster, fake_ollama, "bge-m3"))

    mapping = documents("bge-m3")
    assert cluster.indices.created == [(mapping.index, mapping.definition())]
    assert updates == []


@pytest.mark.parametrize(
    ("model", "other"), [("bge-m3", "minilm"), ("minilm", "bge-m3")], ids=["to-bge-m3", "to-minilm"]
)
@pytest.mark.parametrize("target_exists", [False, True], ids=["new-target", "kept-target"])
async def test_the_alias_moves_from_the_other_models_index_of_the_same_version(
    aliased_cluster: Any,
    fake_ollama: FakeOllama,
    logs: pytest.LogCaptureFixture,
    model: EmbeddingModel,
    other: EmbeddingModel,
    target_exists: bool,
) -> None:
    cluster, updates = aliased_cluster()
    target, source = documents(model), documents(other)
    cluster.indices.add(source.index, source.definition())
    if target_exists:
        cluster.indices.add(target.index, target.definition(with_alias=False))

    await ensure_indices(profile_context(cluster, fake_ollama, model))

    assert updates == [
        {
            "actions": [
                {"remove": {"index": source.index, "alias": "documents"}},
                {"add": {"index": target.index, "alias": "documents"}},
            ]
        }
    ]
    expected_created = (
        [] if target_exists else [(target.index, target.definition(with_alias=False))]
    )
    assert cluster.indices.created == expected_created
    assert set(cluster.indices.indices) >= {source.index, target.index}
    info = messages(logs, logging.INFO)
    assert f"Moved alias documents from {source.index} to {target.index}" in info
    assert (
        f"Found index {target.index} behind alias documents at schema version {target.version}"
        in info
    )


@pytest.mark.parametrize(
    "found",
    [
        ["documents-v1"],
        ["documents-bge-m3-v1"],
        ["documents-v2", "documents-bge-m3-v2"],
    ],
    ids=["older-minilm", "older-bge-m3", "both"],
)
async def test_any_other_alias_state_still_stops_startup(
    aliased_cluster: Any, fake_ollama: FakeOllama, found: list[str]
) -> None:
    cluster, updates = aliased_cluster()
    for name in found:
        cluster.indices.add(name, documents("minilm").definition())

    with pytest.raises(StartupCheckError, match="make clean"):
        await ensure_indices(profile_context(cluster, fake_ollama, "bge-m3"))

    assert updates == []
