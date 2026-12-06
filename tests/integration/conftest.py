import os

import pytest


@pytest.fixture
def opensearch_url() -> str:
    return os.environ["OPENSEARCH_URL"]


@pytest.fixture
def ollama_url() -> str:
    return os.environ["OLLAMA_URL"]
