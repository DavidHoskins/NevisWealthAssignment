import hmac
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import APIKeyHeader

from app.bootstrap.context import StartupContext
from app.config import Settings
from app.repositories.clients import Clients, OpenSearchClients
from app.repositories.documents import Documents, OpenSearchDocuments
from app.repositories.emails import EmailReservations, OpenSearchEmailReservations
from app.summarizer.ollama import OllamaSummarizer
from app.summarizer.protocol import Summarizer

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", scheme_name="ApiKey", auto_error=False)


def get_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_startup(request: Request) -> StartupContext:
    context: StartupContext = request.app.state.startup
    return context


def get_email_reservations(
    startup: Annotated[StartupContext, Depends(get_startup)],
) -> EmailReservations:
    return OpenSearchEmailReservations(startup.opensearch)


def get_clients(startup: Annotated[StartupContext, Depends(get_startup)]) -> Clients:
    return OpenSearchClients(startup.opensearch)


def get_documents(startup: Annotated[StartupContext, Depends(get_startup)]) -> Documents:
    return OpenSearchDocuments(startup.opensearch)


def get_summarizer(startup: Annotated[StartupContext, Depends(get_startup)]) -> Summarizer:
    return OllamaSummarizer(startup.ollama, startup.settings)


async def require_api_key(
    api_key: Annotated[str | None, Security(API_KEY_HEADER)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    given = (api_key or "").encode("latin-1")
    matches = [
        hmac.compare_digest(given, key.get_secret_value().encode()) for key in settings.api_keys
    ]
    if not any(matches):
        raise HTTPException(
            401, "Missing or invalid API key", headers={"WWW-Authenticate": "ApiKey"}
        )
