import asyncio
import copy
import json
from collections.abc import Callable, Sequence
from typing import Any

import httpx
from opensearchpy import AsyncOpenSearch, NotFoundError, RequestError

from app.bootstrap.context import StartupContext
from app.bootstrap.ollama import TAGS_PATH
from app.bootstrap.steps.cluster import ML_NODE_SETTING
from app.repositories.emails import EmailTaken
from app.schemas.clients import Client
from app.schemas.documents import Document, DocumentSummary
from app.services.errors import DependencyUnavailable

HANG = object()
EXHAUSTED = object()

MODEL_NAME = "huggingface/sentence-transformers/all-MiniLM-L6-v2"
CONTENT_HASH = "25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"
DEPLOYED_MODEL_ID = "minilm-deployed"


async def answer(reply: object) -> object:
    if reply is HANG:
        await asyncio.Event().wait()
    if isinstance(reply, BaseException):
        raise reply
    return reply


class Script:
    def __init__(self, replies: Sequence[object], *, repeat_last: bool = True) -> None:
        self.replies = list(replies)
        self.repeat_last = repeat_last
        self.calls = 0

    def next(self) -> object:
        if self.calls < len(self.replies):
            reply = self.replies[self.calls]
        else:
            reply = self.replies[-1] if self.repeat_last else EXHAUSTED
        self.calls += 1
        return reply


def model(
    state: str, *, content_hash: str = CONTENT_HASH, model_format: str = "TORCH_SCRIPT"
) -> dict[str, str]:
    return {
        "name": MODEL_NAME,
        "model_state": state,
        "model_format": model_format,
        "model_content_hash_value": content_hash,
    }


class FakeApi:
    def __init__(self, errors: dict[str, BaseException]) -> None:
        self.errors = errors

    def fail_if_set(self, method: str) -> None:
        if method in self.errors:
            raise self.errors[method]


class FakeEmailReservations(FakeApi):
    def __init__(self, errors: dict[str, BaseException] | None = None) -> None:
        super().__init__(errors or {})
        self.reservations: dict[str, str] = {}

    async def reserve(self, key: str, client_id: str) -> None:
        self.fail_if_set("reserve")
        if key in self.reservations:
            raise EmailTaken
        self.reservations[key] = client_id

    async def release(self, key: str, client_id: str) -> None:
        self.fail_if_set("release")
        if self.reservations.get(key) == client_id:
            del self.reservations[key]


class FakeClients(FakeApi):
    def __init__(self, errors: dict[str, BaseException] | None = None) -> None:
        super().__init__(errors or {})
        self.clients: dict[str, Client] = {}
        self.found: list[Client] = []
        self.searches: list[tuple[str, int]] = []

    async def save(self, client: Client) -> None:
        self.fail_if_set("save")
        if client.id in self.clients:
            raise DependencyUnavailable("opensearch")
        self.clients[client.id] = client

    async def exists(self, client_id: str) -> bool:
        self.fail_if_set("exists")
        return client_id in self.clients

    async def search(self, q: str, size: int) -> list[Client]:
        self.searches.append((q, size))
        self.fail_if_set("search")
        return list(self.found)


