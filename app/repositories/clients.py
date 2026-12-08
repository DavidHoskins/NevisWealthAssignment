from typing import Protocol

from opensearchpy import AsyncOpenSearch, NotFoundError

from app.repositories.opensearch import (
    is_missing_document,
    mapping,
    opensearch_errors,
    unexpected,
)
from app.schemas.clients import Client

CLIENTS = "clients"


class Clients(Protocol):
    async def save(self, client: Client) -> None: ...

    async def exists(self, client_id: str) -> bool: ...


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
