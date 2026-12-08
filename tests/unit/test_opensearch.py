import asyncio
import logging
import socket
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from opensearchpy import ConnectionError, ConnectionTimeout, TransportError

from app.bootstrap.opensearch import build_opensearch
from app.config import Settings

Handler = Callable[[web.Request], Awaitable[web.StreamResponse]]
SettingsFor = Callable[..., Settings]
UNAVAILABLE = {"error": {"type": "unavailable", "reason": "busy"}, "status": 503}


@pytest.fixture
def settings_for(environment: None, monkeypatch: pytest.MonkeyPatch) -> SettingsFor:
    def build(url: str, timeout: float = 15) -> Settings:
        monkeypatch.setenv("OPENSEARCH_URL", url)
        monkeypatch.setenv("OPENSEARCH_REQUEST_TIMEOUT_SECONDS", str(timeout))
        return Settings()

    return build


@asynccontextmanager
async def serve(handler: Handler) -> AsyncIterator[str]:
    app = web.Application()
    app.router.add_get("/{tail:.*}", handler)
    async with TestServer(app, host="127.0.0.1") as server:
        yield str(server.make_url("")).rstrip("/")


def closed_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port: int = listener.getsockname()[1]
    return port


def opensearch_warnings(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [
        record
        for record in caplog.records
        if record.name == "opensearch" and record.levelno == logging.WARNING
    ]


def test_the_client_has_no_retries_the_configured_timeout_and_url(
    settings_for: SettingsFor,
) -> None:
    transport = build_opensearch(settings_for("http://search.example:9201", 7.5)).transport

    assert transport.max_retries == 0
    assert transport.retry_on_timeout is False
    assert transport.kwargs == {"timeout": 7.5}
    assert transport.hosts == [{"host": "search.example", "port": 9201}]


async def test_a_503_fails_at_once_after_one_request(
    settings_for: SettingsFor, caplog: pytest.LogCaptureFixture
) -> None:
    seen: list[str] = []

    async def answer(request: web.Request) -> web.Response:
        seen.append(request.path)
        if len(seen) == 1:
            return web.json_response(UNAVAILABLE, status=503)
        return web.json_response({"status": "green"})

    caplog.set_level(logging.WARNING, logger="opensearch")
    async with serve(answer) as url, build_opensearch(settings_for(url)) as client:
        with pytest.raises(TransportError) as caught:
            await client.cluster.health()

    assert caught.value.status_code == 503
    assert seen == ["/_cluster/health"]
    assert len(opensearch_warnings(caplog)) == 1


async def test_a_refused_connection_fails_at_once_and_is_logged_once(
    settings_for: SettingsFor, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING, logger="opensearch")
    url = f"http://127.0.0.1:{closed_port()}"

    async with build_opensearch(settings_for(url)) as client:
        with pytest.raises(ConnectionError) as caught:
            await client.cluster.health()

    assert not isinstance(caught.value, ConnectionTimeout)
    assert len(opensearch_warnings(caplog)) == 1


async def test_a_request_slower_than_the_timeout_ends_after_one_try(
    settings_for: SettingsFor,
) -> None:
    seen: list[str] = []

    async def answer(request: web.Request) -> web.Response:
        seen.append(request.path)
        await asyncio.sleep(1)
        return web.json_response({"status": "green"})

    async with serve(answer) as url, build_opensearch(settings_for(url, 0.1)) as client:
        with pytest.raises(ConnectionTimeout):
            await client.cluster.health()

    assert seen == ["/_cluster/health"]
