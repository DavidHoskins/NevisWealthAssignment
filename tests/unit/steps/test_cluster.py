import logging
import re
import time

import pytest
from opensearchpy import (
    AuthenticationException,
    AuthorizationException,
    NotFoundError,
    RequestError,
    TransportError,
)
from opensearchpy import ConnectionError as OpenSearchConnectionError

from app.bootstrap.runner import StartupCheckError
from app.bootstrap.steps.cluster import (
    AUTO_CREATE_SETTING,
    ML_NODE_SETTING,
    ensure_auto_create_setting,
    ensure_cluster_settings,
    ensure_ml_node_setting,
    wait_for_cluster_health,
)
from tests.fakes import HANG, ContextFactory, FakeClusterFactory
from tests.logs import messages, records

pytestmark = pytest.mark.usefixtures("short_delays")

EXPECTED = "-client-emails*,-clients*,-documents*,+*"


def delays(caplog: pytest.LogCaptureFixture) -> list[object]:
    return [
        record.args[2]
        for record in records(caplog, logging.WARNING)
        if isinstance(record.args, tuple)
    ]


def unreachable() -> OpenSearchConnectionError:
    return OpenSearchConnectionError("N/A", "refused", None)


@pytest.mark.parametrize("status", ["yellow", "green"])
async def test_wait_for_cluster_health_passes_at_once_on_a_ready_cluster(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    logs: pytest.LogCaptureFixture,
    status: str,
) -> None:
    cluster = fake_cluster(status)

    await wait_for_cluster_health(make_context(cluster))

    assert cluster.calls == 1
    assert messages(logs, logging.WARNING) == []
    assert messages(logs, logging.INFO)[-1] == f"OpenSearch cluster is {status}"


