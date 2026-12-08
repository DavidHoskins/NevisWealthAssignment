import asyncio

from app.config import Settings
from app.repositories.clients import Clients
from app.repositories.documents import Documents
from app.schemas.search import ClientResult, DocumentResult, SearchResult
from app.search.rrf import merge


async def search(
    q: str, clients: Clients, documents: Documents, settings: Settings
) -> list[SearchResult]:
    found_clients = asyncio.create_task(clients.search(q, settings.search_max_clients))
    found_documents = asyncio.create_task(
        documents.search(q, settings.search_max_documents, settings.search_document_min_similarity)
    )
    try:
        client_hits, document_hits = await asyncio.gather(found_clients, found_documents)
    finally:
        found_clients.cancel()
        found_documents.cancel()
    return merge(
        [ClientResult(client=client) for client in client_hits],
        [DocumentResult(document=document) for document in document_hits],
        settings.search_rrf_k,
        settings.search_max_results,
    )
