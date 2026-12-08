from dataclasses import dataclass

import httpx
from opensearchpy import AsyncOpenSearch

from app.config import Settings


@dataclass
class StartupContext:
    settings: Settings
    opensearch: AsyncOpenSearch
    ollama: httpx.AsyncClient
    embedding_model_id: str | None = None