class FakeMLCommons(FakeApi):
    def __init__(self, errors: dict[str, BaseException]) -> None:
        super().__init__(errors)
        self.models: dict[str, dict[str, str]] = {DEPLOYED_MODEL_ID: model("DEPLOYED")}
        self.registered: list[dict[str, Any]] = []
        self.deployed: list[str] = []
        self.searches: list[dict[str, Any]] = []
        self.registered_hash = CONTENT_HASH
        self.tasks: dict[str, dict[str, str]] = {}
        self.task_scripts: dict[str, Script] = {}
        self.model_script: Script | None = None
        self.profile_script: Script | None = None

    def new_task(self, task_type: str, model_id: str = "") -> dict[str, str]:
        task_id = f"task-{len(self.tasks) + 1}"
        self.tasks[task_id] = {"task_type": task_type, "model_id": model_id}
        return {"task_id": task_id, "status": "CREATED"}

    async def search_models(self, *, body: dict[str, Any], **_: object) -> dict[str, Any]:
        self.fail_if_set("plugins.ml.search_models")
        self.searches.append(body)
        hits = [{"_id": key, "_source": dict(value)} for key, value in self.models.items()]
        return {"hits": {"total": {"value": len(hits)}, "hits": hits}}

    async def register_model(self, *, body: dict[str, Any], **_: object) -> dict[str, str]:
        self.fail_if_set("plugins.ml.register_model")
        self.registered.append(body)
        return self.new_task("REGISTER_MODEL")

    async def deploy_model(self, *, model_id: str, **_: object) -> dict[str, str]:
        self.fail_if_set("plugins.ml.deploy_model")
        self.deployed.append(model_id)
        return self.new_task("DEPLOY_MODEL", model_id)

    async def get_task(self, *, task_id: str, **_: object) -> dict[str, Any]:
        self.fail_if_set("plugins.ml.get_task")
        task = self.tasks[task_id]
        task_type = task["task_type"]
        script = self.task_scripts.get(task_type)
        reply = "COMPLETED" if script is None else await answer(script.next())
        response: dict[str, Any] = {"task_type": task_type, "state": reply}
        if isinstance(reply, dict):
            response |= reply
        if response["state"] == "COMPLETED":
            self.complete(task)
        if task["model_id"]:
            response["model_id"] = task["model_id"]
        return response

    def complete(self, task: dict[str, str]) -> None:
        if task["task_type"] == "REGISTER_MODEL" and not task["model_id"]:
            task["model_id"] = f"minilm-{len(self.models) + 1}"
            self.models[task["model_id"]] = model("REGISTERED", content_hash=self.registered_hash)
        elif task["task_type"] == "DEPLOY_MODEL":
            self.models[task["model_id"]]["model_state"] = "DEPLOYED"

    async def get_model(self, *, model_id: str, **_: object) -> dict[str, str]:
        self.fail_if_set("plugins.ml.get_model")
        found = dict(self.models[model_id])
        if self.model_script is not None:
            state = await answer(self.model_script.next())
            if state is not EXHAUSTED:
                found["model_state"] = str(state)
        return found

    async def get_profile_models(self, *, model_id: str, **_: object) -> dict[str, Any]:
        self.fail_if_set("plugins.ml.get_profile_models")
        script = self.profile_script
        reply = "DEPLOYED" if script is None else await answer(script.next())
        return reply if isinstance(reply, dict) else profile({model_id: str(reply)})


def profile(*nodes: dict[str, str]) -> dict[str, Any]:
    return {
        "nodes": {
            f"node-{number}": {
                "models": {model_id: {"model_state": state} for model_id, state in node.items()}
            }
            for number, node in enumerate(nodes, 1)
        }
    }


class FakePipelines(FakeApi):
    def __init__(self, errors: dict[str, BaseException], get_method: str, put_method: str) -> None:
        super().__init__(errors)
        self.get_method = get_method
        self.put_method = put_method
        self.pipelines: dict[str, dict[str, Any]] = {}
        self.reads: list[str] = []
        self.writes: list[tuple[str, dict[str, Any]]] = []

    async def get(self, *, id: str, **_: object) -> dict[str, Any]:
        self.fail_if_set(self.get_method)
        self.reads.append(id)
        if id not in self.pipelines:
            raise NotFoundError(404, "resource_not_found_exception", {})
        return {id: copy.deepcopy(self.pipelines[id])}

    async def put(self, *, id: str, body: dict[str, Any], **_: object) -> dict[str, object]:
        self.fail_if_set(self.put_method)
        self.writes.append((id, copy.deepcopy(body)))
        self.pipelines[id] = copy.deepcopy(body)
        return {"acknowledged": True}


class FakeIndices(FakeApi):
    def __init__(self, errors: dict[str, BaseException]) -> None:
        super().__init__(errors)
        self.indices: dict[str, dict[str, Any]] = {}
        self.reads: list[str] = []
        self.created: list[tuple[str, dict[str, Any]]] = []
        self.created_elsewhere: dict[str, dict[str, Any]] = {}

    def add(self, index: str, body: dict[str, Any]) -> None:
        self.indices[index] = {
            "aliases": copy.deepcopy(body.get("aliases", {})),
            "mappings": copy.deepcopy(body.get("mappings", {})),
            "settings": copy.deepcopy(body.get("settings", {})),
        }

    async def get(self, *, index: str, **_: object) -> dict[str, Any]:
        self.fail_if_set("indices.get")
        self.reads.append(index)
        found = {
            name: copy.deepcopy(body)
            for name, body in self.indices.items()
            if name == index or index in body["aliases"]
        }
        if not found:
            raise NotFoundError(404, "index_not_found_exception", {})
        return found

    async def create(self, *, index: str, body: dict[str, Any], **_: object) -> dict[str, Any]:
        self.fail_if_set("indices.create")
        if index in self.created_elsewhere:
            self.add(index, self.created_elsewhere[index])
        if index in self.indices:
            raise RequestError(400, "resource_already_exists_exception", {})
        self.created.append((index, copy.deepcopy(body)))
        self.add(index, body)
        return {"acknowledged": True, "shards_acknowledged": True, "index": index}


