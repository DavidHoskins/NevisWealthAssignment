import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterator, Sequence
from typing import Any

from opensearchpy import ConnectionError as OpenSearchConnectionError
from opensearchpy import NotFoundError, TransportError

from app.bootstrap.context import StartupContext

logger = logging.getLogger(__name__)

RETRY_DELAY_SECONDS = 0.5
MAX_RETRY_DELAY_SECONDS = 5.0
ALREADY_EXISTS = "resource_already_exists_exception"


class StartupCheckError(RuntimeError):
    pass


class NotReady(Exception):
    pass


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
                    reason = str(error)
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


async def run_startup_check(context: StartupContext, steps: Sequence[Step]) -> None:
    for step in steps:
        await step(context)
    logger.info("Startup check passed")
