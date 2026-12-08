import asyncio
import json
import logging
import time

import httpx

from app.bootstrap.context import StartupContext
from app.bootstrap.ollama import (
    PULL_PATH,
    PULL_SUCCESS,
    TAGS_PATH,
    describe,
    is_listed,
    listed_names,
)
from app.bootstrap.runner import StartupCheckError

logger = logging.getLogger(__name__)

PULL_LOG_INTERVAL_SECONDS = 10.0


async def ensure_summary_model(context: StartupContext) -> None:
    settings = context.settings
    await ensure_ollama_model(
        context,
        settings.summary_model,
        role="summary model",
        setting="SUMMARY_MODEL",
        within=settings.summary_model_pull_timeout_seconds,
    )


async def ensure_ollama_model(
    context: StartupContext, model: str, *, role: str, setting: str, within: float
) -> None:
    client = context.ollama
    if is_listed(model, await ollama_models(context, client)):
        logger.info("Found %s %s in Ollama", role, model)
        return
    await pull_model(client, model, role=role, setting=setting, within=within)
    if not is_listed(model, await ollama_models(context, client)):
        raise StartupCheckError(
            f"Ollama reported pulling {model} but doesn't list it. Check {setting}."
        )
    logger.info("Pulled %s %s", role, model)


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


async def pull_model(
    client: httpx.AsyncClient, model: str, *, role: str, setting: str, within: float
) -> None:
    logger.info("Pulling %s %s into Ollama (up to %s s)", role, model, within)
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
                    f"{response.text}. Check {setting}."
                )
            status, logged_at = None, time.monotonic()
            async for line in response.aiter_lines():
                if not line:
                    continue
                progress = json.loads(line)
                if "error" in progress:
                    raise StartupCheckError(
                        f"Ollama failed to pull {model}: {progress['error']}. Check {setting}."
                    )
                last = describe(progress)
                current, now = progress.get("status"), time.monotonic()
                if current != status or now - logged_at >= PULL_LOG_INTERVAL_SECONDS:
                    logger.info("Pulling %s: %s", model, last)
                    status, logged_at = current, now
                if current == PULL_SUCCESS:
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
