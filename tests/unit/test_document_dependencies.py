import httpx
from opensearchpy import AsyncOpenSearch

from app.api.routes.documents import get_documents, get_summarizer
from app.bootstrap.context import StartupContext
from app.config import Settings
from app.repositories.documents import OpenSearchDocuments
from app.summarizer.ollama import OllamaSummarizer


async def test_the_dependencies_use_the_startup_clients(settings: Settings) -> None:
    async with (
        AsyncOpenSearch(hosts=["http://opensearch.invalid:9200"]) as opensearch,
        httpx.AsyncClient() as ollama,
    ):
        context = StartupContext(settings, opensearch, ollama)
        documents = get_documents(context)
        summarizer = get_summarizer(context)

    assert isinstance(documents, OpenSearchDocuments)
    assert documents.opensearch is opensearch
    assert isinstance(summarizer, OllamaSummarizer)
    assert summarizer.client is ollama
    assert summarizer.settings is settings
