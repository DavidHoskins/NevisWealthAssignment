import base64
import dataclasses
import hmac
import json
import logging
import time as clock
from collections.abc import Mapping
from datetime import UTC, date, datetime, time
from typing import Any

import pytest
from pydantic import BaseModel, SecretStr

from app.config import DEFAULT_REDACT_FIELDS, Settings
from app.logging.redaction import RedactionFilter, Strategy, scrub
from app.logging.setup import configure_logging
from tests.conftest import TEST_API_KEYS

pytestmark = pytest.mark.usefixtures("isolated_logging")

EMAIL = "jane.doe@neviswealth.com"
MASKED = "j***@neviswealth.com"
REDACTED = "[REDACTED]"
UNREDACTABLE = "Log record could not be redacted"


@dataclasses.dataclass
class ClientRecord:
    first_name: str
    email: str


class ClientModel(BaseModel):
    first_name: str
    email: str


class Note:
    def __str__(self) -> str:
        return f"Note for {EMAIL}"


KEPT = [
    "Found client 3f2b8c1e-9d4a-4c5b-8e7f-426614174000",
    "Found client 01234567-8901-2345-6789-012345678901",
    "Indexed at 2026-12-07T21:30:00.123456+00:00",
    "Indexed at 2026-12-07 21:30:00,123",
    "Indexed at 2026-12-07T21:30:00.123456789+00:00",
    '172.20.0.1:46522 - "GET /docs HTTP/1.1" 200',
    "Connected to 10.100.200.150:9200",
    "Content hash 25e2858993cd477936f24e412a508b005aa6b59a308301cc69690e4b90cab439",
    "Model version 1.0.2",
    "OpenSearch not ready, retrying in 120.0 s",
    "Retrying in 0.5 s",
    "Score 0.123456789",
    "Found index clients-v1",
    "Deployed model lHdIxZgBQ3yAx1fSbYzn",
    "Started server process [1]",
    "Pulling qwen2.5:1.5b: pulling 183715c43589: 512 of 986 MB (52%)",
    "Took 12345678 ms",
    "Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)",
    "took 123456789 ns",
    "indexed 1000000000 docs",
    "listening on ports 9200 9300 5601",
    "listening on ports 0 9200 9300",
    "batch 20261207 103000",
    "task nodeAbc:123456789 done",
    "1733600000000",
    "Client 441234567",
    "Client 41441234567",
    "Call 04412345",
    "Ref 0000000000000123456",
    "Card 4111111111111112",
    "ports 2000 3000 4000 5000",
]


def redaction(
    fields: Mapping[str, Strategy] = DEFAULT_REDACT_FIELDS, key: str | None = None
) -> RedactionFilter:
    return RedactionFilter(fields, SecretStr(key) if key else None)


def written(capsys: pytest.CaptureFixture[str]) -> list[tuple[str, dict[str, Any]]]:
    return [(line, json.loads(line)) for line in capsys.readouterr().out.splitlines()]


def log_one(
    capsys: pytest.CaptureFixture[str],
    message: str,
    extra: dict[str, Any] | None = None,
    name: str = "app.example",
) -> tuple[str, dict[str, Any]]:
    logging.getLogger(name).warning(message, extra=extra)
    [line] = written(capsys)
    return line


def test_every_default_field_is_redacted_in_nested_context(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())
    raw = {
        "first_name": "Jane",
        "last_name": "Doe",
        "description": "Retired surgeon",
        "social_links": ["https://social.example/jane"],
        "title": "Passport scan",
        "content": "Passport number X1234",
        "summary": "A scanned passport",
        "q": "jane doe",
    }

    text, line = log_one(
        capsys,
        "Updated client",
        {
            "client": {
                "client_id": "c-1",
                "email": EMAIL,
                "first_name": raw["first_name"],
                "last_name": raw["last_name"],
                "description": raw["description"],
                "social_links": raw["social_links"],
            },
            "documents": [
                {"title": raw["title"], "content": raw["content"], "summary": raw["summary"]}
            ],
            "q": raw["q"],
        },
    )

    assert line["client"] == {
        "client_id": "c-1",
        "email": MASKED,
        "first_name": REDACTED,
        "last_name": REDACTED,
        "description": REDACTED,
        "social_links": REDACTED,
    }
    assert line["documents"] == [{"title": REDACTED, "content": REDACTED, "summary": REDACTED}]
    assert line["q"] == REDACTED
    for value in [EMAIL, "social.example", *(v for v in raw.values() if isinstance(v, str))]:
        assert value not in text


