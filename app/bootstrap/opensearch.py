from typing import cast

from aiohttp import ClientSession
from opensearchpy import AIOHttpConnection, AsyncOpenSearch

from app.config import Settings

READY_STATUSES = frozenset({"yellow", "green"})
DEPLOYED = "DEPLOYED"


async def live_model_state(opensearch: AsyncOpenSearch, model_id: str) -> str:
    profile = await opensearch.plugins.ml.get_profile_models(model_id=model_id)
    states = {
        str(state)
        for node in profile.get("nodes", {}).values()
        if (state := node.get("models", {}).get(model_id, {}).get("model_state"))
    }
    if DEPLOYED in states:
        return DEPLOYED
    return ", ".join(sorted(states)) or "not loaded on any node"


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
