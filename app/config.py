import re
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import AfterValidator, BeforeValidator, Field, StringConstraints
from pydantic_settings import BaseSettings


def _require_http_url(value: str) -> str:
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.port == 0:
        raise ValueError("must be an http:// or https:// URL")
    if parts.query or parts.fragment:
        raise ValueError("must not have a query or fragment")
    return value.rstrip("/")


def _require_sha256(value: str) -> str:
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("must be a SHA-256 hash: 64 hexadecimal characters")
    return value


HttpUrlText = Annotated[
    str, StringConstraints(strip_whitespace=True), AfterValidator(_require_http_url)
]
Timeout = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Sha256 = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True), AfterValidator(_require_sha256)
]

LogLevel = Annotated[
    Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
    BeforeValidator(lambda value: value.strip().upper() if isinstance(value, str) else value),
]


class Settings(BaseSettings):
    opensearch_url: HttpUrlText = "http://opensearch:9200"
    opensearch_startup_timeout_seconds: Timeout = 120
    embedding_model_name: Name = "huggingface/sentence-transformers/all-MiniLM-L6-v2"
    embedding_model_version: Name = "1.0.2"
    embedding_model_content_hash: Sha256 = (
        "25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"
    )
    embedding_model_deploy_timeout_seconds: Timeout = 300
    ollama_url: HttpUrlText = "http://ollama:11434"
    summary_model: Name = "qwen2.5:1.5b"
    summary_model_pull_timeout_seconds: Timeout = 900
    log_level: LogLevel = "INFO"