def test_a_top_level_context_field_is_redacted(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())

    text, line = log_one(capsys, "Searched", {"email": EMAIL, "q": "jane doe"})

    assert (line["email"], line["q"]) == (MASKED, REDACTED)
    assert "jane" not in text


def test_search_hits_highlights_and_query_bodies_are_redacted(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())

    text, line = log_one(
        capsys,
        "Searched",
        {
            "hit": {
                "_id": "c-1",
                "_source": {
                    "full_name": "Jane Doe",
                    "embedding_chunks": [{"text": "Jane's passport scan"}],
                },
                "highlight": {
                    "email.parts": ["<em>jane</em>"],
                    "first_name.prefix": ["<em>Ja</em>ne"],
                    "full_name.trigram": ["<em>Jane</em> Doe"],
                },
            },
            "body": {"query": {"multi_match": {"query": "jane doe"}}},
            "neural": {"embedding": {"query_text": "jane doe"}},
        },
    )

    assert line["hit"] == {
        "_id": "c-1",
        "_source": {"full_name": REDACTED, "embedding_chunks": REDACTED},
        "highlight": {
            "email.parts": REDACTED,
            "first_name.prefix": REDACTED,
            "full_name.trigram": REDACTED,
        },
    }
    assert line["body"] == {"query": REDACTED}
    assert line["neural"] == {"embedding": {"query_text": REDACTED}}
    assert "jane" not in text.lower()


@pytest.mark.parametrize(
    "client",
    [ClientRecord("Jane", EMAIL), ClientModel(first_name="Jane", email=EMAIL)],
    ids=["dataclass", "pydantic"],
)
def test_a_dataclass_or_model_in_the_context_is_redacted_by_key(
    capsys: pytest.CaptureFixture[str], client: object
) -> None:
    configure_logging("INFO", redaction())

    text, line = log_one(capsys, "Updated client", {"client": client})

    assert line["client"] == {"first_name": REDACTED, "email": MASKED}
    assert "Jane" not in text
    assert "jane.doe" not in text


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (ValueError(f"No client {EMAIL}"), f"ValueError: No client {MASKED}"),
        (Note(), f"Note for {MASKED}"),
        (f"Sent to {EMAIL}".encode(), f"Sent to {MASKED}"),
    ],
    ids=["exception", "object", "bytes"],
)
def test_other_objects_in_the_context_are_scanned_as_text(
    capsys: pytest.CaptureFixture[str], value: object, expected: str
) -> None:
    configure_logging("INFO", redaction())

    text, line = log_one(capsys, "Failed", {"error": value})

    assert line["error"] == expected
    assert "jane.doe" not in text


def test_strings_under_unlisted_keys_are_scanned(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())

    text, line = log_one(
        capsys,
        "Failed",
        {
            "detail": f"Failed for {EMAIL}",
            "attempts": ({"note": "Called +41 44 123 45 67"},),
            "sent": {EMAIL: "ok"},
            EMAIL: "ok",
            "client_number": 41441234567,
        },
    )

    assert line["detail"] == f"Failed for {MASKED}"
    assert line["attempts"] == [{"note": f"Called {REDACTED}"}]
    assert line["sent"] == {MASKED: "ok"}
    assert line[MASKED] == "ok"
    assert line["client_number"] == 41441234567
    assert "jane.doe" not in text
    assert "44 123" not in text


def test_names_match_in_any_case_and_with_dashes(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())

    text, line = log_one(capsys, "Updated client", {"First-Name": "Jane", "EMAIL": EMAIL})

    assert (line["First-Name"], line["EMAIL"]) == (REDACTED, MASKED)
    assert "Jane" not in text
    assert "jane.doe" not in text


@pytest.mark.parametrize("value", ["not an email", 42, ["jane@x.com"]])
def test_mask_redacts_a_value_that_is_not_an_email(
    capsys: pytest.CaptureFixture[str], value: object
) -> None:
    configure_logging("INFO", redaction())

    text, line = log_one(capsys, "Updated client", {"email": value})

    assert line["email"] == REDACTED
    assert "jane@x.com" not in text


