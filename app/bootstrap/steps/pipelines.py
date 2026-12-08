import logging
from collections.abc import Awaitable, Callable
from typing import Any

from app.bootstrap.context import StartupContext
from app.bootstrap.pipelines import INGEST_PIPELINE, SEARCH_PIPELINE, Pipeline
from app.bootstrap.runner import StartupCheckError, request

logger = logging.getLogger(__name__)


async def ensure_pipeline(
    context: StartupContext,
    pipeline: Pipeline,
    get: Callable[..., Awaitable[Any]],
    put: Callable[..., Awaitable[Any]],
) -> None:
    label = pipeline.label
    model_id = context.embedding_model_id
    if model_id is None:
        raise StartupCheckError(
            f"The {label} needs the embedding model ID, which the embedding model step sets"
        )
    found = await request(f"read the {label}", get(id=pipeline.id), missing_ok=True)
    if found is None:
        await request(
            f"create the {label}", put(id=pipeline.id, body=pipeline.definition(model_id))
        )
        logger.info("Created %s version %d with model %s", label, pipeline.version, model_id)
        return
    body = found[pipeline.id]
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
    pipeline = INGEST_PIPELINE.for_profile(context.settings.embedding_profile)
    await ensure_pipeline(context, pipeline, ingest.get_pipeline, ingest.put_pipeline)


async def ensure_search_pipeline(context: StartupContext) -> None:
    pipelines = context.opensearch.search_pipeline
    pipeline = SEARCH_PIPELINE.for_profile(context.settings.embedding_profile)
    await ensure_pipeline(context, pipeline, pipelines.get, pipelines.put)
