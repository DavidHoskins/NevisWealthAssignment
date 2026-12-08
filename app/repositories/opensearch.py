from collections.abc import Iterator
from contextlib import contextmanager
from typing import NoReturn

from opensearchpy import ConnectionTimeout, NotFoundError, OpenSearchException

from app.services.errors import DependencyUnavailable, WriteOutcomeUnknown

OPENSEARCH = "opensearch"


@contextmanager
def opensearch_errors(*, write: bool) -> Iterator[None]:
    try:
        yield
    except ConnectionTimeout as error:
        raise (WriteOutcomeUnknown if write else DependencyUnavailable)(OPENSEARCH) from error
    except OpenSearchException as error:
        raise DependencyUnavailable(OPENSEARCH) from error


def is_missing_document(error: NotFoundError) -> bool:
    info = error.info
    return isinstance(info, dict) and (
        info.get("found") is False or info.get("result") == "not_found"
    )


def unexpected() -> NoReturn:
    raise DependencyUnavailable(OPENSEARCH, reason="unexpected response")