def test_hash_gives_the_same_token_for_the_same_value(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction({"email": "hash"}, key="k"))
    logger = logging.getLogger("app.example")

    logger.info("Updated client", extra={"email": EMAIL})
    logger.info("Updated client", extra={"email": EMAIL})
    logger.info("Updated client", extra={"email": "john@neviswealth.com"})

    lines = written(capsys)
    first, second, other = (line["email"] for _, line in lines)
    assert first == second == "hmac-sha256:" + hmac.new(b"k", EMAIL.encode(), "sha256").hexdigest()
    assert other != first
    assert other.startswith("hmac-sha256:")
    assert all(EMAIL not in text and "john@" not in text for text, _ in lines)


def test_hash_of_a_list_is_stable(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction({"social_links": "hash"}, key="k"))
    logger = logging.getLogger("app.example")
    links = ["https://social.example/jane", "https://other.example/jane"]

    logger.info("Updated client", extra={"social_links": links})
    logger.info("Updated client", extra={"social_links": list(links)})

    first, second = (line["social_links"] for _, line in written(capsys))
    assert first == second
    assert first.startswith("hmac-sha256:")


def test_hash_needs_a_key() -> None:
    with pytest.raises(ValueError, match="HMAC key"):
        RedactionFilter({"email": "hash"}, None)


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (f"Sent to {EMAIL}", f"Sent to {MASKED}"),
        (
            "Calling http://jane.doe@ollama.invalid:11434 failed",
            f"Calling http://{REDACTED}@ollama.invalid:11434 failed",
        ),
        (
            "Calling http://svc:s3cret@ollama:11434 failed",
            f"Calling http://{REDACTED}@ollama:11434 failed",
        ),
        (
            "Calling https://admin:p@ss@opensearch:9200/_cluster/health",
            f"Calling https://{REDACTED}@opensearch:9200/_cluster/health",
        ),
        ("GET /search?q=jane.doe%40neviswealth.com", f"GET /search?q={MASKED}"),
        ("GET /k/zo%C3%AB%40b%C3%BCcher.de", "GET /k/z***@b%C3%BCcher.de"),
        ("GET /k/a%40%D0%BF%D1%80.%D1%80%D1%84 x", "GET /k/a***@%D0%BF%D1%80.%D1%80%D1%84 x"),
        ("Paid with 4111111111111111", f"Paid with {REDACTED}"),
        ("Paid with 4111 1111 1111 1111", f"Paid with {REDACTED}"),
        ("Call tel:+41441234567", f"Call tel:{REDACTED}"),
        ("GET /clients/0441234567/documents", f"GET /clients/{REDACTED}/documents"),
        ("GET /search?phone=%2B41441234567", f"GET /search?phone={REDACTED}"),
        ("Paid from CH93 0076 2011 6238 5295 7", f"Paid from {REDACTED}"),
        ("Paid from CH9300762011623852957", f"Paid from {REDACTED}"),
        ("Paid from GB82WEST12345698765432", f"Paid from {REDACTED}"),
        ("Call +41 44 123 45 67", f"Call {REDACTED}"),
        ("Call 044 123 45 67.", f"Call {REDACTED}."),
        ("Call 0041441234567", f"Call {REDACTED}"),
        ("Call +41 (0)44 123 45 67", f"Call {REDACTED}"),
        ("Call +1 415 555 2671", f"Call {REDACTED}"),
        ("Call (415) 555-2671", f"Call {REDACTED}"),
        ("Call 415-555-2671", f"Call {REDACTED}"),
        ("Call 044123456", f"Call {REDACTED}"),
        ("Call 020-7946-0958", f"Call {REDACTED}"),
        ("GET /search?phone=%2b41441234567", f"GET /search?phone={REDACTED}"),
        ("Call +41 44 123 45 67 1234 5678", f"Call {REDACTED} 5678"),
        ("Paid with 4111-1111-1111-1111", f"Paid with {REDACTED}"),
        ("Paid with 378282246310005", f"Paid with {REDACTED}"),
        ("Paid with 4222222222222", f"Paid with {REDACTED}"),
    ],
)
def test_the_pattern_net_replaces_personal_data_in_the_message(
    capsys: pytest.CaptureFixture[str], message: str, expected: str
) -> None:
    configure_logging("INFO", redaction())

    _, line = log_one(capsys, message)

    assert line["event"] == expected


