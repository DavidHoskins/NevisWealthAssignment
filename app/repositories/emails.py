from typing import Protocol

from opensearchpy import AsyncOpenSearch, ConflictError, NotFoundError

from app.repositories.opensearch import (
    is_missing_document,
    mapping,
    opensearch_errors,
    unexpected,
)

CLIENT_EMAILS = "client-emails"


class EmailTaken(Exception):
    pass


class EmailReservations(Protocol):
    async def reserve(self, key: str, client_id: str) -> None: ...

    async def release(self, key: str, client_id: str) -> None: ...


class OpenSearchEmailReservations:
    def __init__(self, client: AsyncOpenSearch) -> None:
        self.client = client

    async def reserve(self, key: str, client_id: str) -> None:
        with opensearch_errors(write=True):
            try:
                answer = await self.client.create(
                    index=CLIENT_EMAILS, id=key, body={"client_id": client_id}
                )
            except ConflictError as error:
                raise EmailTaken from error
        if mapping(answer).get("result") != "created":
            unexpected()

    async def release(self, key: str, client_id: str) -> None:
        with opensearch_errors(write=False):
            try:
                found = await self.client.get(index=CLIENT_EMAILS, id=key)
            except NotFoundError as error:
                if is_missing_document(error):
                    return
                raise
        found = mapping(found)
        seq_no, term = found.get("_seq_no"), found.get("_primary_term")
        owner = mapping(found.get("_source")).get("client_id")
        if not isinstance(seq_no, int) or not isinstance(term, int) or not isinstance(owner, str):
            unexpected()
        if owner != client_id:
            return
        with opensearch_errors(write=True):
            try:
                await self.client.delete(
                    index=CLIENT_EMAILS,
                    id=key,
                    params={"if_seq_no": seq_no, "if_primary_term": term},
                )
            except ConflictError:
                return
            except NotFoundError as error:
                if not is_missing_document(error):
                    raise
