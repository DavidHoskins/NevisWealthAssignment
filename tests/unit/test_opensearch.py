import asyncio
import logging

import pytest
from aiohttp import web
from opensearchpy import ConnectionError, ConnectionTimeout, TransportError

from app.bootstrap.opensearch import build_opensearch
from tests.unit.loopback import SettingsFor, closed_port, serve

UNAVAILABLE = {"error": {"type": "unavailable", "reason": "busy"}, "status": 503}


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


async def test_a_dropped_connection_is_not_resent(settings_for: SettingsFor) -> None:
    seen: list[str] = []

    async def answer(request: web.Request) -> web.Response:
        seen.append(request.method)
        if len(seen) == 1:
            assert request.transport is not None
            request.transport.abort()
        return web.json_response({"result": "created"})

    async with serve(answer) as url, build_opensearch(settings_for(url)) as client:
        with pytest.raises(ConnectionError) as caught:
            await client.index(index="i", id="k", body={})

    assert seen == ["PUT"]
    assert not isinstance(caught.value, ConnectionTimeout)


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
