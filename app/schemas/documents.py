from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    StringConstraints,
    create_model,
)
from pydantic_core import PydanticCustomError

from app.schemas.text import nfc_text

TITLE_MAX_CHARS = 200


def at_most_as_sent(limit: int) -> Callable[[object], object]:
    def check(value: object) -> object:
        if isinstance(value, str) and len(value.strip()) > limit:
            raise PydanticCustomError(
                "string_too_long",
                "String should have at most {max_length} characters",
                {"max_length": limit},
            )
        return value

    return check


def text(limit: int) -> Any:
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=limit),
        BeforeValidator(nfc_text),
        BeforeValidator(at_most_as_sent(limit)),
    ]


class DocumentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    title: str
    content: str


def document_create_model(max_content_chars: int) -> type[DocumentCreate]:
    return create_model(
        "DocumentCreate",
        __base__=DocumentCreate,
        title=(text(TITLE_MAX_CHARS), ...),
        content=(text(max_content_chars), ...),
    )


def _utc(value: datetime) -> datetime:
    return value.astimezone(UTC)


class Document(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_serialization_defaults_required=True)

    id: str
    client_id: str
    title: str
    content: str
    created_at: Annotated[AwareDatetime, AfterValidator(_utc)]
    summary: str


class DocumentSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_serialization_defaults_required=True)

    id: str
    client_id: str
    title: str
    created_at: Annotated[AwareDatetime, AfterValidator(_utc)]
    summary: str
