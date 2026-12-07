import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable, Iterator, Sequence
from dataclasses import dataclass
from typing import Any

import httpx
from opensearchpy import AsyncOpenSearch, NotFoundError, TransportError
from opensearchpy import ConnectionError as OpenSearchConnectionError

from app.bootstrap.indices import (
    APP_AUTO_CREATE_FORM,
    MAPPINGS,
    IndexMapping,
    auto_create_index_value,
)
from app.bootstrap.ollama import (
    PULL_PATH,
    PULL_SUCCESS,
    TAGS_PATH,
    describe,
    is_listed,
    listed_names,
)
from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE, Pipeline
from app.config import Settings

logger = logging.getLogger(__name__)

RETRY_DELAY_SECONDS = 0.5
MAX_RETRY_DELAY_SECONDS = 5.0
READY_STATUSES = frozenset({"yellow", "green"})
ML_NODE_SETTING = "plugins.ml_commons.only_run_on_ml_node"
AUTO_CREATE_SETTING = "action.auto_create_index"
ALREADY_EXISTS = "resource_already_exists_exception"
NO_MIGRATIONS = (
    "There are no migrations yet (design 1.2): in development, run make clean, "
    "which deletes all data."
)
MODEL_FORMAT = "TORCH_SCRIPT"
SETTLING_STATES = frozenset({"REGISTERING", "DEPLOYING"})
DEPLOYABLE_STATES = frozenset({"REGISTERED", "UNDEPLOYED"})
RUNNING_TASK_STATES = frozenset({"CREATED", "RUNNING"})
PULL_LOG_INTERVAL_SECONDS = 10.0


class StartupCheckError(RuntimeError):
    pass


class NotReady(Exception):
    pass


@dataclass
class StartupContext:
    settings: Settings
    opensearch: AsyncOpenSearch
    ollama: httpx.AsyncClient | None = None
    embedding_model_id: str | None = None


Step = Callable[[StartupContext], Awaitable[None]]


def retry_delays(first: float, maximum: float) -> Iterator[float]:
    delay = first
    while True:
        yield delay
        delay = min(delay * 2, maximum)


def is_transient(error: TransportError) -> bool:
    if isinstance(error, OpenSearchConnectionError):
        return True
    return isinstance(error.status_code, int) and error.status_code >= 500


async def poll_until[T](
    check: Callable[[], Awaitable[T]],
    *,
    subject: str,
    goal: str,
    within: float,
    level: int = logging.WARNING,
) -> T:
    delays = retry_delays(RETRY_DELAY_SECONDS, MAX_RETRY_DELAY_SECONDS)
    retry_message = subject.replace("%", "%%") + " not ready (attempt %d, %s); retrying in %.1f s"
    attempt, reason = 0, "no response"
    try:
        async with asyncio.timeout(within):
            while True:
                attempt += 1
                try:
                    return await check()
                except NotReady as error:
                    reason = str(error)
                except TransportError as error:
                    if not is_transient(error):
                        raise StartupCheckError(
                            f"OpenSearch answered with HTTP {error.status_code} while waiting "
                            f"for {subject} to {goal}: {error}"
                        ) from error
                    reason = f"{type(error).__name__}: {error}"
                delay = next(delays)
                logger.log(level, retry_message, attempt, reason, delay)
                await asyncio.sleep(delay)
    except TimeoutError as error:
        raise StartupCheckError(
            f"{subject} did not {goal} within {within} s ({attempt} attempts, last: {reason})"
        ) from error


async def request(
    action: str, call: Awaitable[Any], *, missing_ok: bool = False, exists_ok: bool = False
) -> Any:
    try:
        return await call
    except TransportError as error:
        if missing_ok and isinstance(error, NotFoundError):
            return None
        if exists_ok and error.error == ALREADY_EXISTS:
            return None
        raise StartupCheckError(
            f"OpenSearch failed to {action}: HTTP {error.status_code}: {error}"
        ) from error


async def wait_for_cluster_health(context: StartupContext) -> None:
    timeout = context.settings.opensearch_startup_timeout_seconds
    logger.info("Waiting up to %s s for OpenSearch to report yellow or green", timeout)

    async def ready_status() -> str:
        status = str((await context.opensearch.cluster.health())["status"])
        if status not in READY_STATUSES:
            raise NotReady(f"cluster status {status}")
        return status

    status = await poll_until(
        ready_status, subject="OpenSearch", goal="report yellow or green", within=timeout
    )
    logger.info("OpenSearch cluster is %s", status)


