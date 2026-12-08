import re
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import (
    AfterValidator,
    BeforeValidator,
    Field,
    PositiveInt,
    SecretStr,
    StringConstraints,
    ValidationInfo,
    field_validator,
)
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.bootstrap.embedding import PROFILES, EmbeddingModel, EmbeddingProfile
from app.bootstrap.indices import MAPPINGS
from app.logging.redaction import STRATEGIES, Strategy, field_key
from app.schemas.documents import TITLE_MAX_CHARS

API_KEY = re.compile(r"[!-~]+")
COMPACT_BODY_FRAME = len('{"title":"","content":""}')
ESCAPED_CHAR_BYTES = 12


def documents_token_limit() -> int:
    mapping = next(mapping for mapping in MAPPINGS if mapping.alias == "documents")
    return int(mapping.template()["settings"]["index"]["analyze"]["max_token_count"])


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


def _redact_fields(value: str) -> dict[str, Strategy]:
    fields: dict[str, Strategy] = {}
    for entry in value.split(","):
        name, colon, strategy = entry.partition(":")
        key = field_key(name)
        strategy = strategy.strip().lower() if colon else "redact"
        if not key:
            raise ValueError("every entry needs a name")
        if strategy not in STRATEGIES:
            raise ValueError("a strategy must be mask, redact or hash")
        if key in fields:
            raise ValueError("each name may appear once")
        fields[key] = strategy
    return fields


def _parse_redact_fields(value: object) -> object:
    return _redact_fields(value) if isinstance(value, str) else value


def _parse_api_keys(value: object) -> object:
    return tuple(key.strip() for key in value.split(",")) if isinstance(value, str) else value


def _check_api_keys(keys: tuple[SecretStr, ...]) -> tuple[SecretStr, ...]:
    if not keys or not all(API_KEY.fullmatch(key.get_secret_value()) for key in keys):
        raise ValueError("must be one or more comma-separated keys of visible ASCII characters")
    return keys


def _blank_as_none(value: object) -> object:
    return None if isinstance(value, str) and not value.strip() else value


HttpUrlText = Annotated[
    str, StringConstraints(strip_whitespace=True), AfterValidator(_require_http_url)
]
Timeout = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Temperature = Annotated[float, Field(ge=0, le=2, allow_inf_nan=False)]
Similarity = Annotated[float, Field(ge=-1, le=1, allow_inf_nan=False)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Sha256 = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True), AfterValidator(_require_sha256)
]

EmbeddingModelName = Annotated[
    EmbeddingModel,
    BeforeValidator(lambda value: value.strip().lower() if isinstance(value, str) else value),
]

LogLevel = Annotated[
    Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
    BeforeValidator(lambda value: value.strip().upper() if isinstance(value, str) else value),
]


ApiKeys = Annotated[
    tuple[SecretStr, ...],
    NoDecode,
    BeforeValidator(_parse_api_keys),
    AfterValidator(_check_api_keys),
]
RedactFields = Annotated[dict[str, Strategy], NoDecode, BeforeValidator(_parse_redact_fields)]
DEFAULT_REDACT_FIELDS = _redact_fields(
    "email:mask,first_name,last_name,full_name,description,social_links,title,content,summary,"
    "embedding_chunks,q,query,query_text"
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(hide_input_in_errors=True)

    api_keys: ApiKeys
    request_body_max_bytes: PositiveInt = 262144
    opensearch_url: HttpUrlText = "http://opensearch:9200"
    opensearch_startup_timeout_seconds: Timeout = 120
    opensearch_request_timeout_seconds: Timeout = 15
    embedding_model: EmbeddingModelName = "minilm"
    embedding_model_name: Name = "huggingface/sentence-transformers/all-MiniLM-L6-v2"
    embedding_model_version: Name = "1.0.2"
    embedding_model_content_hash: Sha256 = (
        "25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439"
    )
    embedding_model_deploy_timeout_seconds: Timeout = 300
    embedding_ollama_model: Name = "bge-m3"
    embedding_model_pull_timeout_seconds: Timeout = 900
    health_check_timeout_seconds: Timeout = 5
    ollama_url: HttpUrlText = "http://ollama:11434"
    summary_model: Name = "qwen2.5:1.5b"
    summary_model_pull_timeout_seconds: Timeout = 900
    summary_num_ctx: PositiveInt = 8192
    summary_max_tokens: PositiveInt = 150
    summary_temperature: Temperature = 0.2
    summary_timeout_seconds: Timeout = 110
    document_content_max_chars: PositiveInt = 20000
    document_uses_expansion: bool = True
    search_query_max_chars: PositiveInt = 256
    search_query_max_terms: PositiveInt = 10
    search_max_clients: PositiveInt = 10
    search_max_documents: PositiveInt = 10
    search_max_results: PositiveInt = 20
    search_rrf_k: PositiveInt = 60
    search_document_min_similarity: Similarity = 0.35
    search_document_min_similarity_bge_m3: Similarity = 0.375
    log_level: LogLevel = "INFO"
    log_redact_fields: RedactFields = DEFAULT_REDACT_FIELDS
    log_redact_hmac_key: Annotated[SecretStr | None, BeforeValidator(_blank_as_none)] = Field(
        default=None, validate_default=True
    )

    @property
    def embedding_profile(self) -> EmbeddingProfile:
        return PROFILES[self.embedding_model]

    @property
    def document_min_similarity(self) -> float:
        if self.embedding_model == "bge-m3":
            return self.search_document_min_similarity_bge_m3
        return self.search_document_min_similarity

    @field_validator("summary_max_tokens")
    @classmethod
    def _tokens_fit_the_context(cls, value: int, info: ValidationInfo) -> int:
        num_ctx = info.data.get("summary_num_ctx")
        if num_ctx is not None and value >= num_ctx:
            raise ValueError("must be less than SUMMARY_NUM_CTX")
        return value

    @field_validator("document_content_max_chars")
    @classmethod
    def _cap_fits_the_limits(cls, value: int, info: ValidationInfo) -> int:
        body_limit = info.data.get("request_body_max_bytes")
        largest = ESCAPED_CHAR_BYTES * (TITLE_MAX_CHARS + value) + COMPACT_BODY_FRAME
        if body_limit is not None and largest > body_limit:
            raise ValueError(
                f"needs a request body of up to {largest} bytes, over REQUEST_BODY_MAX_BYTES"
            )
        if TITLE_MAX_CHARS + value > documents_token_limit():
            raise ValueError(
                f"with the {TITLE_MAX_CHARS}-character title, can exceed the documents index's "
                "index.analyze.max_token_count (one token per character)"
            )
        return value

    @field_validator("log_redact_hmac_key")
    @classmethod
    def _key_for_hash(cls, value: SecretStr | None, info: ValidationInfo) -> SecretStr | None:
        if value is None and "hash" in info.data.get("log_redact_fields", {}).values():
            raise ValueError("is required when LOG_REDACT_FIELDS uses hash")
        return value
