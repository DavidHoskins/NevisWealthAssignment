import asyncio
from collections.abc import Callable, Sequence
from typing import Any

from opensearchpy import AsyncOpenSearch, NotFoundError

HANG = object()

ML_NODE_SETTING = "plugins.ml_commons.only_run_on_ml_node"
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
    def __init__(self, replies: Sequence[object]) -> None:
        self.replies = list(replies)
        self.calls = 0

    def next(self) -> object:
        reply = self.replies[min(self.calls, len(self.replies) - 1)]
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


class FakeMLCommons:
    def __init__(self) -> None:
        self.models: dict[str, dict[str, str]] = {DEPLOYED_MODEL_ID: model("DEPLOYED")}
        self.registered: list[dict[str, Any]] = []
        self.deployed: list[str] = []
        self.searches: list[dict[str, Any]] = []
        self.task_replies: dict[str, Sequence[object]] = {}
        self.model_states: Sequence[object] = ()
        self.registered_hash = CONTENT_HASH
        self.errors: dict[str, BaseException] = {}
        self.tasks: dict[str, dict[str, str]] = {}
        self.scripts: dict[str, Script] = {}
        self.model_script: Script | None = None

    def fail_if_scripted(self, method: str) -> None:
        if method in self.errors:
            raise self.errors[method]

    def new_task(self, task_type: str, model_id: str = "") -> dict[str, str]:
        task_id = f"task-{len(self.tasks) + 1}"
        self.tasks[task_id] = {"task_type": task_type, "model_id": model_id}
        return {"task_id": task_id, "status": "CREATED"}

    async def search_models(self, *, body: dict[str, Any], **_: object) -> dict[str, Any]:
        self.fail_if_scripted("search_models")
        self.searches.append(body)
        hits = [{"_id": key, "_source": dict(value)} for key, value in self.models.items()]
        return {"hits": {"total": {"value": len(hits)}, "hits": hits}}

    async def register_model(self, *, body: dict[str, Any], **_: object) -> dict[str, str]:
        self.fail_if_scripted("register_model")
        self.registered.append(body)
        return self.new_task("REGISTER_MODEL")

    async def deploy_model(self, *, model_id: str, **_: object) -> dict[str, str]:
        self.fail_if_scripted("deploy_model")
        self.deployed.append(model_id)
        return self.new_task("DEPLOY_MODEL", model_id)

    async def get_task(self, *, task_id: str, **_: object) -> dict[str, Any]:
        task = self.tasks[task_id]
        task_type = task["task_type"]
        script = self.scripts.setdefault(
            task_type, Script(self.task_replies.get(task_type, ["COMPLETED"]))
        )
        reply = await answer(script.next())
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
        if model_id not in self.models:
            raise NotFoundError(404, "status_exception", {})
        if self.model_states:
            if self.model_script is None:
                self.model_script = Script(self.model_states)
            state = await answer(self.model_script.next())
            self.models[model_id]["model_state"] = str(state)
        return dict(self.models[model_id])


class FakeCluster:
    def __init__(self, client: AsyncOpenSearch, replies: Sequence[object]) -> None:
        self.client = client
        self.replies = replies
        self.calls = 0
        self.closed = False
        self.settings: dict[str, dict[str, str]] = {
            "persistent": {ML_NODE_SETTING: "false"},
            "transient": {},
        }
        self.settings_writes: list[dict[str, Any]] = []
        self.settings_error: BaseException | None = None
        self.ml = FakeMLCommons()

    async def health(self, **_: object) -> dict[str, str]:
        reply = self.replies[min(self.calls, len(self.replies) - 1)]
        self.calls += 1
        return {"status": str(await answer(reply))}

    async def get_settings(self, **_: object) -> dict[str, dict[str, str]]:
        if self.settings_error is not None:
            raise self.settings_error
        return {scope: dict(values) for scope, values in self.settings.items()}

    async def put_settings(self, *, body: dict[str, Any], **_: object) -> dict[str, object]:
        self.settings_writes.append(body)
        for scope, values in body.items():
            for name, value in values.items():
                self.settings[scope][name] = str(value).lower()
        return {"acknowledged": True}

    async def close(self) -> None:
        self.closed = True


FakeClusterFactory = Callable[..., FakeCluster]
