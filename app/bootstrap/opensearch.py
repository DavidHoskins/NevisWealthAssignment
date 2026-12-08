from typing import cast

from aiohttp import ClientSession
from opensearchpy import AIOHttpConnection, AsyncOpenSearch

from app.config import Settings

READY_STATUSES = frozenset({"yellow", "green"})


class SingleAttemptConnection(AIOHttpConnection):
    async def _create_aiohttp_session(self) -> None:
        await super()._create_aiohttp_session()
        cast(ClientSession, self.session)._retry_connection = False


def build_opensearch(settings: Settings) -> AsyncOpenSearch:
    return AsyncOpenSearch(
        hosts=[settings.opensearch_url],
        timeout=settings.opensearch_request_timeout_seconds,
        max_retries=0,
        retry_on_timeout=False,
        connection_class=SingleAttemptConnection,
    )
