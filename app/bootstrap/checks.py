import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterator, Sequence
from dataclasses import dataclass

from opensearchpy import AsyncOpenSearch, TransportError
from opensearchpy import ConnectionError as OpenSearchConnectionError

from app.config import Settings

logger = logging.getLogger(__name__)

RETRY_DELAY_SECONDS = 0.5
MAX_RETRY_DELAY_SECONDS = 5.0
READY_STATUSES = frozenset({"yellow", "green"})


class StartupCheckError(RuntimeError):
    pass


@dataclass
class StartupContext:
    settings: Settings
    opensearch: AsyncOpenSearch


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


async def wait_for_cluster_health(context: StartupContext) -> None:
    timeout = context.settings.opensearch_startup_timeout_seconds
    logger.info("Waiting up to %s s for OpenSearch to report yellow or green", timeout)
    delays = retry_delays(RETRY_DELAY_SECONDS, MAX_RETRY_DELAY_SECONDS)
    attempt, reason = 0, "no response"
    try:
        async with asyncio.timeout(timeout):
            while True:
                attempt += 1
                try:
                    status = (await context.opensearch.cluster.health())["status"]
                except TransportError as error:
                    if not is_transient(error):
                        raise StartupCheckError(
                            f"OpenSearch answered the cluster health request "
                            f"with HTTP {error.status_code}: {error}"
                        ) from error
                    reason = f"{type(error).__name__}: {error}"
                else:
                    if status in READY_STATUSES:
                        logger.info("OpenSearch cluster is %s (attempt %d)", status, attempt)
                        return
                    reason = f"cluster status {status}"
                delay = next(delays)
                logger.warning(
                    "OpenSearch not ready (attempt %d, %s); retrying in %.1f s",
                    attempt,
                    reason,
                    delay,
                )
                await asyncio.sleep(delay)
    except TimeoutError as error:
        raise StartupCheckError(
            f"OpenSearch did not report yellow or green within {timeout} s "
            f"({attempt} attempts, last: {reason})"
        ) from error


STEPS: tuple[Step, ...] = (wait_for_cluster_health,)


async def run_startup_check(context: StartupContext, steps: Sequence[Step]) -> None:
    for step in steps:
        await step(context)
    logger.info("Startup check passed")
