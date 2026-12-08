import logging
from itertools import islice

import pytest
from opensearchpy import NotFoundError, RequestError

from app.bootstrap.context import StartupContext
from app.bootstrap.runner import (
    NotReady,
    StartupCheckError,
    poll_until,
    request,
    retry_delays,
    run_startup_check,
)
from tests.fakes import ContextFactory, FakeClusterFactory, answer
from tests.logs import messages

pytestmark = pytest.mark.usefixtures("short_delays")


def test_retry_delays_double_up_to_the_maximum() -> None:
    assert list(islice(retry_delays(0.5, 5.0), 6)) == [0.5, 1.0, 2.0, 4.0, 5.0, 5.0]


async def test_run_startup_check_runs_the_steps_in_order_and_logs_that_it_passed(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    context = make_context(fake_cluster("green"))
    seen: list[tuple[str, StartupContext]] = []

    async def first(step_context: StartupContext) -> None:
        seen.append(("first", step_context))

    async def second(step_context: StartupContext) -> None:
        seen.append(("second", step_context))

    await run_startup_check(context, (first, second))

    assert seen == [("first", context), ("second", context)]
    assert messages(logs, logging.INFO)[-1] == "Startup check passed"


async def test_run_startup_check_stops_at_the_first_failing_step(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    context = make_context(fake_cluster("green"))
    called: list[str] = []

    async def failing(_: StartupContext) -> None:
        raise StartupCheckError("OpenSearch is down")

    async def never(_: StartupContext) -> None:
        called.append("never")

    with pytest.raises(StartupCheckError):
        await run_startup_check(context, (failing, never))

    assert called == []
    assert "Startup check passed" not in messages(logs, logging.INFO)


async def test_poll_until_returns_the_value_once_ready_logging_each_retry_at_the_given_level(
    logs: pytest.LogCaptureFixture,
) -> None:
    replies: list[int | NotReady] = [NotReady("RUNNING"), NotReady("RUNNING"), 42]

    async def check() -> int:
        reply = replies.pop(0)
        if isinstance(reply, NotReady):
            raise reply
        return reply

    value = await poll_until(
        check, subject="Register task", goal="complete", within=0.2, level=logging.INFO
    )

    assert value == 42
    first, second = messages(logs, logging.INFO)
    assert "Register task" in first
    assert "attempt 1" in first
    assert "RUNNING" in first
    assert "attempt 2" in second
    assert messages(logs, logging.WARNING) == []


@pytest.mark.parametrize("missing_ok", [False, True])
async def test_request_fails_on_a_404_unless_missing_ok(missing_ok: bool) -> None:
    call = answer(NotFoundError(404, "index_not_found_exception", {}))

    if missing_ok:
        assert await request("read it", call, missing_ok=True) is None
    else:
        with pytest.raises(StartupCheckError, match="HTTP 404"):
            await request("read it", call)


@pytest.mark.parametrize("exists_ok", [False, True])
async def test_request_fails_on_already_exists_unless_exists_ok(exists_ok: bool) -> None:
    call = answer(RequestError(400, "resource_already_exists_exception", {}))

    if exists_ok:
        assert await request("create it", call, exists_ok=True) is None
    else:
        with pytest.raises(StartupCheckError, match="HTTP 400"):
            await request("create it", call)
