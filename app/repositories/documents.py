from typing import Protocol

from opensearchpy import AsyncOpenSearch, ConnectionTimeout, TransportError

from app.schemas.documents import Document
from app.services.errors import DependencyUnavailable

DOCUMENTS = "documents"
OPENSEARCH = "opensearch"
ERROR_TYPE_MAX_CHARS = 100


class Documents(Protocol):
    async def save(self, document: Document) -> None: ...


class OpenSearchDocuments:
    def __init__(self, opensearch: AsyncOpenSearch) -> None:
        self.opensearch = opensearch

    async def save(self, document: Document) -> None:
        try:
            await self.opensearch.create(
                index=DOCUMENTS,
                id=document.id,
                body=document.model_dump(mode="json"),
                params={"refresh": "wait_for"},
            )
        except ConnectionTimeout as error:
            raise DependencyUnavailable(
                OPENSEARCH, "The document save timed out; it may still be stored", fields(error)
            ) from error
        except TransportError as error:
            raise DependencyUnavailable(
                OPENSEARCH, "The document save failed", fields(error)
            ) from error


def fields(error: TransportError) -> dict[str, object]:
    return {"status_code": error.status_code, "opensearch_error": type_of(error)}


def type_of(error: TransportError) -> str | None:
    found: object = error.error
    return found[:ERROR_TYPE_MAX_CHARS] if isinstance(found, str) else None
