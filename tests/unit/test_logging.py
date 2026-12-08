import copy
import json
import logging
import logging.config
import sys
from datetime import datetime, timedelta
from typing import Any

import pytest
from pythonjsonlogger.json import JsonFormatter
from uvicorn.config import LOGGING_CONFIG

from app.config import DEFAULT_REDACT_FIELDS
from app.logging.redaction import RedactionFilter
from app.logging.setup import REQUEST_ID, add_request_id, configure_logging, json_handler

pytestmark = pytest.mark.usefixtures("isolated_logging")

BODY_LOGGERS = ["opensearch", "opensearchpy.trace", "httpx", "httpcore", "httpcore.http11"]


def redaction() -> RedactionFilter:
    return RedactionFilter(DEFAULT_REDACT_FIELDS, None)


def lines(capsys: pytest.CaptureFixture[str]) -> list[dict[str, Any]]:
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def test_a_record_is_one_json_line_with_the_standard_fields(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger("app.example").info("Found index %s", "clients-v1")

    [line] = lines(capsys)
    timestamp = line.pop("timestamp")
    assert datetime.fromisoformat(timestamp).utcoffset() == timedelta(0)
    assert line == {
        "level": "INFO",
        "logger": "app.example",
        "event": "Found index clients-v1",
        "request_id": None,
    }


def test_context_fields_are_top_level_keys(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger("app.example").info(
        "Updated client", extra={"client_id": "c-1", "fields": {"tags": ["a", "b"]}}
    )

    [line] = lines(capsys)
    assert line["client_id"] == "c-1"
    assert line["fields"] == {"tags": ["a", "b"]}


def test_a_request_id_in_the_context_replaces_the_null(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger("app.example").info("Searched", extra={"request_id": "r-1"})

    [line] = lines(capsys)
    assert line["request_id"] == "r-1"


def test_the_request_id_in_the_context_variable_is_written(
    capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    configure_logging("INFO", redaction())
    logging.getLogger().addHandler(caplog.handler)
    token = REQUEST_ID.set("r-2")
    try:
        logging.getLogger("app.example").info("Searched")
    finally:
        REQUEST_ID.reset(token)

    [line] = lines(capsys)
    assert line["request_id"] == "r-2"
    [record] = caplog.records
    assert not hasattr(record, "request_id")


def test_a_request_id_in_extra_wins_over_the_context_variable(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())
    token = REQUEST_ID.set("r-2")
    try:
        logging.getLogger("app.example").info("Searched", extra={"request_id": "r-1"})
    finally:
        REQUEST_ID.reset(token)

    [line] = lines(capsys)
    assert line["request_id"] == "r-1"


def test_an_exception_is_a_field_of_the_same_line(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())

    try:
        raise ZeroDivisionError("division by zero")
    except ZeroDivisionError:
        logging.getLogger("app.example").exception("Division failed")

    [line] = lines(capsys)
    assert line["level"] == "ERROR"
    assert line["event"] == "Division failed"
    assert "Traceback" in line["exception"]
    assert "ZeroDivisionError" in line["exception"]


def test_records_below_the_level_are_dropped(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("WARNING", redaction())
    logger = logging.getLogger("app.example")

    logger.info("Dropped")
    logger.warning("Kept")

    assert [line["event"] for line in lines(capsys)] == ["Kept"]


@pytest.mark.parametrize("name", BODY_LOGGERS)
def test_the_body_loggers_are_capped_at_warning(
    capsys: pytest.CaptureFixture[str], name: str
) -> None:
    configure_logging("DEBUG", redaction())
    logger = logging.getLogger(name)

    logger.debug("> {body}")
    logger.info("GET http://opensearch:9200/clients/_search")
    logging.getLogger("app.example").debug("Kept")

    assert [(line["logger"], line["event"]) for line in lines(capsys)] == [("app.example", "Kept")]
    assert logger.getEffectiveLevel() == logging.WARNING


def test_a_warning_from_a_body_logger_is_kept(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("DEBUG", redaction())

    logging.getLogger("httpx").warning("Retrying")
    logging.getLogger("opensearch").warning("Connection failed")

    assert [line["logger"] for line in lines(capsys)] == ["httpx", "opensearch"]


def test_a_level_above_warning_also_holds_for_the_body_loggers(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("ERROR", redaction())

    logging.getLogger("httpx").warning("Retrying")

    assert lines(capsys) == []


def test_uvicorn_logs_through_the_same_handler(capsys: pytest.CaptureFixture[str]) -> None:
    logging.config.dictConfig(copy.deepcopy(LOGGING_CONFIG))
    configure_logging("INFO", redaction())

    logging.getLogger("uvicorn.error").info(
        "Started server process [%d]", 1, extra={"color_message": "\x1b[36m%d\x1b[0m"}
    )

    captured = capsys.readouterr()
    written = [json.loads(line) for line in captured.out.splitlines()]
    assert [(line["logger"], line["event"]) for line in written] == [
        ("uvicorn.error", "Started server process [1]"),
    ]
    assert all("color_message" not in line for line in written)
    assert captured.err == ""


def test_uvicorn_access_log_is_off(capsys: pytest.CaptureFixture[str]) -> None:
    logging.config.dictConfig(copy.deepcopy(LOGGING_CONFIG))
    configure_logging("INFO", redaction())
    access = logging.getLogger("uvicorn.access")

    access.info('%s - "%s %s HTTP/%s" %d', "172.20.0.1:46522", "GET", "/s?q=Jane", "1.1", 200)

    assert access.handlers == []
    assert access.propagate is False
    assert access.hasHandlers() is False
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")


def test_uvicorn_lines_follow_the_configured_level(capsys: pytest.CaptureFixture[str]) -> None:
    logging.config.dictConfig(copy.deepcopy(LOGGING_CONFIG))
    configure_logging("WARNING", redaction())

    logging.getLogger("uvicorn.error").info("Waiting for application startup.")

    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")


def test_configuring_twice_keeps_one_handler(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())
    configure_logging("INFO", redaction())

    logging.getLogger("app.example").info("Once")

    assert len(logging.getLogger().handlers) == 1
    assert [line["event"] for line in lines(capsys)] == ["Once"]


def test_the_json_handler_carries_the_redaction_filter() -> None:
    redaction_filter = redaction()

    handler = json_handler(redaction_filter)

    assert isinstance(handler, logging.StreamHandler)
    assert handler.stream is sys.stdout
    assert isinstance(handler.formatter, JsonFormatter)
    assert handler.filters == [add_request_id, redaction_filter]
    configure_logging("INFO", redaction_filter)
    [installed] = logging.getLogger().handlers
    assert redaction_filter in installed.filters
