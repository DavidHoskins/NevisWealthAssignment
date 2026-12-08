from collections.abc import Iterator
from contextlib import contextmanager, suppress
from typing import Any, NoReturn

from aiohttp import ClientConnectorError
from opensearchpy import ConnectionError, NotFoundError, OpenSearchException
from pydantic import BaseModel, ValidationError

from app.services.errors import DependencyUnavailable, WriteOutcomeUnknown

OPENSEARCH = "opensearch"


@contextmanager
def opensearch_errors(*, write: bool) -> Iterator[None]:
    try:
        yield
    except ConnectionError as error:
        unknown = write and not isinstance(error.info, ClientConnectorError)
        raise (WriteOutcomeUnknown if unknown else DependencyUnavailable)(OPENSEARCH) from error
    except OpenSearchException as error:
        raise DependencyUnavailable(OPENSEARCH) from error


def is_missing_document(error: NotFoundError) -> bool:
    info = error.info
    return isinstance(info, dict) and (
        info.get("found") is False or info.get("result") == "not_found"
    )


def unexpected() -> NoReturn:
    raise DependencyUnavailable(OPENSEARCH, reason="unexpected response")


def mapping(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        unexpected()
    return value


def hits(answer: Any) -> list[dict[str, Any]]:
    found = mapping(mapping(answer).get("hits")).get("hits")
    if not isinstance(found, list):
        unexpected()
    return [mapping(hit) for hit in found]


def source_as[M: BaseModel](hit: dict[str, Any], model: type[M]) -> M:
    with suppress(ValidationError):
        return model.model_validate(hit.get("_source"))
    unexpected()