async def ensure_cluster_setting(
    context: StartupContext,
    name: str,
    expected: bool | str,
    reason: str,
    rewritable: Callable[[str], object] = lambda _: False,
) -> None:
    cluster = context.opensearch.cluster
    settings = await request(
        "read the cluster settings", cluster.get_settings(params={"flat_settings": "true"})
    )
    scope = "transient" if name in settings.get("transient", {}) else "persistent"
    value = settings.get(scope, {}).get(name)
    wanted = str(expected).lower()
    if value is None:
        await request(f"set {name}", cluster.put_settings(body={"persistent": {name: expected}}))
        logger.info("Set cluster setting %s to %s", name, wanted)
    elif str(value).lower() == wanted:
        logger.info("Cluster setting %s is already %s", name, wanted)
    elif rewritable(str(value)):
        await request(f"update {name}", cluster.put_settings(body={scope: {name: expected}}))
        logger.info("Rewrote cluster setting %s (%s) from %s to %s", name, scope, value, wanted)
    else:
        raise StartupCheckError(
            f"Cluster setting {name} is {value}; expected {wanted}: {reason}. "
            f"Set it to {wanted}, or remove it so the next start sets it, and restart."
        )


async def ensure_ml_node_setting(context: StartupContext) -> None:
    await ensure_cluster_setting(
        context, ML_NODE_SETTING, False, "this single-node cluster has no dedicated ML node"
    )


def auto_create_rewritable(value: str) -> bool:
    if not APP_AUTO_CREATE_FORM.fullmatch(value):
        return False
    expected = auto_create_index_value(MAPPINGS)
    unknown = sorted(set(value.split(",")) - set(expected.split(",")))
    if unknown:
        raise StartupCheckError(
            f"Cluster setting {AUTO_CREATE_SETTING} is {value}; it denies "
            f"{', '.join(unknown)}, which this build has no mapping for (a newer build "
            f"probably wrote it). Rewriting it to {expected} would let a write to those "
            "names create an index in place of their alias. Start a build that has those "
            f"mappings, or, if they are no longer used, set it to {expected}, or remove it "
            "so the next start sets it, and restart."
        )
    return True


async def ensure_auto_create_setting(context: StartupContext) -> None:
    await ensure_cluster_setting(
        context,
        AUTO_CREATE_SETTING,
        auto_create_index_value(MAPPINGS),
        "a write to a missing alias must fail, not create an index in its place",
        rewritable=auto_create_rewritable,
    )


async def ensure_cluster_settings(context: StartupContext) -> None:
    await ensure_ml_node_setting(context)
    await ensure_auto_create_setting(context)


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


async def ensure_pipeline(
    context: StartupContext,
    pipeline: Pipeline,
    get: Callable[..., Awaitable[Any]],
    put: Callable[..., Awaitable[Any]],
) -> None:
    label = pipeline.label
    model_id = context.embedding_model_id
    if model_id is None:
        raise StartupCheckError(f"The {label} needs the embedding model ID, which step 3 sets")
    found = await request(f"read the {label}", get(id=pipeline.name), missing_ok=True)
    if found is None:
        await request(
            f"create the {label}", put(id=pipeline.name, body=pipeline.definition(model_id))
        )
        logger.info("Created %s version %d with model %s", label, pipeline.version, model_id)
        return
    body = found[pipeline.name]
    version = body.get("version")
    if version != pipeline.version:
        raise StartupCheckError(
            f"The {label} is at {'no version' if version is None else f'version {version}'}, "
            f"expected {pipeline.version}. Delete it with DELETE {pipeline.path} and restart "
            f"to create version {pipeline.version}."
        )
    model_ids = pipeline.model_ids(body)
    if model_ids != [model_id]:
        raise StartupCheckError(
            f"The {label} uses model {', '.join(model_ids) or 'none'}, expected the deployed "
            f"embedding model {model_id} (it was registered again). Delete it with "
            f"DELETE {pipeline.path} and restart to recreate it."
        )
    logger.info("Found %s at version %d with model %s", label, pipeline.version, model_id)


async def ensure_ingest_pipeline(context: StartupContext) -> None:
    ingest = context.opensearch.ingest
    await ensure_pipeline(context, INGEST_PIPELINE, ingest.get_pipeline, ingest.put_pipeline)


async def ensure_search_pipeline(context: StartupContext) -> None:
    pipelines = context.opensearch.search_pipeline
    await ensure_pipeline(context, SEARCH_PIPELINE, pipelines.get, pipelines.put)


