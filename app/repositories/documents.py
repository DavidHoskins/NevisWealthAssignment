import logging
from typing import Protocol

from opensearchpy import AsyncOpenSearch

from app.repositories.opensearch import hits, mapping, opensearch_errors, source_as, unexpected
from app.schemas.documents import Document, DocumentSummary
from app.search.queries import document_query

DOCUMENTS = "documents"
USES_MAX_PHRASES = 5
logger = logging.getLogger(__name__)


class Documents(Protocol):
    async def save(self, document: Document, uses: str | None) -> None: ...

    async def search(self, q: str, size: int, min_similarity: float) -> list[DocumentSummary]: ...


class OpenSearchDocuments:
    def __init__(self, opensearch: AsyncOpenSearch) -> None:
        self.opensearch = opensearch

    async def save(self, document: Document, uses: str | None) -> None:
        body = document.model_dump(mode="json")
        if uses is not None:
            body["uses"] = uses_phrases(uses)
        with opensearch_errors(write=True):
            answer = await self.opensearch.create(
                index=DOCUMENTS,
                id=document.id,
                body=body,
                params={"refresh": "wait_for"},
            )
        if mapping(answer).get("result") != "created":
            unexpected()

    async def search(self, q: str, size: int, min_similarity: float) -> list[DocumentSummary]:
        with opensearch_errors(write=False):
            answer = await self.opensearch.search(
                index=DOCUMENTS, body=document_query(q, size, min_similarity)
            )
        found = hits(answer)
        documents = [source_as(hit, DocumentSummary) for hit in found]
        logger.debug(
            "Document search",
            extra={
                "q": q,
                "count": len(documents),
                "hits": [
                    {"id": document.id, "score": hit.get("_score")}
                    for hit, document in zip(found, documents, strict=True)
                ],
            },
        )
        return documents


def uses_phrases(line: str) -> list[str]:
    phrases: dict[str, str] = {}
    for part in line.split(","):
        phrase = part.strip().removesuffix(".").strip()
        if phrase:
            phrases.setdefault(phrase.casefold(), phrase)
    return list(phrases.values())[:USES_MAX_PHRASES]