@pytest.mark.parametrize("message", KEPT)
def test_the_pattern_net_leaves_ids_and_numbers_alone(
    capsys: pytest.CaptureFixture[str], message: str
) -> None:
    configure_logging("INFO", redaction())

    _, line = log_one(capsys, message)

    assert line["event"] == message


@pytest.mark.parametrize("value", KEPT)
def test_ordinary_strings_in_the_context_are_kept(
    capsys: pytest.CaptureFixture[str], value: str
) -> None:
    configure_logging("INFO", redaction())

    _, line = log_one(capsys, "Indexed", {"detail": value})

    assert line["detail"] == value


def test_ordinary_values_in_the_context_are_kept(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())
    at = datetime(2026, 12, 7, 21, 30, 0, 123456, tzinfo=UTC)

    _, line = log_one(
        capsys,
        "Indexed",
        {
            "at": at,
            "day": date(2026, 12, 7),
            "clock": time(21, 30),
            "at_ms": 1733600000000,
            "took_ms": 123456789.5,
            "ok": True,
            "missing": None,
            "batch": [20261207, "103000"],
        },
    )

    assert line["at"] == at.isoformat()
    assert line["day"] == "2026-12-07"
    assert line["clock"] == "21:30:00"
    assert line["at_ms"] == 1733600000000
    assert line["took_ms"] == 123456789.5
    assert line["ok"] is True
    assert line["missing"] is None
    assert line["batch"] == [20261207, "103000"]


def test_the_pattern_net_covers_exception_messages(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())

    try:
        raise ValueError(f"{EMAIL} paid from CH93 0076 2011 6238 5295 7")
    except ValueError:
        logging.getLogger("app.example").exception("Payment failed")

    [(text, line)] = written(capsys)
    assert "Traceback" in line["exception"]
    assert "ValueError" in line["exception"]
    assert MASKED in line["exception"]
    assert "jane.doe" not in text
    assert "CH93" not in text


def test_an_exception_already_rendered_as_text_is_covered(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())
    record = logging.makeLogRecord(
        {
            "name": "app.example",
            "levelno": logging.ERROR,
            "levelname": "ERROR",
            "msg": "Payment failed",
            "exc_text": f"Traceback (most recent call last):\nValueError: {EMAIL}",
        }
    )

    logging.getLogger("app.example").handle(record)

    [(text, line)] = written(capsys)
    assert line["exception"] == f"Traceback (most recent call last):\nValueError: {MASKED}"
    assert "jane.doe" not in text


def test_a_traceback_logged_as_text_is_covered(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())

    text, line = log_one(
        capsys,
        "Traceback (most recent call last):\n"
        '  File "/app/app/bootstrap/checks.py", line 474, in check_ollama\n'
        "app.bootstrap.checks.StartupCheckError: Ollama at "
        "http://jane.doe@ollama.invalid:11434 (OLLAMA_URL) failed",
        name="uvicorn.error",
    )

    assert "StartupCheckError" in line["event"]
    assert f"http://{REDACTED}@ollama.invalid" in line["event"]
    assert "jane.doe" not in text