async def test_wait_for_cluster_health_retries_until_the_cluster_is_ready(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    error = unreachable()
    cluster = fake_cluster(error, "red", "yellow")

    await wait_for_cluster_health(make_context(cluster))

    assert cluster.calls == 3
    first, second = messages(logs, logging.WARNING)
    assert first == f"OpenSearch not ready (attempt 1, {error}); retrying in 0.0 s"
    assert "attempt 2" in second
    assert "red" in second
    assert "yellow" in messages(logs, logging.INFO)[-1]
    assert delays(logs) == [0.01, 0.02]


async def test_wait_for_cluster_health_retries_a_server_error_until_the_cluster_is_ready(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster(TransportError(503, "master_not_discovered_exception", {}), "green")

    await wait_for_cluster_health(make_context(cluster))

    assert cluster.calls == 2
    [warning] = messages(logs, logging.WARNING)
    assert "503" in warning
    assert "green" in messages(logs, logging.INFO)[-1]


@pytest.mark.parametrize(
    "error",
    [
        RequestError(400, "bad_request", {}),
        AuthenticationException(401, "unauthorized", {}),
        AuthorizationException(403, "forbidden", {}),
        NotFoundError(404, "not_found", {}),
    ],
    ids=["400", "401", "403", "404"],
)
async def test_a_client_error_fails_at_once_without_retrying(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    logs: pytest.LogCaptureFixture,
    error: TransportError,
) -> None:
    cluster = fake_cluster(error)

    with pytest.raises(StartupCheckError, match=rf"OpenSearch.*{error.status_code}") as raised:
        await wait_for_cluster_health(make_context(cluster))

    assert raised.value.__cause__ is error
    assert cluster.calls == 1
    assert messages(logs, logging.WARNING) == []


@pytest.mark.parametrize(
    ("reply", "reason"),
    [("red", "cluster status red"), (unreachable(), str(unreachable()))],
    ids=["red", "unreachable"],
)
async def test_startup_fails_after_logged_retries_when_the_cluster_never_becomes_ready(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    logs: pytest.LogCaptureFixture,
    reply: object,
    reason: str,
) -> None:
    cluster = fake_cluster(reply)

    with pytest.raises(StartupCheckError, match="OpenSearch") as raised:
        await wait_for_cluster_health(make_context(cluster))

    assert f"({cluster.calls} attempts, last: {reason})" in str(raised.value)
    assert cluster.calls >= 4
    assert len(messages(logs, logging.WARNING)) == cluster.calls
    slept = delays(logs)
    assert slept[:4] == [0.01, 0.02, 0.04, 0.04]
    assert set(slept[3:]) == {0.04}


async def test_a_health_request_that_hangs_is_bounded_by_the_timeout(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster(HANG)
    started = time.monotonic()

    with pytest.raises(StartupCheckError, match="OpenSearch"):
        await wait_for_cluster_health(make_context(cluster))

    assert time.monotonic() - started < 1
    assert cluster.calls == 1


async def test_an_unexpected_error_is_not_retried(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster(ValueError("boom"))

    with pytest.raises(ValueError, match="boom"):
        await wait_for_cluster_health(make_context(cluster))

    assert cluster.calls == 1


async def test_the_ml_setting_is_set_when_missing(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}

    await ensure_ml_node_setting(make_context(cluster))

    assert cluster.settings_writes == [{"persistent": {ML_NODE_SETTING: False}}]
    assert any(
        ML_NODE_SETTING in message and message.startswith("Set")
        for message in messages(logs, logging.INFO)
    )


@pytest.mark.parametrize("scope", ["persistent", "transient"])
async def test_the_ml_setting_already_false_is_not_written(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    logs: pytest.LogCaptureFixture,
    scope: str,
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}
    cluster.settings[scope][ML_NODE_SETTING] = "false"

    await ensure_ml_node_setting(make_context(cluster))

    assert cluster.settings_writes == []
    assert any(
        ML_NODE_SETTING in message and "already false" in message
        for message in messages(logs, logging.INFO)
    )


@pytest.mark.parametrize(
    "settings",
    [
        {"persistent": {ML_NODE_SETTING: "true"}, "transient": {}},
        {"persistent": {}, "transient": {ML_NODE_SETTING: "true"}},
        {"persistent": {ML_NODE_SETTING: "false"}, "transient": {ML_NODE_SETTING: "true"}},
    ],
    ids=["persistent", "transient", "transient-over-persistent"],
)
async def test_the_ml_setting_set_to_true_stops_startup(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    settings: dict[str, dict[str, str]],
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = settings

    with pytest.raises(StartupCheckError, match=re.escape(ML_NODE_SETTING)):
        await ensure_ml_node_setting(make_context(cluster))

    assert cluster.settings_writes == []


async def test_an_opensearch_error_while_reading_the_setting_stops_startup(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    error = TransportError(500, "internal_server_error", {})
    cluster.errors["cluster.get_settings"] = error

    with pytest.raises(StartupCheckError, match=r"read the cluster settings.*500") as raised:
        await ensure_ml_node_setting(make_context(cluster))

    assert raised.value.__cause__ is error


async def test_the_auto_create_setting_is_set_when_missing(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory, logs: pytest.LogCaptureFixture
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}

    await ensure_auto_create_setting(make_context(cluster))

    assert cluster.settings_writes == [{"persistent": {AUTO_CREATE_SETTING: EXPECTED}}]
    assert f"Set cluster setting {AUTO_CREATE_SETTING} to {EXPECTED}" in messages(
        logs, logging.INFO
    )


@pytest.mark.parametrize("scope", ["persistent", "transient"])
async def test_the_auto_create_setting_already_expected_is_not_written(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    logs: pytest.LogCaptureFixture,
    scope: str,
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}
    cluster.settings[scope][AUTO_CREATE_SETTING] = EXPECTED

    await ensure_auto_create_setting(make_context(cluster))

    assert cluster.settings_writes == []
    assert f"Cluster setting {AUTO_CREATE_SETTING} is already {EXPECTED}" in messages(
        logs, logging.INFO
    )


@pytest.mark.parametrize(
    ("scope", "old"),
    [
        ("persistent", "-client-emails*,+*"),
        ("transient", "-documents*,+*"),
        ("persistent", "+*"),
        ("persistent", "-client-emails*,-documents*,+*"),
        ("transient", "-documents*,-client-emails*,+*"),
    ],
    ids=[
        "persistent-older-list",
        "transient-older-list",
        "persistent-allow-all",
        "persistent-0018-list",
        "transient-reordered-subset",
    ],
)
async def test_an_older_app_list_is_rewritten_in_its_scope_and_logged(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    logs: pytest.LogCaptureFixture,
    scope: str,
    old: str,
) -> None:
    cluster = fake_cluster("green")
    other = "transient" if scope == "persistent" else "persistent"
    cluster.settings = {scope: {AUTO_CREATE_SETTING: old}, other: {}}

    await ensure_auto_create_setting(make_context(cluster))

    assert cluster.settings_writes == [{scope: {AUTO_CREATE_SETTING: EXPECTED}}]
    assert cluster.settings[scope] == {AUTO_CREATE_SETTING: EXPECTED}
    assert cluster.settings[other] == {}
    assert (
        f"Rewrote cluster setting {AUTO_CREATE_SETTING} ({scope}) from {old} to {EXPECTED}"
        in messages(logs, logging.INFO)
    )


@pytest.mark.parametrize(
    ("scope", "found", "unknown"),
    [
        ("persistent", "-client-emails*,-clients*,-documents*,-notes*,+*", ["-notes*"]),
        ("transient", "-documents*,-notes*,-archive*,+*", ["-archive*", "-notes*"]),
    ],
    ids=["newer-build", "unknown-and-missing"],
)
async def test_an_app_list_with_entries_this_build_does_not_know_stops_startup(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    scope: str,
    found: str,
    unknown: list[str],
) -> None:
    cluster = fake_cluster("green")
    other = "transient" if scope == "persistent" else "persistent"
    cluster.settings = {scope: {AUTO_CREATE_SETTING: found}, other: {}}

    with pytest.raises(StartupCheckError) as raised:
        await ensure_auto_create_setting(make_context(cluster))

    message = str(raised.value)
    assert AUTO_CREATE_SETTING in message
    assert found in message
    assert all(entry in message for entry in unknown)
    assert EXPECTED in message
    assert cluster.settings_writes == []
    assert cluster.settings[scope] == {AUTO_CREATE_SETTING: found}


@pytest.mark.parametrize(
    ("settings", "found"),
    [
        ({"persistent": {AUTO_CREATE_SETTING: "true"}, "transient": {}}, "true"),
        ({"persistent": {}, "transient": {AUTO_CREATE_SETTING: "false"}}, "false"),
        (
            {"persistent": {AUTO_CREATE_SETTING: "-documents*,+logs-*"}, "transient": {}},
            "-documents*,+logs-*",
        ),
        (
            {"persistent": {AUTO_CREATE_SETTING: "+*,-documents*"}, "transient": {}},
            "+*,-documents*",
        ),
        ({"persistent": {AUTO_CREATE_SETTING: "-documents*"}, "transient": {}}, "-documents*"),
        (
            {
                "persistent": {AUTO_CREATE_SETTING: EXPECTED},
                "transient": {AUTO_CREATE_SETTING: "true"},
            },
            "true",
        ),
    ],
    ids=[
        "persistent-true",
        "transient-false",
        "foreign-allow",
        "allow-first",
        "no-final-allow",
        "transient-over-persistent",
    ],
)
async def test_another_auto_create_setting_stops_startup(
    fake_cluster: FakeClusterFactory,
    make_context: ContextFactory,
    settings: dict[str, dict[str, str]],
    found: str,
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = settings

    with pytest.raises(StartupCheckError) as raised:
        await ensure_auto_create_setting(make_context(cluster))

    message = str(raised.value)
    assert AUTO_CREATE_SETTING in message
    assert f"is {found};" in message
    assert EXPECTED in message
    assert cluster.settings_writes == []


async def test_the_cluster_settings_step_sets_both_settings_when_missing(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    cluster = fake_cluster("green")
    cluster.settings = {"persistent": {}, "transient": {}}

    await ensure_cluster_settings(make_context(cluster))

    assert cluster.settings_writes == [
        {"persistent": {ML_NODE_SETTING: False}},
        {"persistent": {AUTO_CREATE_SETTING: EXPECTED}},
    ]
