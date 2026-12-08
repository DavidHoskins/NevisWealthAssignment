from opensearchpy import AsyncOpenSearch

from app.config import Settings

READY_STATUSES = frozenset({"yellow", "green"})


def build_opensearch(settings: Settings) -> AsyncOpenSearch:
    return AsyncOpenSearch(
        hosts=[settings.opensearch_url],
        timeout=settings.opensearch_request_timeout_seconds,
        max_retries=0,
        retry_on_timeout=False,
    )
