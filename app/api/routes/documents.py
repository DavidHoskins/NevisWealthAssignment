from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import get_clients, get_startup
from app.api.errors import Problem
from app.bootstrap.context import StartupContext
from app.config import Settings
from app.repositories.clients import Clients
from app.repositories.documents import Documents, OpenSearchDocuments
from app.schemas.documents import Document, DocumentCreate, document_create_model
from app.services.documents import create_document
from app.summarizer.ollama import OllamaSummarizer
from app.summarizer.protocol import Summarizer


def get_documents(startup: Annotated[StartupContext, Depends(get_startup)]) -> Documents:
    return OpenSearchDocuments(startup.opensearch)


def get_summarizer(startup: Annotated[StartupContext, Depends(get_startup)]) -> Summarizer:
    return OllamaSummarizer(startup.ollama, startup.settings)


def build_router(settings: Settings) -> APIRouter:
    async def post_document(
        client_id: str,
        data: DocumentCreate,
        clients: Annotated[Clients, Depends(get_clients)],
        summarizer: Annotated[Summarizer, Depends(get_summarizer)],
        documents: Annotated[Documents, Depends(get_documents)],
    ) -> Document:
        return await create_document(
            client_id, data, clients, summarizer, documents, settings.document_uses_expansion
        )

    post_document.__annotations__["data"] = document_create_model(
        settings.document_content_max_chars
    )
    router = APIRouter(tags=["documents"])
    router.add_api_route(
        "/clients/{client_id}/documents",
        post_document,
        methods=["POST"],
        status_code=201,
        response_model=Document,
        responses={
            404: {"model": Problem, "description": "The client doesn't exist"},
            502: {"model": Problem, "description": "The summary failed"},
            503: {"model": Problem, "description": "A dependency is unavailable"},
            504: {"model": Problem, "description": "The summary timed out"},
        },
    )
    return router
