import logging

import pytest
from starlette.types import Message, Receive, Scope, Send

from app.api.middleware import ContentLengthLimitMiddleware, RequestIdMiddleware
from app.logging.setup import REQUEST_ID

pytestmark = pytest.mark.usefixtures("isolated_logging")


def http_scope(path: str = "/x") -> Scope:
    return {"type": "http", "method": "GET", "path": path, "headers": []}


async def receive() -> Message:
    return {"type": "http.request", "body": b"", "more_body": False}


async def test_other_scopes_pass_through(caplog: pytest.LogCaptureFixture) -> None:
    scope: Scope = {"type": "lifespan"}

    async def send(message: Message) -> None:
        pass

    seen: list[tuple[Scope, Receive, Send, str | None]] = []

    async def inner(inner_scope: Scope, inner_receive: Receive, inner_send: Send) -> None:
        seen.append((inner_scope, inner_receive, inner_send, REQUEST_ID.get()))

    with caplog.at_level(logging.DEBUG):
        await RequestIdMiddleware(inner)(scope, receive, send)

    [(inner_scope, inner_receive, inner_send, request_id)] = seen
    assert inner_scope is scope
    assert inner_receive is receive
    assert inner_send is send
    assert request_id is None
    assert [record for record in caplog.records if record.name == "app.api.middleware"] == []


async def test_a_request_with_no_response_is_logged_without_a_status(
    caplog: pytest.LogCaptureFixture,
) -> None:
    async def send(message: Message) -> None:
        raise AssertionError("nothing should be sent")

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        raise RuntimeError("client went away")

    with caplog.at_level(logging.INFO), pytest.raises(RuntimeError, match="client went away"):
        await RequestIdMiddleware(inner)(http_scope(), receive, send)

    [record] = [record for record in caplog.records if record.getMessage() == "Request handled"]
    assert vars(record)["status"] is None
    assert all(record.getMessage() != "Unhandled error" for record in caplog.records)
    assert REQUEST_ID.get() is None


async def test_an_error_after_the_response_started_is_logged_and_not_raised(
    caplog: pytest.LogCaptureFixture,
) -> None:
    async def send(message: Message) -> None:
        pass

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        await send({"type": "http.response.start", "status": 500, "headers": []})
        await send({"type": "http.response.body", "body": b"{}"})
        raise RuntimeError("boom")

    with caplog.at_level(logging.INFO):
        await RequestIdMiddleware(inner)(http_scope(), receive, send)

    error, handled = [record for record in caplog.records if record.name == "app.api.middleware"]
    assert error.levelno == logging.ERROR
    assert error.getMessage() == "Unhandled error"
    assert error.exc_info is not None
    assert isinstance(error.exc_info[1], RuntimeError)
    assert handled.getMessage() == "Request handled"
    assert vars(handled)["status"] == 500
    assert REQUEST_ID.get() is None


async def test_the_id_replaces_one_set_by_the_app() -> None:
    sent: list[Message] = []

    async def send(message: Message) -> None:
        sent.append(message)

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        await send(
            {"type": "http.response.start", "status": 200, "headers": [(b"x-request-id", b"inner")]}
        )
        await send({"type": "http.response.body", "body": b""})

    await RequestIdMiddleware(inner)(http_scope(), receive, send)

    start = sent[0]
    values = [value for name, value in start["headers"] if name.lower() == b"x-request-id"]
    assert len(values) == 1
    assert values[0] != b"inner"


async def handled_record(
    caplog: pytest.LogCaptureFixture, path: str, status: int
) -> logging.LogRecord:
    async def send(message: Message) -> None:
        pass

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        await send({"type": "http.response.start", "status": status, "headers": []})
        await send({"type": "http.response.body", "body": b"{}"})

    with caplog.at_level(logging.DEBUG):
        await RequestIdMiddleware(inner)(http_scope(path), receive, send)

    [record] = [record for record in caplog.records if record.getMessage() == "Request handled"]
    return record


async def test_a_successful_health_check_is_logged_at_debug(
    caplog: pytest.LogCaptureFixture,
) -> None:
    record = await handled_record(caplog, "/health", 200)

    assert record.levelno == logging.DEBUG


@pytest.mark.parametrize(("path", "status"), [("/health", 503), ("/x", 200)])
async def test_other_requests_are_logged_at_info(
    caplog: pytest.LogCaptureFixture, path: str, status: int
) -> None:
    record = await handled_record(caplog, path, status)

    assert record.levelno == logging.INFO
    assert vars(record)["path"] == path
    assert vars(record)["status"] == status


async def test_the_length_check_passes_other_scopes_through() -> None:
    scope: Scope = {"type": "lifespan"}

    async def send(message: Message) -> None:
        pass

    seen: list[tuple[Scope, Receive, Send]] = []

    async def inner(inner_scope: Scope, inner_receive: Receive, inner_send: Send) -> None:
        seen.append((inner_scope, inner_receive, inner_send))

    await ContentLengthLimitMiddleware(inner, 10)(scope, receive, send)

    [(inner_scope, inner_receive, inner_send)] = seen
    assert inner_scope is scope
    assert inner_receive is receive
    assert inner_send is send


@pytest.mark.parametrize("length", [b"abc", b"-1", b"+11", b"1e3", b"\xb2"])
async def test_a_content_length_that_is_not_digits_is_left_to_the_server(length: bytes) -> None:
    sent: list[Message] = []

    async def send(message: Message) -> None:
        sent.append(message)

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    scope = {**http_scope(), "method": "POST", "headers": [(b"content-length", length)]}

    await ContentLengthLimitMiddleware(inner, 10)(scope, receive, send)

    assert sent[0]["status"] == 200


async def test_a_content_length_too_long_to_convert_is_over_the_limit() -> None:
    sent: list[Message] = []

    async def send(message: Message) -> None:
        sent.append(message)

    ran: list[str] = []

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        ran.append("inner")

    scope = {**http_scope(), "method": "POST", "headers": [(b"content-length", b"1" * 5000)]}

    await ContentLengthLimitMiddleware(inner, 10)(scope, receive, send)

    assert ran == []
    assert sent[0]["status"] == 413


async def test_leading_zeros_do_not_count_toward_the_limit() -> None:
    sent: list[Message] = []

    async def send(message: Message) -> None:
        sent.append(message)

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    length = b"0" * 5000 + b"10"
    scope = {**http_scope(), "method": "POST", "headers": [(b"content-length", length)]}

    await ContentLengthLimitMiddleware(inner, 10)(scope, receive, send)

    assert sent[0]["status"] == 200
