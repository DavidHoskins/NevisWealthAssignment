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
)

HTTP_URL = TypeAdapter(HttpUrl)
EMAIL_FORMAT = Field(json_schema_extra={"format": "email"})
MAX_KEY_BYTES = 512


def _is_control(char: str) -> bool:
    return unicodedata.category(char) == "Cc"


def _is_invisible(char: str) -> bool:
    return char.isspace() or unicodedata.category(char) == "Cf"


def _text(value: object) -> object:
    if not isinstance(value, str):
        return value
    value = unicodedata.normalize("NFC", value)
    return "" if all(map(_is_invisible, value)) else value


def _check_name(value: str) -> str:
    if any(map(_is_control, value)):
        raise ValueError("must not contain control characters")
    return value


def _check_email(value: str) -> str:
    try:
        fits = len(email_key(value).encode()) <= MAX_KEY_BYTES
    except EmailNotValidError:
        fits = False
    if not fits:
        raise ValueError("must be a valid email address")
    return value


def _same_host(link: str) -> bool:
    try:
        host = HTTP_URL.validate_python(link).host
        split_host = urlsplit(link).hostname
        if split_host is None:
            return False
        return HTTP_URL.validate_python(f"http://{split_host}").host == host
    except ValueError:
        return False


def _check_link(value: str) -> str:
    unsafe = any(char == "\\" or _is_control(char) or _is_invisible(char) for char in value)
    if unsafe or not _same_host(value):
        raise ValueError("must be an http(s) URL with a host")
    return value


def _blank_as_none(value: str | None) -> str | None:
    return value or None


def email_key(email: str) -> str:
    normalised = validate_email(email, check_deliverability=False).normalized
    return unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", normalised).casefold())


Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    AfterValidator(_check_name),
    BeforeValidator(_text),
]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=2000), BeforeValidator(_text)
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
