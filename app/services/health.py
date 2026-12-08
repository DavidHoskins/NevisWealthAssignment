import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Literal

from app.bootstrap.checks import READY_STATUSES, NotReady, StartupContext
from app.bootstrap.ollama import TAGS_PATH, is_listed, listed_names

DependencyStatus = Literal["up", "down"]
Check = Callable[[StartupContext], Awaitable[None]]
logger = logging.getLogger(__name__)


async def check_opensearch(context: StartupContext) -> None:
    if context.embedding_model_id is None:
        raise NotReady("no embedding model ID")
    status = (await context.opensearch.cluster.health())["status"]
    if status not in READY_STATUSES:
        raise NotReady(f"cluster status {status}")
    model = await context.opensearch.plugins.ml.get_model(model_id=context.embedding_model_id)
    if model.get("model_state") != "DEPLOYED":
        raise NotReady(f"embedding model {model.get('model_state')}")


async def check_ollama(context: StartupContext) -> None:
    if context.ollama is None:
        raise NotReady("no Ollama client")
    response = await context.ollama.get(TAGS_PATH)
    response.raise_for_status()
    model = context.settings.summary_model
    if not is_listed(model, listed_names(response.json())):
        raise NotReady(f"summary model {model} not listed")


CHECKS: dict[str, Check] = {"opensearch": check_opensearch, "ollama": check_ollama}


async def dependency_status(name: str, check: Check, context: StartupContext) -> DependencyStatus:
    timeout = context.settings.health_check_timeout_seconds
    try:
        async with asyncio.timeout(timeout):
            await check(context)
        return "up"
    except TimeoutError:
        reason = f"no answer within {timeout} s"
    except Exception as error:
        reason = f"{type(error).__name__}: {error}"
    logger.warning("Dependency down", extra={"dependency": name, "reason": reason})
    return "down"


async def check_dependencies(context: StartupContext) -> dict[str, DependencyStatus]:
    statuses = await asyncio.gather(
        *(dependency_status(name, check, context) for name, check in CHECKS.items())
    )
    return dict(zip(CHECKS, statuses, strict=True))