async def ensure_index(context: StartupContext, mapping: IndexMapping) -> None:
    indices = context.opensearch.indices
    alias, index, version = mapping.alias, mapping.index, mapping.version

    async def read() -> Any:
        return await request(f"read the alias {alias}", indices.get(index=alias), missing_ok=True)

    found = await read()
    if found is None:
        created = await request(
            f"create index {index}",
            indices.create(index=index, body=mapping.definition()),
            exists_ok=True,
        )
        if created is not None:
            logger.info(
                "Created index %s with alias %s at schema version %d", index, alias, version
            )
            return
        logger.info("Index %s already exists (another start created it); reading it again", index)
        found = await read()
        if found is None:
            raise StartupCheckError(
                f"Index {index} exists without its alias {alias}. Add the alias with "
                "POST _aliases, or in development run make clean, which deletes all data."
            )
    if list(found) != [index] or alias not in found[index]["aliases"]:
        raise StartupCheckError(
            f"{alias} resolves to {', '.join(found)}, expected the alias {alias} on {index} "
            f"alone (schema version {version}). {NO_MIGRATIONS}"
        )
    schema_version = found[index]["mappings"].get("_meta", {}).get("schema_version")
    if schema_version != version:
        at = "no schema version" if schema_version is None else f"schema version {schema_version}"
        raise StartupCheckError(f"Index {index} is at {at}, expected {version}. {NO_MIGRATIONS}")
    logger.info("Found index %s behind alias %s at schema version %d", index, alias, version)


async def ensure_indices(context: StartupContext) -> None:
    for mapping in MAPPINGS:
        await ensure_index(context, mapping)


async def ensure_summary_model(context: StartupContext) -> None:
    client = context.ollama
    if client is None:
        raise StartupCheckError("Step 7 needs the Ollama client, which the lifespan creates")
    model = context.settings.summary_model
    if is_listed(model, await ollama_models(context, client)):
        logger.info("Found summary model %s in Ollama", model)
        return
    await pull_summary_model(context, client, model)
    if not is_listed(model, await ollama_models(context, client)):
        raise StartupCheckError(
            f"Ollama reported pulling {model} but doesn't list it. Check SUMMARY_MODEL."
        )
    logger.info("Pulled summary model %s", model)


async def ollama_models(context: StartupContext, client: httpx.AsyncClient) -> set[str]:
    try:
        response = await client.get(TAGS_PATH)
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise StartupCheckError(
            f"Ollama at {context.settings.ollama_url} (OLLAMA_URL) failed to list its models: "
            f"{type(error).__name__}: {error}"
        ) from error
    return listed_names(response.json())


async def pull_summary_model(
    context: StartupContext, client: httpx.AsyncClient, model: str
) -> None:
    within = context.settings.summary_model_pull_timeout_seconds
    logger.info("Pulling summary model %s into Ollama (up to %s s)", model, within)
    last = "no response"
    try:
        async with (
            asyncio.timeout(within),
            client.stream("POST", PULL_PATH, json={"model": model}, timeout=None) as response,
        ):
            if response.is_error:
                await response.aread()
                raise StartupCheckError(
                    f"Ollama refused to pull {model}: HTTP {response.status_code}: "
                    f"{response.text}. Check SUMMARY_MODEL."
                )
            status, logged_at = None, time.monotonic()
            async for line in response.aiter_lines():
                if not line:
                    continue
                progress = json.loads(line)
                if "error" in progress:
                    raise StartupCheckError(
                        f"Ollama failed to pull {model}: {progress['error']}. Check SUMMARY_MODEL."
                    )
                last = describe(progress)
                now = time.monotonic()
                if progress.get("status") != status or now - logged_at >= PULL_LOG_INTERVAL_SECONDS:
                    logger.info("Pulling %s: %s", model, last)
                    status, logged_at = progress.get("status"), now
                if progress.get("status") == PULL_SUCCESS:
                    return
    except TimeoutError as error:
        raise StartupCheckError(
            f"Ollama did not finish pulling {model} within {within} s (last: {last})"
        ) from error
    except httpx.HTTPError as error:
        raise StartupCheckError(
            f"Ollama failed to pull {model}: {type(error).__name__}: {error} (last: {last})"
        ) from error
    raise StartupCheckError(
        f"Ollama stopped pulling {model} before it reported success (last: {last})"
    )


STEPS: tuple[Step, ...] = (
    wait_for_cluster_health,
    ensure_cluster_settings,
    ensure_embedding_model,
    ensure_ingest_pipeline,
    ensure_search_pipeline,
    ensure_indices,
    ensure_summary_model,
)


async def run_startup_check(context: StartupContext, steps: Sequence[Step]) -> None:
    for step in steps:
        await step(context)
    logger.info("Startup check passed")