def test_stack_info_is_covered(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger("app.example").info("Checked jane.doe@neviswealth.com", stack_info=True)

    [(text, line)] = written(capsys)
    assert line["event"] == f"Checked {MASKED}"
    assert "test_stack_info_is_covered" in line["stack_info"]
    assert MASKED in line["stack_info"]
    assert "jane.doe" not in text


@pytest.mark.parametrize(
    ("name", "level"),
    [
        ("uvicorn.error", logging.INFO),
        ("uvicorn", logging.INFO),
        ("httpx", logging.WARNING),
        ("opensearch", logging.WARNING),
    ],
)
def test_a_third_party_record_is_redacted(
    capsys: pytest.CaptureFixture[str], name: str, level: int
) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger(name).log(level, "Request from %s", EMAIL, extra={"email": EMAIL})

    [(text, line)] = written(capsys)
    assert line["logger"] == name
    assert (line["event"], line["email"]) == (f"Request from {MASKED}", MASKED)
    assert "jane.doe" not in text


def test_an_encoded_email_in_a_request_line_is_masked(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger("app.example").info(
        '%s - "%s %s HTTP/%s" %d',
        "172.20.0.1:46522",
        "GET",
        "/search?q=jane.doe%40neviswealth.com",
        "1.1",
        200,
    )

    [(text, line)] = written(capsys)
    assert line["event"] == f'172.20.0.1:46522 - "GET /search?q={MASKED} HTTP/1.1" 200'
    assert "jane.doe" not in text


def test_opensearch_s_failed_request_line_masks_an_encoded_international_email(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger("opensearch").warning(
        "%s %s [status:%s request:%.3fs]",
        "PUT",
        "http://opensearch:9200/client-emails/_create/zo%C3%AB%40b%C3%BCcher.de",
        409,
        0.004,
    )

    [(text, line)] = written(capsys)
    assert line["event"] == (
        "PUT http://opensearch:9200/client-emails/_create/z***@b%C3%BCcher.de"
        " [status:409 request:0.004s]"
    )
    assert "zo%C3%AB" not in text


def test_a_long_run_of_encoded_at_signs_is_scrubbed_quickly() -> None:
    text = "a%40" * 1000
    start = clock.perf_counter()

    scrub(text)

    assert clock.perf_counter() - start < 0.5


@pytest.mark.parametrize(
    ("fields", "key"),
    [
        (DEFAULT_REDACT_FIELDS, None),
        ({"q": "redact"}, None),
        ({"x_api_key": "hash", "api_keys": "mask", "authorization": "hash", "token": "mask"}, "k"),
    ],
    ids=["defaults", "q-only", "api-keys-listed"],
)
def test_an_api_key_or_credential_is_never_shown(
    capsys: pytest.CaptureFixture[str], fields: Mapping[str, Strategy], key: str | None
) -> None:
    configure_logging("INFO", redaction(fields, key))
    credentials = {
        "api_keys": ["key-2"],
        "api_key": "key-3",
        "Authorization": "Bearer key-4",
        "cookie": "session=key-5",
        "Set-Cookie": "session=key-6",
        "password": "key-7",
        "token": "key-8",
        "secret": "key-9",
        "apikey": "key-13",
        "access_token": "key-14",
        "Refresh-Token": "key-15",
        "client_secret": "key-16",
        "db_password": "key-17",
        "PasswordHash": "key-18",
        "openai_api_key": "key-19",
    }

    text, line = log_one(
        capsys,
        "Request",
        {
            "headers": {"X-API-Key": "key-1"},
            **credentials,
            "raw_headers": [
                (b"x-api-key", b"key-10"),
                (b"authorization", b"Bearer key-11"),
                (b"accept", b"application/json"),
            ],
            "byte_headers": {b"X-API-Key": "key-12"},
        },
    )

    assert line["headers"] == {"X-API-Key": REDACTED}
    assert {name: line[name] for name in credentials} == dict.fromkeys(credentials, REDACTED)
    assert line["raw_headers"] == [
        ["x-api-key", REDACTED],
        ["authorization", REDACTED],
        ["accept", "application/json"],
    ]
    assert line["byte_headers"] == {"X-API-Key": REDACTED}
    assert "key-" not in text
    for secret in (b"key-10", b"Bearer key-11"):
        assert base64.b64encode(secret).decode() not in text


def test_the_configured_api_keys_never_reach_a_log_line(
    environment: None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("API_KEYS", ",".join(TEST_API_KEYS))
    settings = Settings()
    configure_logging("INFO", redaction({}))
    logger = logging.getLogger("app.example")

    logger.info("Settings %s", settings)
    logger.info("Settings", extra={"settings": settings})
    logger.info(f"Settings {settings!r}")
    logger.info("Request", extra={"headers": {"X-API-Key": TEST_API_KEYS[0]}})
    logger.info("Request", extra={"raw_headers": [(b"x-api-key", TEST_API_KEYS[0].encode())]})

    lines = written(capsys)
    assert len(lines) == 5
    for text, _ in lines:
        assert all(key not in text for key in TEST_API_KEYS)
    assert lines[1][1]["settings"]["api_keys"] == REDACTED


def test_only_a_pair_named_as_a_credential_is_read_as_a_header(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())

    text, line = log_one(
        capsys,
        "Request",
        {
            "sort": ("first_name", "asc"),
            "fields": ("q", 10),
            "point": (1, 2),
            "headers": [["x-api-key", "key-1"], ["Accept", "application/json"]],
            "auth": ("Authorization", "Bearer key-2"),
            "tokens": [("access-token", "key-3")],
        },
    )

    assert line["sort"] == ["first_name", "asc"]
    assert line["fields"] == ["q", 10]
    assert line["point"] == [1, 2]
    assert line["headers"] == [["x-api-key", REDACTED], ["Accept", "application/json"]]
    assert line["auth"] == ["Authorization", REDACTED]
    assert line["tokens"] == [["access-token", REDACTED]]
    assert "key-" not in text


@pytest.mark.parametrize(
    ("message", "args", "expected"),
    [
        ("Headers %s", ({"X-API-Key": "key-1"},), f"Headers {{'X-API-Key': '{REDACTED}'}}"),
        ("Login %(user)s %(token)s", ({"user": "u", "token": "key-1"},), f"Login u {REDACTED}"),
        (
            "Updated %s",
            (ClientModel(first_name="Jane", email=EMAIL),),
            f"Updated {{'first_name': '{REDACTED}', 'email': '{MASKED}'}}",
        ),
        (
            "Sent %s to %s",
            ([("x-api-key", "key-1")], EMAIL),
            f"Sent [['x-api-key', '{REDACTED}']] to {MASKED}",
        ),
        ("took %d ns for %s", (123456789, "c-1"), "took 123456789 ns for c-1"),
        ("Failed: %s", (ValueError("timeout"),), "Failed: timeout"),
    ],
    ids=["positional-dict", "named-mapping", "model", "header-list", "numbers", "exception"],
)
def test_message_arguments_are_redacted_by_key(
    capsys: pytest.CaptureFixture[str], message: str, args: tuple[object, ...], expected: str
) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger("app.example").info(message, *args)

    [(text, line)] = written(capsys)
    assert line["event"] == expected
    assert "key-1" not in text
    assert "Jane" not in text


def test_a_dict_message_is_redacted_by_key(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger("app.example").info(
        {"api_key": "key-1", "email": EMAIL, "first_name": "Jane", "detail": f"For {EMAIL}"}
    )

    [(text, line)] = written(capsys)
    assert line["event"] == str(
        {"api_key": REDACTED, "email": MASKED, "first_name": REDACTED, "detail": f"For {MASKED}"}
    )
    assert "key-1" not in text
    assert "Jane" not in text
    assert "jane.doe" not in text


def test_other_handlers_and_the_caller_keep_the_original(
    capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    configure_logging("INFO", redaction())
    logging.getLogger().addHandler(caplog.handler)
    extra = {"client": {"email": EMAIL}}

    logging.getLogger("app.example").info("Sent to %s", EMAIL, extra=extra)

    [record] = caplog.records
    assert record.getMessage() == f"Sent to {EMAIL}"
    assert record.__dict__["client"] == {"email": EMAIL}
    assert extra == {"client": {"email": EMAIL}}
    [(_, line)] = written(capsys)
    assert (line["event"], line["client"]) == (f"Sent to {MASKED}", {"email": MASKED})


def test_a_record_that_cannot_be_redacted_fails_closed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())

    logging.getLogger("app.example").info("Client %d", EMAIL, extra={"client_id": "c-1"})

    captured = capsys.readouterr()
    [text] = captured.out.splitlines()
    line = json.loads(text)
    del line["timestamp"]
    assert line == {
        "level": "INFO",
        "logger": "app.example",
        "event": UNREDACTABLE,
        "request_id": None,
    }
    assert "jane" not in text
    assert captured.err == ""


def test_a_record_with_an_exception_and_a_stack_that_cannot_be_redacted_fails_closed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging("INFO", redaction())

    try:
        raise ValueError(EMAIL)
    except ValueError:
        logging.getLogger("app.example").exception("Client %d", EMAIL, stack_info=True)

    captured = capsys.readouterr()
    [text] = captured.out.splitlines()
    line = json.loads(text)
    assert line["event"] == UNREDACTABLE
    assert "exception" not in line
    assert "stack_info" not in line
    assert "jane" not in text
    assert captured.err == ""
