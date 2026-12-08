import logging
from typing import Any

from app.bootstrap.context import StartupContext
from app.bootstrap.runner import NotReady, StartupCheckError, poll_until, request
from app.bootstrap.steps.remote_embedding_model import (
    check_prediction,
    connector_differences,
    embeddings_url,
    register_body,
    remote_model_name,
)
from app.config import Settings

logger = logging.getLogger(__name__)

MODEL_FORMAT = "TORCH_SCRIPT"
REMOTE_ALGORITHM = "REMOTE"
SETTLING_STATES = frozenset({"REGISTERING", "DEPLOYING"})
DEPLOYABLE_STATES = frozenset({"REGISTERED", "UNDEPLOYED"})
RUNNING_TASK_STATES = frozenset({"CREATED", "RUNNING"})


async def ensure_embedding_model(context: StartupContext) -> None:
    settings = context.settings
    ml = context.opensearch.plugins.ml
    remote = settings.embedding_profile.remote
    name = remote_model_name(settings) if remote else settings.embedding_model_name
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
                "_source": [
                    "name",
                    "model_state",
                    "model_format",
                    "model_content_hash_value",
                    "algorithm",
                    "connector",
                ],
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
        model_id = await register_model(context, name)
        model = await request(f"read embedding model {model_id}", ml.get_model(model_id=model_id))
    if remote:
        confirm_remote_model(settings, model_id, model)
    else:
        confirm_model(settings, model_id, model)
    state = model.get("model_state")
    if state in DEPLOYABLE_STATES:
        await deploy_model(context, model_id, name)
    elif state != "DEPLOYED":
        raise StartupCheckError(
            f"Embedding model {model_id} is {state}; expected DEPLOYED, REGISTERED or "
            f"UNDEPLOYED. {redeploy_steps(model_id)}"
        )
    if remote:
        await check_prediction(context, model_id)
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


def confirm_remote_model(settings: Settings, model_id: str, model: dict[str, Any]) -> None:
    name = remote_model_name(settings)
    remove = f"Remove it with {removal_steps(model_id)}, and restart to register it again."
    algorithm = model.get("algorithm")
    if algorithm != REMOTE_ALGORITHM:
        raise StartupCheckError(
            f"Embedding model {model_id} ({name}) is a {algorithm} model, expected "
            f"{REMOTE_ALGORITHM} (a connector to Ollama). {remove}"
        )
    differences = connector_differences(settings, model)
    if differences:
        raise StartupCheckError(
            f"Embedding model {model_id} ({name}) has a connector that differs from this "
            f"build's: {'; '.join(differences)}. {remove}"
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


async def wait_for_task(context: StartupContext, task_id: str, name: str) -> dict[str, Any]:
    async def completed() -> dict[str, Any]:
        task: dict[str, Any] = await context.opensearch.plugins.ml.get_task(task_id=task_id)
        state = task.get("state")
        if state == "COMPLETED":
            return task
        if state in RUNNING_TASK_STATES:
            raise NotReady(f"task {state}")
        raise StartupCheckError(
            f"ML Commons {task.get('task_type')} task {task_id} for {name} ended {state}: "
            f"{task.get('error')}"
        )

    return await poll_until(
        completed,
        subject=f"ML Commons task {task_id}",
        goal="complete",
        within=context.settings.embedding_model_deploy_timeout_seconds,
        level=logging.INFO,
    )


async def register_model(context: StartupContext, name: str) -> str:
    settings = context.settings
    if settings.embedding_profile.remote:
        logger.info("Registering embedding model %s (remote, %s)", name, embeddings_url(settings))
        body = register_body(settings)
    else:
        logger.info(
            "Registering embedding model %s version %s", name, settings.embedding_model_version
        )
        body = {
            "name": name,
            "version": settings.embedding_model_version,
            "model_format": MODEL_FORMAT,
        }
    response = await request(
        "register the embedding model", context.opensearch.plugins.ml.register_model(body=body)
    )
    task = await wait_for_task(context, str(response["task_id"]), name)
    return str(task["model_id"])


async def deploy_model(context: StartupContext, model_id: str, name: str) -> None:
    logger.info("Deploying embedding model %s", model_id)
    response = await request(
        f"deploy embedding model {model_id}",
        context.opensearch.plugins.ml.deploy_model(model_id=model_id),
    )
    await wait_for_task(context, str(response["task_id"]), name)
    state = (await wait_for_model(context, model_id)).get("model_state")
    if state != "DEPLOYED":
        raise StartupCheckError(
            f"Embedding model {model_id} is {state} after its deploy task completed; "
            f"expected DEPLOYED. {redeploy_steps(model_id)}"
        )
