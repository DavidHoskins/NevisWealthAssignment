import logging
from typing import Any

from app.bootstrap.context import StartupContext
from app.bootstrap.ollama import EMBEDDINGS_PATH
from app.bootstrap.runner import StartupCheckError, request
from app.bootstrap.steps.summary_model import ensure_ollama_model
from app.config import Settings

logger = logging.getLogger(__name__)

CHECK_TEXT = "Nevis embedding model startup check"
REQUEST_BODY = '{ "model": "${parameters.model}", "input": ${parameters.input} }'
PRE_PROCESS = "connector.pre_process.openai.embedding"
POST_PROCESS = "connector.post_process.openai.embedding"
READ_TIMEOUT_SECONDS = 60
CONNECTION_TIMEOUT_SECONDS = 10
ACTION_PARTS = {
    "method": "method",
    "url": "url",
    "request body": "request_body",
    "pre-process": "pre_process_function",
    "post-process": "post_process_function",
}


async def ensure_embedding_ollama_model(context: StartupContext) -> None:
    settings = context.settings
    if not settings.embedding_profile.remote:
        return
    await ensure_ollama_model(
        context,
        settings.embedding_ollama_model,
        role="embedding model",
        setting="EMBEDDING_OLLAMA_MODEL",
        within=settings.embedding_model_pull_timeout_seconds,
    )


def remote_model_name(settings: Settings) -> str:
    return f"ollama/{settings.embedding_ollama_model}"


def embeddings_url(settings: Settings) -> str:
    return f"{settings.ollama_url}{EMBEDDINGS_PATH}"


def description(settings: Settings) -> str:
    return f"{settings.embedding_ollama_model} embeddings from Ollama"


def connector(settings: Settings) -> dict[str, Any]:
    return {
        "name": f"{remote_model_name(settings)} connector",
        "description": description(settings),
        "version": 1,
        "protocol": "http",
        "parameters": {"model": settings.embedding_ollama_model},
        "client_config": {
            "read_timeout": READ_TIMEOUT_SECONDS,
            "connection_timeout": CONNECTION_TIMEOUT_SECONDS,
        },
        "actions": [
            {
                "action_type": "predict",
                "method": "POST",
                "url": embeddings_url(settings),
                "headers": {"content-type": "application/json"},
                "request_body": REQUEST_BODY,
                "pre_process_function": PRE_PROCESS,
                "post_process_function": POST_PROCESS,
            }
        ],
    }


def register_body(settings: Settings) -> dict[str, Any]:
    return {
        "name": remote_model_name(settings),
        "function_name": "remote",
        "description": description(settings),
        "connector": connector(settings),
    }


def connector_differences(settings: Settings, model: dict[str, Any]) -> list[str]:
    expected = connector(settings)
    found = model.get("connector") or {}
    differences = []
    if found.get("parameters") != expected["parameters"]:
        differences.append(
            f"parameters are {found.get('parameters')}, expected {expected['parameters']}"
        )
    actions = found.get("actions") or []
    if len(actions) != 1 or str(actions[0].get("action_type")).lower() != "predict":
        return [*differences, f"actions are {actions}, expected one predict action"]
    [wanted] = expected["actions"]
    for part, key in ACTION_PARTS.items():
        if actions[0].get(key) != wanted[key]:
            differences.append(f"{part} is {actions[0].get(key)}, expected {wanted[key]}")
    return differences


async def check_prediction(context: StartupContext, model_id: str) -> None:
    dimension = context.settings.embedding_profile.dimension
    response = await request(
        f"embed a test text with embedding model {model_id}",
        context.opensearch.plugins.ml.predict(
            algorithm_name="text_embedding",
            model_id=model_id,
            body={
                "text_docs": [CHECK_TEXT],
                "return_number": True,
                "target_response": ["sentence_embedding"],
            },
        ),
    )
    found = [
        len(output.get("data") or [])
        for result in response.get("inference_results", [])
        for output in result.get("output", [])
    ]
    if found != [dimension]:
        raise StartupCheckError(
            f"Embedding model {model_id} returned {described(found)} for a test text, expected "
            f"one {dimension}-dimension vector. Check that EMBEDDING_OLLAMA_MODEL is an "
            f"embedding model with {dimension} dimensions."
        )
    logger.info("Embedding model %s answered with a %d-dimension vector", model_id, dimension)


def described(dimensions: list[int]) -> str:
    if not dimensions:
        return "no vector"
    if len(dimensions) == 1:
        return f"a {dimensions[0]}-dimension vector"
    return f"{len(dimensions)} vectors"
