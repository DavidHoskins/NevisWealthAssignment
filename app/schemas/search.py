import unicodedata
from functools import cache
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    TypeAdapter,
)

from app.schemas.clients import Client
from app.schemas.documents import DocumentSummary
from app.schemas.text import is_control, is_invisible


class ClientResult(BaseModel):
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    type: Literal["client"] = "client"
    client: Client


class DocumentResult(BaseModel):
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)

    type: Literal["document"] = "document"
    document: DocumentSummary


SearchResult = Annotated[ClientResult | DocumentResult, Field(discriminator="type")]


def _normalise(value: object) -> object:
    if not isinstance(value, str):
        return value
    value = unicodedata.normalize("NFKC", value)
    if any(map(is_control, value)):
        raise ValueError("must not contain control characters")
    return "" if all(map(is_invisible, value)) else value


def _at_most_words(limit: int) -> AfterValidator:
    def check(value: str) -> str:
        if len(value.split()) > limit:
            raise ValueError(f"must have at most {limit} words")
        return value

    return AfterValidator(check)


@cache
def query_adapter(max_chars: int, max_terms: int) -> TypeAdapter[str]:
    return TypeAdapter(
        Annotated[
            str,
            StringConstraints(strip_whitespace=True, min_length=1, max_length=max_chars),
            _at_most_words(max_terms),
            BeforeValidator(_normalise),
        ],
        config=ConfigDict(hide_input_in_errors=True),
    )
