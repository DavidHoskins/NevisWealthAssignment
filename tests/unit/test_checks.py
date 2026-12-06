import logging
import time
from itertools import islice

import pytest
from opensearchpy import ConnectionError as OpenSearchConnectionError

from app.bootstrap import checks
from app.bootstrap.checks import (
    StartupCheckError,
    StartupContext,
    retry_delays,
    run_startup_check,
    wait_for_cluster_health,
)
from app.config import Settings
from tests.unit.conftest import HANG, FakeClusterFactory

LOGGER = "app.bootstrap.checks"


@pytest.fixture(autouse=True)
def short_delays(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(checks, "RETRY_DELAY_SECONDS", 0.01)
    monkeypatch.setattr(checks, "MAX_RETRY_DELAY_SECONDS", 0.02)


@pytest.fixture
def short_timeout(empty_environment: None) -> Settings:
    return Settings(opensearch_startup_timeout_seconds=0.2)


@pytest.fixture
def logs(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    caplog.set_level(logging.INFO, logger=LOGGER)
    return caplog


def records(caplog: pytest.LogCaptureFixture, level: int) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.name == LOGGER and record.levelno == level
    ]


def unreachable() -> OpenSearchConnectionError:
    return OpenSearchConnectionError("N/A", "refused", None)


def test_retry_delays_double_up_to_the_maximum() -> None:
    assert list(islice(retry_delays(0.5, 5.0), 6)) == [0.5, 1.0, 2.0, 4.0, 5.0, 5.0]


@pytest.mark.parametrize("status", ["yellow", "green"])
async def test_wait_for_cluster_health_passes_at_once_on_a_ready_cluster(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    status: str,
) -> None:
    cluster = fake_cluster(status)

    await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert cluster.calls == 1
    assert records(logs, logging.WARNING) == []
    assert any(status in message for message in records(logs, logging.INFO))


async def test_wait_for_cluster_health_retries_until_the_cluster_is_ready(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster(unreachable(), "red", "yellow")

    await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert cluster.calls == 3
    first, second = records(logs, logging.WARNING)
    assert "attempt 1" in first
    assert "ConnectionError" in first
    assert "attempt 2" in second
    assert "red" in second
    assert "yellow" in records(logs, logging.INFO)[-1]


@pytest.mark.parametrize("reply", ["red", unreachable()], ids=["red", "unreachable"])
async def test_startup_fails_after_logged_retries_when_the_cluster_never_becomes_ready(
    fake_cluster: FakeClusterFactory,
    short_timeout: Settings,
    logs: pytest.LogCaptureFixture,
    reply: object,
) -> None:
    cluster = fake_cluster(reply)

    with pytest.raises(StartupCheckError, match="OpenSearch"):
        await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert cluster.calls >= 2
    assert len(records(logs, logging.WARNING)) == cluster.calls


async def test_a_health_request_that_hangs_is_bounded_by_the_timeout(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster(HANG)
    started = time.monotonic()

    with pytest.raises(StartupCheckError, match="OpenSearch"):
        await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert time.monotonic() - started < 1
    assert cluster.calls == 1


async def test_an_unexpected_error_is_not_retried(
    fake_cluster: FakeClusterFactory, short_timeout: Settings
) -> None:
    cluster = fake_cluster(ValueError("boom"))

    with pytest.raises(ValueError, match="boom"):
        await wait_for_cluster_health(StartupContext(short_timeout, cluster.client))

    assert cluster.calls == 1


async def test_run_startup_check_runs_the_steps_in_order_and_logs_that_it_passed(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    context = StartupContext(short_timeout, fake_cluster("green").client)
    seen: list[tuple[str, StartupContext]] = []

    async def first(step_context: StartupContext) -> None:
        seen.append(("first", step_context))

    async def second(step_context: StartupContext) -> None:
        seen.append(("second", step_context))

    await run_startup_check(context, (first, second))

    assert seen == [("first", context), ("second", context)]
    assert records(logs, logging.INFO)[-1] == "Startup check passed"


async def test_run_startup_check_stops_at_the_first_failing_step(
    fake_cluster: FakeClusterFactory, short_timeout: Settings, logs: pytest.LogCaptureFixture
) -> None:
    context = StartupContext(short_timeout, fake_cluster("green").client)
    called: list[str] = []

    async def failing(_: StartupContext) -> None:
        raise StartupCheckError("OpenSearch is down")

    async def never(_: StartupContext) -> None:
        called.append("never")

    with pytest.raises(StartupCheckError):
        await run_startup_check(context, (failing, never))

    assert called == []
    assert "Startup check passed" not in records(logs, logging.INFO)


def test_cluster_health_is_the_first_step() -> None:
    assert checks.STEPS[0] is checks.wait_for_cluster_health
