import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator, Iterator
from typing import Any

import httpx
import pytest
import respx

from app.bootstrap.context import StartupContext
from app.bootstrap.ollama import PULL_PATH, TAGS_PATH, describe
from app.bootstrap.runner import StartupCheckError
from app.bootstrap.steps import summary_model
from app.bootstrap.steps.summary_model import ensure_summary_model
from app.config import Settings
from tests.fakes import FakeClusterFactory, tags
from tests.logs import BOOTSTRAP, messages

OLLAMA_URL = "http://ollama.invalid:11434"
MODEL = "qwen2.5:1.5b"
TOTAL = 986048512
LAYER = {"status": "pulling 183715c43589", "digest": "sha256:183715c4", "total": TOTAL}
PULL: list[dict[str, Any]] = [
    {"status": "pulling manifest"},
    LAYER,
    {**LAYER, "completed": TOTAL // 2},
    {**LAYER, "completed": TOTAL},
    {"status": "pulling 66b9ea09bd5b", "digest": "sha256:66b9ea09", "total": 68, "completed": 68},
    {"status": "verifying sha256 digest"},
    {"status": "writing manifest"},
    {"status": "success"},
]


def ndjson(*lines: dict[str, Any]) -> bytes:
    return b"".join(json.dumps(line).encode() + b"\n" for line in lines)


class PartialPull(httpx.AsyncByteStream):
    def __init__(self, *lines: dict[str, Any], error: Exception | None = None) -> None:
        self.lines = lines
        self.error = error

    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield ndjson(*self.lines)
        if self.error is not None:
            raise self.error
        await asyncio.Event().wait()


class SteppedClock:
    def __init__(self, step: float) -> None:
        self.step = step
        self.now = 0.0

    def monotonic(self) -> float:
        self.now += self.step
        return self.now


@pytest.fixture
def ollama_mock() -> Iterator[respx.MockRouter]:
    with respx.mock(base_url=OLLAMA_URL, assert_all_called=False) as router:
        yield router


@pytest.fixture
def tags_route(ollama_mock: respx.MockRouter) -> respx.Route:
    return ollama_mock.get(TAGS_PATH)


@pytest.fixture
def pull_route(ollama_mock: respx.MockRouter) -> respx.Route:
    return ollama_mock.post(PULL_PATH)


@pytest.fixture
async def ollama() -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(base_url=OLLAMA_URL) as client:
        yield client


@pytest.fixture
def context(
    environment: None, fake_cluster: FakeClusterFactory, ollama: httpx.AsyncClient
) -> StartupContext:
    return StartupContext(
        Settings(ollama_url=OLLAMA_URL), fake_cluster("green").client, ollama=ollama
    )


@pytest.fixture
def logs(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)
    return caplog


def listing(*names: str) -> httpx.Response:
    return httpx.Response(200, json=tags(*names))


def pull_lines(logs: pytest.LogCaptureFixture, model: str = MODEL) -> list[str]:
    prefix = f"Pulling {model}: "
    return [
        message.removeprefix(prefix) for message in messages(logs) if message.startswith(prefix)
    ]


async def test_a_listed_model_is_not_pulled(
    context: StartupContext,
    tags_route: respx.Route,
    pull_route: respx.Route,
    logs: pytest.LogCaptureFixture,
) -> None:
    tags_route.mock(return_value=listing("all-minilm:latest", MODEL))

    await ensure_summary_model(context)

    assert not pull_route.called
    assert tags_route.call_count == 1
    assert f"Found summary model {MODEL} in Ollama" in messages(logs)


async def test_a_model_listed_as_latest_is_not_pulled(
    context: StartupContext, tags_route: respx.Route, pull_route: respx.Route
) -> None:
    context.settings = Settings(ollama_url=OLLAMA_URL, summary_model="llama3.2")
    tags_route.mock(return_value=listing("llama3.2:latest"))

    await ensure_summary_model(context)

    assert not pull_route.called


async def test_a_missing_model_is_pulled_then_listed(
    context: StartupContext,
    tags_route: respx.Route,
    pull_route: respx.Route,
    logs: pytest.LogCaptureFixture,
) -> None:
    tags_route.mock(side_effect=[listing("all-minilm:latest"), listing("all-minilm:latest", MODEL)])
    pull_route.mock(return_value=httpx.Response(200, content=ndjson(*PULL)))

    await ensure_summary_model(context)

    assert pull_route.call_count == 1
    assert json.loads(pull_route.calls.last.request.content) == {"model": MODEL}
    assert tags_route.call_count == 2
    logged = messages(logs)
    assert f"Pulling summary model {MODEL} into Ollama (up to 900.0 s)" in logged
    assert logged[-1] == f"Pulled summary model {MODEL}"


async def test_blank_lines_in_the_pull_are_skipped(
    context: StartupContext, tags_route: respx.Route, pull_route: respx.Route
) -> None:
    tags_route.mock(side_effect=[listing(), listing(MODEL)])
    pull_route.mock(return_value=httpx.Response(200, content=b"\n" + ndjson(*PULL)))

    await ensure_summary_model(context)

    assert tags_route.call_count == 2


async def test_each_new_pull_status_is_logged_once(
    monkeypatch: pytest.MonkeyPatch,
    context: StartupContext,
    tags_route: respx.Route,
    pull_route: respx.Route,
    logs: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(summary_model, "PULL_LOG_INTERVAL_SECONDS", 1000.0)
    tags_route.mock(side_effect=[listing(), listing(MODEL)])
    pull_route.mock(return_value=httpx.Response(200, content=ndjson(*PULL)))

    await ensure_summary_model(context)

    assert pull_lines(logs) == [
        "pulling manifest",
        "pulling 183715c43589",
        "pulling 66b9ea09bd5b: 0 of 0 MB (100%)",
        "verifying sha256 digest",
        "writing manifest",
        "success",
    ]


async def test_layer_progress_is_logged_at_intervals(
    monkeypatch: pytest.MonkeyPatch,
    context: StartupContext,
    tags_route: respx.Route,
    pull_route: respx.Route,
    logs: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(summary_model, "PULL_LOG_INTERVAL_SECONDS", 0.0)
    tags_route.mock(side_effect=[listing(), listing(MODEL)])
    pull_route.mock(return_value=httpx.Response(200, content=ndjson(*PULL)))

    await ensure_summary_model(context)

    logged = pull_lines(logs)
    assert len(logged) == len(PULL)
    assert [line for line in logged if "of 986 MB" in line] == [
        "pulling 183715c43589: 493 of 986 MB (50%)",
        "pulling 183715c43589: 986 of 986 MB (100%)",
    ]


async def test_pull_progress_is_logged_every_interval_on_a_stepped_clock(
    monkeypatch: pytest.MonkeyPatch,
    context: StartupContext,
    tags_route: respx.Route,
    pull_route: respx.Route,
    logs: pytest.LogCaptureFixture,
) -> None:
    assert summary_model.PULL_LOG_INTERVAL_SECONDS == 10
    monkeypatch.setattr(summary_model, "time", SteppedClock(4.0))
    progress = [{**LAYER, "completed": TOTAL * step // 8} for step in range(1, 9)]
    tags_route.mock(side_effect=[listing(), listing(MODEL)])
    pull_route.mock(
        return_value=httpx.Response(
            200, content=ndjson({"status": "pulling manifest"}, *progress, {"status": "success"})
        )
    )

    await ensure_summary_model(context)

    assert pull_lines(logs) == [
        "pulling manifest",
        describe(progress[0]),
        describe(progress[3]),
        describe(progress[6]),
        "success",
    ]


async def test_the_pull_request_has_no_timeout_of_its_own(
    context: StartupContext, tags_route: respx.Route, pull_route: respx.Route
) -> None:
    tags_route.mock(side_effect=[listing(), listing(MODEL)])
    pull_route.mock(return_value=httpx.Response(200, content=ndjson(*PULL)))

    await ensure_summary_model(context)

    timeout = pull_route.calls.last.request.extensions["timeout"]
    assert set(timeout) == {"connect", "read", "write", "pool"}
    assert all(value is None for value in timeout.values())


async def test_an_unreachable_ollama_stops_startup_at_once(
    context: StartupContext, tags_route: respx.Route
) -> None:
    tags_route.mock(side_effect=httpx.ConnectError("Name or service not known"))

    with pytest.raises(StartupCheckError) as raised:
        await ensure_summary_model(context)

    message = str(raised.value)
    assert OLLAMA_URL in message
    assert "OLLAMA_URL" in message
    assert "ConnectError: Name or service not known" in message
    assert tags_route.call_count == 1


async def test_an_http_error_from_the_model_list_stops_startup(
    context: StartupContext, tags_route: respx.Route
) -> None:
    tags_route.mock(return_value=httpx.Response(500, text="boom"))

    with pytest.raises(StartupCheckError, match=r"failed to list its models: HTTPStatusError.*500"):
        await ensure_summary_model(context)

    assert tags_route.call_count == 1


async def test_an_error_line_in_the_pull_stops_startup(
    context: StartupContext, tags_route: respx.Route, pull_route: respx.Route
) -> None:
    tags_route.mock(return_value=listing())
    pull_route.mock(
        return_value=httpx.Response(
            200,
            content=ndjson(
                {"status": "pulling manifest"},
                {"error": "pull model manifest: file does not exist"},
            ),
        )
    )

    with pytest.raises(StartupCheckError) as raised:
        await ensure_summary_model(context)

    message = str(raised.value)
    assert f"failed to pull {MODEL}: pull model manifest: file does not exist" in message
    assert "SUMMARY_MODEL" in message
    assert tags_route.call_count == 1


async def test_a_refused_pull_stops_startup(
    context: StartupContext, tags_route: respx.Route, pull_route: respx.Route
) -> None:
    tags_route.mock(return_value=listing())
    pull_route.mock(return_value=httpx.Response(400, json={"error": "invalid model name"}))

    with pytest.raises(StartupCheckError) as raised:
        await ensure_summary_model(context)

    message = str(raised.value)
    assert f"refused to pull {MODEL}: HTTP 400" in message
    assert "invalid model name" in message
    assert "SUMMARY_MODEL" in message


async def test_a_pull_that_drops_the_connection_stops_startup(
    context: StartupContext, tags_route: respx.Route, pull_route: respx.Route
) -> None:
    tags_route.mock(return_value=listing())
    pull_route.mock(
        return_value=httpx.Response(
            200,
            stream=PartialPull(
                {"status": "pulling manifest"},
                {**LAYER, "completed": TOTAL // 2},
                error=httpx.ReadError("connection reset"),
            ),
        )
    )

    with pytest.raises(StartupCheckError) as raised:
        await ensure_summary_model(context)

    message = str(raised.value)
    assert "ReadError: connection reset" in message
    assert "last: pulling 183715c43589: 493 of 986 MB (50%)" in message


async def test_a_pull_that_ends_without_success_stops_startup(
    context: StartupContext, tags_route: respx.Route, pull_route: respx.Route
) -> None:
    tags_route.mock(return_value=listing())
    pull_route.mock(return_value=httpx.Response(200, content=ndjson(*PULL[:6])))

    with pytest.raises(StartupCheckError) as raised:
        await ensure_summary_model(context)

    message = str(raised.value)
    assert "before it reported success" in message
    assert "last: verifying sha256 digest" in message
    assert tags_route.call_count == 1


async def test_a_pull_that_does_not_finish_in_time_stops_startup(
    context: StartupContext, tags_route: respx.Route, pull_route: respx.Route
) -> None:
    context.settings = Settings(ollama_url=OLLAMA_URL, summary_model_pull_timeout_seconds=0.2)
    tags_route.mock(return_value=listing())
    pull_route.mock(
        return_value=httpx.Response(
            200, stream=PartialPull({"status": "pulling manifest"}, {**LAYER, "completed": 0})
        )
    )
    started = time.monotonic()

    with pytest.raises(StartupCheckError) as raised:
        await ensure_summary_model(context)

    assert time.monotonic() - started < 1
    message = str(raised.value)
    assert f"did not finish pulling {MODEL} within 0.2 s" in message
    assert "last: pulling 183715c43589: 0 of 986 MB (0%)" in message


async def test_a_pulled_model_that_is_still_not_listed_stops_startup(
    context: StartupContext, tags_route: respx.Route, pull_route: respx.Route
) -> None:
    tags_route.mock(return_value=listing("all-minilm:latest"))
    pull_route.mock(return_value=httpx.Response(200, content=ndjson(*PULL)))

    with pytest.raises(StartupCheckError, match=rf"pulling {MODEL} but doesn't list it"):
        await ensure_summary_model(context)

    assert tags_route.call_count == 2
