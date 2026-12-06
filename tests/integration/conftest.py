import pytest

from app.config import Settings


@pytest.fixture
def opensearch_url() -> str:
    return Settings().opensearch_url


@pytest.fixture
def ollama_url() -> str:
    return Settings().ollama_url
