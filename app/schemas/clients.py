import unicodedata
from typing import Annotated
from urllib.parse import urlsplit

from email_validator import EmailNotValidError, validate_email
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    HttpUrl,
    StringConstraints,
    TypeAdapter,
    ValidationError,
)

HTTP_URL = TypeAdapter(HttpUrl)
EMAIL_FORMAT = Field(json_schema_extra={"format": "email"})


def _nfc(value: object) -> object:
    return unicodedata.normalize("NFC", value) if isinstance(value, str) else value


def _normalised(email: str) -> str:
    return validate_email(email, check_deliverability=False).normalized


def _check_email(value: str) -> str:
    try:
        _normalised(value)
    except EmailNotValidError:
        raise ValueError("must be a valid email address") from None
    return value


def _check_link(value: str) -> str:
    try:
        HTTP_URL.validate_python(value)
        host = urlsplit(value).hostname
    except (ValidationError, ValueError):
        host = None
    if not host:
        raise ValueError("must be an http(s) URL with a host")
    return value


def _blank_as_none(value: str | None) -> str | None:
    return value or None


def email_key(email: str) -> str:
    return _normalised(email).lower()


Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    BeforeValidator(_nfc),
]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=2000), BeforeValidator(_nfc)
]
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=254),
    AfterValidator(_check_email),
    EMAIL_FORMAT,
]
Link = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=2048), AfterValidator(_check_link)
]


class ClientCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    first_name: Name
    last_name: Name
    email: Email
    description: Annotated[Description | None, AfterValidator(_blank_as_none)] = None
    social_links: list[Link] = Field(default_factory=list, max_length=10)


class Client(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_serialization_defaults_required=True)

    id: str
    first_name: str
    last_name: str
    email: Annotated[str, EMAIL_FORMAT]
    description: str | None = None
    social_links: list[str] = Field(default_factory=list)
