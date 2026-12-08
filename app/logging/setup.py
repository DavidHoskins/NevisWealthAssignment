import copy
import logging
import sys
from contextvars import ContextVar

from pythonjsonlogger import core
from pythonjsonlogger.json import JsonFormatter

FIELD_NAMES = {"levelname": "level", "name": "logger", "message": "event", "exc_info": "exception"}
UVICORN_LOGGERS = ("uvicorn", "uvicorn.error")
BODY_LOGGERS = ("opensearch", "opensearchpy.trace", "httpx", "httpcore")
RESERVED_ATTRS = frozenset([*core.RESERVED_ATTRS, "color_message"])
REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)


def json_formatter() -> JsonFormatter:
    return JsonFormatter(
        "%(levelname)s %(name)s %(message)s",
        rename_fields=FIELD_NAMES,
        timestamp=True,
        defaults={"request_id": None},
        reserved_attrs=list(RESERVED_ATTRS),
    )


def add_request_id(record: logging.LogRecord) -> logging.LogRecord:
    if hasattr(record, "request_id"):
        return record
    tagged = copy.copy(record)
    vars(tagged)["request_id"] = REQUEST_ID.get()
    return tagged


def json_handler(redaction: logging.Filter) -> logging.Handler:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(json_formatter())
    handler.addFilter(add_request_id)
    handler.addFilter(redaction)
    return handler


def configure_logging(level: str, redaction: logging.Filter) -> None:
    root = logging.getLogger()
    root.handlers = [json_handler(redaction)]
    root.setLevel(level)
    for name in UVICORN_LOGGERS:
        logger = logging.getLogger(name)
        logger.handlers = []
        logger.propagate = True
        logger.setLevel(logging.NOTSET)
    access = logging.getLogger("uvicorn.access")
    access.handlers = []
    access.propagate = False
    for name in BODY_LOGGERS:
        logging.getLogger(name).setLevel(max(logging.WARNING, root.level))
