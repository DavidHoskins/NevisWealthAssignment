from typing import Annotated
from urllib.parse import urlsplit

from pydantic import AfterValidator, Field, StringConstraints
from pydantic_settings import BaseSettings


def _require_http_url(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.port == 0:
        raise ValueError("must be an http:// or https:// URL")
    if parts.query or parts.fragment:
        raise ValueError("must not have a query or fragment")
    return value.rstrip("/")


HttpUrlText = Annotated[
    str, StringConstraints(strip_whitespace=True), AfterValidator(_require_http_url)
]
Timeout = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Settings(BaseSettings):
    opensearch_url: HttpUrlText = "http://opensearch:9200"
    opensearch_startup_timeout_seconds: Timeout = 120
    embedding_model_name: Name = "huggingface/sentence-transformers/all-MiniLM-L6-v2"
    embedding_model_version: Name = "1.0.2"
    embedding_model_deploy_timeout_seconds: Timeout = 300
    ollama_url: HttpUrlText = "http://ollama:11434"
    summary_model: Name = "qwen2.5:1.5b"
    summary_model_pull_timeout_seconds: Timeout = 900
