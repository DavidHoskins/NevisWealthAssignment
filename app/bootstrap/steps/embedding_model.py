import logging
from typing import Any

from app.bootstrap.context import StartupContext
from app.bootstrap.opensearch import DEPLOYED, live_model_state
from app.bootstrap.runner import NotReady, StartupCheckError, poll_until, request
from app.config import Settings

logger = logging.getLogger(__name__)

MODEL_FORMAT = "TORCH_SCRIPT"
SETTLING_STATES = frozenset({"REGISTERING", "DEPLOYING"})
DEPLOYABLE_STATES = frozenset({"REGISTERED", "UNDEPLOYED"})
RUNNING_TASK_STATES = frozenset({"CREATED", "RUNNING"})


async def ensure_embedding_model(context: StartupContext) -> None:
    settings = context.settings
    ml = context.opensearch.plugins.ml
    name = settings.embedding_model_name
    found = await request(
        "search for the embedding model",
        ml.search_models(
            body={
                "size": 10,
                "query": {
                    "bool": {
                        "filter": [{"term": {"name.keyword": name}}],
                        "must_not": [{"exists": {"field": "chunk_number"}}],
                    }
                },
                "_source": ["name", "model_state", "model_format", "model_content_hash_value"],
            }
        ),
    )
    hits = found["hits"]["hits"]
    if len(hits) > 1:
        listed = ", ".join(
            f"{hit['_id']} ({hit['_source'].get('model_state')}, "
            f"{hit['_source'].get('model_content_hash_value')})"
            for hit in hits
        )
        raise StartupCheckError(
            f"Found {len(hits)} models named {name}: {listed}. Expected one: keep one and "
            f"remove each extra by ID with {removal_steps('<id>')}, and restart. Only as a "
            "last resort, make clean resets the stack, deleting all OpenSearch and Ollama data."
        )
    if hits:
        model_id = str(hits[0]["_id"])
        model = hits[0]["_source"]
        if model.get("model_state") in SETTLING_STATES:
            model = await wait_for_model(context, model_id)
    else:
        model_id = await register_model(context)
        model = await request(f"read embedding model {model_id}", ml.get_model(model_id=model_id))
    confirm_model(settings, model_id, model)
    state = model.get("model_state")
    if state in DEPLOYABLE_STATES:
        await deploy_model(context, model_id)
    elif state != "DEPLOYED":
        raise StartupCheckError(
            f"Embedding model {model_id} is {state}; expected DEPLOYED, REGISTERED or "
            f"UNDEPLOYED. {redeploy_steps(model_id)}"
        )
    await wait_until_loaded(context, model_id)
    context.embedding_model_id = model_id
    logger.info("Embedding model %s is deployed", model_id)


def redeploy_steps(model_id: str) -> str:
    return (
        f"Redeploy it with POST _plugins/_ml/models/{model_id}/_deploy and restart. If it "
        f"still fails, remove it with {removal_steps(model_id)}, and restart."
    )


def removal_steps(model_id: str) -> str:
    path = f"_plugins/_ml/models/{model_id}"
    return f"POST {path}/_undeploy, then DELETE {path}"


def confirm_model(settings: Settings, model_id: str, model: dict[str, Any]) -> None:
    model_format = model.get("model_format")
    content_hash = model.get("model_content_hash_value")
    expected = settings.embedding_model_content_hash
    if model_format != MODEL_FORMAT or content_hash != expected:
        raise StartupCheckError(
            f"Embedding model {model_id} is {model_format} with content hash {content_hash}, "
            f"expected {MODEL_FORMAT} with {expected} (EMBEDDING_MODEL_CONTENT_HASH for "
            f"version {settings.embedding_model_version}). Set the hash that matches "
            "EMBEDDING_MODEL_VERSION, or remove the model."
        )


async def wait_for_model(context: StartupContext, model_id: str) -> dict[str, Any]:
    async def settled() -> dict[str, Any]:
        model: dict[str, Any] = await context.opensearch.plugins.ml.get_model(model_id=model_id)
        if model.get("model_state") in SETTLING_STATES:
            raise NotReady(f"model {model.get('model_state')}")
        return model

    return await poll_until(
        settled,
        subject=f"Embedding model {model_id}",
        goal="finish registering or deploying",
        within=context.settings.embedding_model_deploy_timeout_seconds,
        level=logging.INFO,
    )


async def wait_until_loaded(context: StartupContext, model_id: str) -> None:
    async def loaded() -> None:
        state = await live_model_state(context.opensearch, model_id)
        if state != DEPLOYED:
            raise NotReady(f"model {state}")

    try:
        await poll_until(
            loaded,
            subject=f"Embedding model {model_id}",
            goal="load on a node",
            within=context.settings.embedding_model_deploy_timeout_seconds,
            level=logging.INFO,
        )
    except StartupCheckError as error:
        raise StartupCheckError(f"{error}. {redeploy_steps(model_id)}") from error


async def wait_for_task(context: StartupContext, task_id: str) -> dict[str, Any]:
    async def completed() -> dict[str, Any]:
        task: dict[str, Any] = await context.opensearch.plugins.ml.get_task(task_id=task_id)
        state = task.get("state")
        if state == "COMPLETED":
            return task
        if state in RUNNING_TASK_STATES:
            raise NotReady(f"task {state}")
        raise StartupCheckError(
            f"ML Commons {task.get('task_type')} task {task_id} for "
            f"{context.settings.embedding_model_name} ended {state}: {task.get('error')}"
        )

    return await poll_until(
        completed,
        subject=f"ML Commons task {task_id}",
        goal="complete",
        within=context.settings.embedding_model_deploy_timeout_seconds,
        level=logging.INFO,
    )


async def register_model(context: StartupContext) -> str:
    settings = context.settings
    logger.info(
        "Registering embedding model %s version %s",
        settings.embedding_model_name,
        settings.embedding_model_version,
    )
    response = await request(
        "register the embedding model",
        context.opensearch.plugins.ml.register_model(
            body={
                "name": settings.embedding_model_name,
                "version": settings.embedding_model_version,
                "model_format": MODEL_FORMAT,
            }
        ),
    )
    task = await wait_for_task(context, str(response["task_id"]))
    return str(task["model_id"])


async def deploy_model(context: StartupContext, model_id: str) -> None:
    logger.info("Deploying embedding model %s", model_id)
    response = await request(
        f"deploy embedding model {model_id}",
        context.opensearch.plugins.ml.deploy_model(model_id=model_id),
    )
    await wait_for_task(context, str(response["task_id"]))
    state = (await wait_for_model(context, model_id)).get("model_state")
    if state != "DEPLOYED":
        raise StartupCheckError(
            f"Embedding model {model_id} is {state} after its deploy task completed; "
            f"expected DEPLOYED. {redeploy_steps(model_id)}"
        )
