import logging
from typing import Protocol

from opensearchpy import AsyncOpenSearch, NotFoundError

from app.repositories.opensearch import (
    hits,
    is_missing_document,
    mapping,
    opensearch_errors,
    source_as,
    unexpected,
)
from app.schemas.clients import Client
from app.search.queries import client_query

CLIENTS = "clients"
logger = logging.getLogger(__name__)


class Clients(Protocol):
    async def save(self, client: Client) -> None: ...

    async def exists(self, client_id: str) -> bool: ...

    async def search(self, q: str, size: int) -> list[Client]: ...


class OpenSearchClients:
    def __init__(self, client: AsyncOpenSearch) -> None:
        self.client = client

    async def save(self, client: Client) -> None:
        with opensearch_errors(write=True):
            answer = await self.client.create(
                index=CLIENTS,
                id=client.id,
                body=client.model_dump(),
                params={"refresh": "wait_for"},
            )
        if mapping(answer).get("result") != "created":
            unexpected()

    async def exists(self, client_id: str) -> bool:
        with opensearch_errors(write=False):
            try:
                found = await self.client.get(
                    index=CLIENTS, id=client_id, params={"_source": "false"}
                )
            except NotFoundError as error:
                if is_missing_document(error):
                    return False
                raise
        if mapping(found).get("found") is not True:
            unexpected()
        return True

    async def search(self, q: str, size: int) -> list[Client]:
        with opensearch_errors(write=False):
            answer = await self.client.search(index=CLIENTS, body=client_query(q, size))
        found = hits(answer)
        clients = [source_as(hit, Client) for hit in found]
        logger.debug(
            "Client search",
            extra={
                "q": q,
                "count": len(clients),
                "hits": [
                    {
                        "id": client.id,
                        "score": hit.get("_score"),
                        "matched_queries": hit.get("matched_queries", []),
                    }
                    for hit, client in zip(found, clients, strict=True)
                ],
            },
        )
        return clients