class FakeCluster(FakeApi):
    def __init__(self, client: AsyncOpenSearch, replies: Sequence[object]) -> None:
        super().__init__({})
        self.client = client
        self.health_script = Script(replies)
        self.closed = False
        self.settings: dict[str, dict[str, str]] = {
            "persistent": {ML_NODE_SETTING: "false"},
            "transient": {},
        }
        self.settings_writes: list[dict[str, Any]] = []
        self.ml = FakeMLCommons(self.errors)
        self.ingest = FakePipelines(self.errors, "ingest.get_pipeline", "ingest.put_pipeline")
        self.search_pipeline = FakePipelines(
            self.errors, "search_pipeline.get", "search_pipeline.put"
        )
        self.indices = FakeIndices(self.errors)

    @property
    def calls(self) -> int:
        return self.health_script.calls

    async def health(self, **_: object) -> dict[str, str]:
        self.fail_if_set("cluster.health")
        return {"status": str(await answer(self.health_script.next()))}

    async def get_settings(self, **_: object) -> dict[str, dict[str, str]]:
        self.fail_if_set("cluster.get_settings")
        return {scope: dict(values) for scope, values in self.settings.items()}

    async def put_settings(self, *, body: dict[str, Any], **_: object) -> dict[str, object]:
        self.fail_if_set("cluster.put_settings")
        self.settings_writes.append(body)
        for scope, values in body.items():
            for name, value in values.items():
                self.settings[scope][name] = str(value).lower()
        return {"acknowledged": True}

    async def close(self) -> None:
        self.fail_if_set("close")
        self.closed = True


FakeClusterFactory = Callable[..., FakeCluster]
ContextFactory = Callable[..., StartupContext]


def tags(*names: str) -> dict[str, Any]:
    return {
        "models": [
            {
                "name": name,
                "model": name,
                "modified_at": "2026-12-06T15:10:02.143Z",
                "size": 986048512,
                "digest": "65ec06548149f7a1a5c3e1c6c1c2a3b4d5e6f708192a3b4c5d6e7f8091a2b3c4",
                "details": {"format": "gguf", "family": "qwen2"},
            }
            for name in names
        ]
    }


class FakeSummarizer:
    def __init__(
        self,
        summary: str = "A short summary of the document.",
        uses: str = "Record of the document's facts",
    ) -> None:
        self.summary = summary
        self.uses = uses
        self.error: BaseException | None = None
        self.uses_error: BaseException | None = None
        self.calls: list[tuple[str, str]] = []
        self.uses_calls: list[tuple[str, str]] = []

    async def summarise(self, title: str, content: str) -> str:
        self.calls.append((title, content))
        if self.error is not None:
            raise self.error
        return self.summary

    async def describe_uses(self, title: str, content: str) -> str:
        self.uses_calls.append((title, content))
        if self.uses_error is not None:
            raise self.uses_error
        return self.uses


class FakeDocuments:
    def __init__(self) -> None:
        self.saved: dict[str, Document] = {}
        self.uses: dict[str, str | None] = {}
        self.error: BaseException | None = None
        self.calls: list[Document] = []
        self.found: list[DocumentSummary] = []
        self.searches: list[tuple[str, int, float]] = []

    async def save(self, document: Document, uses: str | None) -> None:
        self.calls.append(document)
        if self.error is not None:
            raise self.error
        if document.id in self.saved:
            raise DependencyUnavailable("opensearch")
        self.saved[document.id] = document
        self.uses[document.id] = uses

    async def search(self, q: str, size: int, min_similarity: float) -> list[DocumentSummary]:
        self.searches.append((q, size, min_similarity))
        if self.error is not None:
            raise self.error
        return list(self.found)


class FakeOllama:
    def __init__(self, *models: str) -> None:
        self.status = 200
        self.body: object = tags(*models)
        self.error: object = None
        self.client = httpx.AsyncClient(
            transport=httpx.MockTransport(self.handle), base_url="http://ollama.invalid:11434"
        )

    async def handle(self, request: httpx.Request) -> httpx.Response:
        assert request.url.path == TAGS_PATH
        if self.error is not None:
            await answer(self.error)
        content = self.body if isinstance(self.body, bytes) else json.dumps(self.body).encode()
        return httpx.Response(self.status, content=content)
