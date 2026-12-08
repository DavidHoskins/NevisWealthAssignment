import logging
import time
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.repositories.clients import Clients
from app.repositories.documents import Documents
from app.schemas.documents import Document, DocumentCreate
from app.services.errors import NotFound, WriteOutcomeUnknown
from app.summarizer.protocol import Summarizer

CLIENT_NOT_FOUND = "Client not found"
logger = logging.getLogger(__name__)


def is_canonical_uuid(value: str) -> bool:
    try:
        return str(UUID(value)) == value
    except ValueError:
        return False


def seconds_since(start: float) -> float:
    return round(time.perf_counter() - start, 3)


async def create_document(
    client_id: str,
    data: DocumentCreate,
    clients: Clients,
    summarizer: Summarizer,
    documents: Documents,
    uses_expansion: bool = True,
) -> Document:
    if not is_canonical_uuid(client_id) or not await clients.exists(client_id):
        raise NotFound(CLIENT_NOT_FOUND)
    start = time.perf_counter()
    summary = await summarizer.summarise(data.title, data.content)
    summary_seconds = seconds_since(start)
    uses: str | None = None
    uses_seconds: float | None = None
    if uses_expansion:
        start = time.perf_counter()
        uses = await summarizer.describe_uses(data.title, data.content)
        uses_seconds = seconds_since(start)
    document = Document(
        id=str(uuid4()),
        client_id=client_id,
        title=data.title,
        content=data.content,
        created_at=datetime.now(UTC),
        summary=summary,
    )
    context = {"client_id": client_id, "document_id": document.id}
    start = time.perf_counter()
    try:
        await documents.save(document, uses)
    except WriteOutcomeUnknown:
        logger.error("Document save outcome unknown; it may be stored", extra={"context": context})
        raise
    except Exception:
        logger.error("Document not saved", extra={"context": context})
        raise
    logger.info(
        "Document created",
        extra={
            "context": context,
            "summary_seconds": summary_seconds,
            "uses_seconds": uses_seconds,
            "save_seconds": seconds_since(start),
        },
    )
    return document
