import logging
import sys

from pythonjsonlogger.core import RESERVED_ATTRS
from pythonjsonlogger.json import JsonFormatter

FIELD_NAMES = {"levelname": "level", "name": "logger", "message": "event", "exc_info": "exception"}
UVICORN_LOGGERS = ("uvicorn", "uvicorn.error", "uvicorn.access")
BODY_LOGGERS = ("opensearch", "opensearchpy.trace", "httpx", "httpcore")


def json_formatter() -> JsonFormatter:
    return JsonFormatter(
        "%(levelname)s %(name)s %(message)s",
        rename_fields=FIELD_NAMES,
        timestamp=True,
        defaults={"request_id": None},
        reserved_attrs=[*RESERVED_ATTRS, "color_message"],
    )


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(json_formatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
    for name in UVICORN_LOGGERS:
        logger = logging.getLogger(name)
        logger.handlers = []
        logger.propagate = True
        logger.setLevel(logging.NOTSET)
    for name in BODY_LOGGERS:
        logging.getLogger(name).setLevel(max(logging.WARNING, root.level))
