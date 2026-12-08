import copy
import logging
from typing import Any

import pytest

from app.bootstrap.context import StartupContext
from app.bootstrap.embedding import EmbeddingModel
from app.bootstrap.runner import StartupCheckError
from app.bootstrap.steps.cluster import (
    AUTO_CREATE_SETTING,
    ML_NODE_SETTING,
    PRIVATE_IP_SETTING,
    TRUSTED_ENDPOINTS_SETTING,
    ensure_cluster_settings,
    ensure_private_ip_setting,
    ensure_trusted_endpoint_setting,
    trusted_endpoint_pattern,
)
from app.config import Settings
from tests.fakes import FakeCluster, FakeClusterFactory, FakeOllama
from tests.logs import messages

DEFAULT_LIST = [r"^https://api\.openai\.com/.*$", r"^https://api\.cohere\.ai/.*$"]
PATTERN = "^http://ollama:11434/v1/embeddings$"
AUTO_CREATE = "-client-emails*,-clients*,-documents*,+*"


class ClusterSettings:
    def __init__(self, persistent: dict[str, Any] | None = None) -> None:
        self.scopes: dict[str, dict[str, Any]] = {
            "persistent": {ML_NODE_SETTING: "false", AUTO_CREATE_SETTING: AUTO_CREATE}
            | (persistent or {}),
            "transient": {},
        }
        self.reads: list[dict[str, str]] = []
        self.writes: list[dict[str, Any]] = []

    async def get_settings(self, *, params: dict[str, str], **_: object) -> dict[str, Any]:
        self.reads.append(params)
        body = copy.deepcopy(self.scopes)
        if params.get("include_defaults") == "true":
            body["defaults"] = {
                TRUSTED_ENDPOINTS_SETTING: list(DEFAULT_LIST),
                PRIVATE_IP_SETTING: "false",
                ML_NODE_SETTING: "true",
            }
        return body

    async def put_settings(self, *, body: dict[str, Any], **_: object) -> dict[str, bool]:
        self.writes.append(copy.deepcopy(body))
        for scope, values in body.items():
            for name, value in values.items():
                self.scopes[scope][name] = value if isinstance(value, list) else str(value).lower()
        return {"acknowledged": True}


@pytest.fixture
def make_cluster(fake_cluster: FakeClusterFactory, monkeypatch: pytest.MonkeyPatch) -> Any:
    def build(store: ClusterSettings) -> FakeCluster:
        cluster = fake_cluster("green")
        monkeypatch.setattr(cluster.client.cluster, "get_settings", store.get_settings)
        monkeypatch.setattr(cluster.client.cluster, "put_settings", store.put_settings)
        return cluster

    return build


def context_for(
    cluster: FakeCluster, ollama: FakeOllama, model: EmbeddingModel = "bge-m3", **overrides: Any
) -> StartupContext:
    return StartupContext(
        Settings(embedding_model=model, **overrides), cluster.client, ollama.client
    )


def test_the_pattern_matches_only_the_embeddings_url_of_ollama(environment: None) -> None:
    assert trusted_endpoint_pattern(Settings()) == PATTERN
    assert (
        trusted_endpoint_pattern(Settings(ollama_url="http://embed.internal:8080/"))
        == r"^http://embed\.internal:8080/v1/embeddings$"
    )


async def test_with_bge_m3_both_settings_are_written_after_the_existing_ones(
    environment: None, make_cluster: Any, fake_ollama: FakeOllama, logs: pytest.LogCaptureFixture
) -> None:
    store = ClusterSettings()
    store.scopes["persistent"] = {}

    await ensure_cluster_settings(context_for(make_cluster(store), fake_ollama))

    assert store.writes == [
        {"persistent": {ML_NODE_SETTING: False}},
        {"persistent": {AUTO_CREATE_SETTING: AUTO_CREATE}},
        {"persistent": {TRUSTED_ENDPOINTS_SETTING: [*DEFAULT_LIST, PATTERN]}},
        {"persistent": {PRIVATE_IP_SETTING: True}},
    ]
    assert {"flat_settings": "true", "include_defaults": "true"} in store.reads
    info = messages(logs, logging.INFO)
    assert f"Added {PATTERN} to cluster setting {TRUSTED_ENDPOINTS_SETTING} (persistent)" in info
    assert f"Set cluster setting {PRIVATE_IP_SETTING} to true" in info


async def test_with_minilm_neither_setting_is_read_or_written(
    environment: None, make_cluster: Any, fake_ollama: FakeOllama
) -> None:
    store = ClusterSettings()

    await ensure_cluster_settings(context_for(make_cluster(store), fake_ollama, "minilm"))

    assert store.writes == []
    assert all("include_defaults" not in params for params in store.reads)


async def test_a_list_that_already_holds_the_pattern_is_left_alone(
    environment: None, make_cluster: Any, fake_ollama: FakeOllama, logs: pytest.LogCaptureFixture
) -> None:
    store = ClusterSettings({TRUSTED_ENDPOINTS_SETTING: [*DEFAULT_LIST, PATTERN]})

    await ensure_trusted_endpoint_setting(context_for(make_cluster(store), fake_ollama))

    assert store.writes == []
    assert f"Cluster setting {TRUSTED_ENDPOINTS_SETTING} already holds {PATTERN}" in messages(
        logs, logging.INFO
    )


@pytest.mark.parametrize("scope", ["persistent", "transient"])
async def test_a_list_set_by_someone_else_keeps_every_entry_in_its_scope(
    environment: None, make_cluster: Any, fake_ollama: FakeOllama, scope: str
) -> None:
    custom = [r"^https://models\.example\.com/.*$"]
    store = ClusterSettings()
    store.scopes[scope][TRUSTED_ENDPOINTS_SETTING] = list(custom)

    await ensure_trusted_endpoint_setting(context_for(make_cluster(store), fake_ollama))

    assert store.writes == [{scope: {TRUSTED_ENDPOINTS_SETTING: [*custom, PATTERN]}}]


async def test_a_single_pattern_set_as_text_is_kept_as_the_first_entry(
    environment: None, make_cluster: Any, fake_ollama: FakeOllama
) -> None:
    store = ClusterSettings({TRUSTED_ENDPOINTS_SETTING: r"^https://models\.example\.com/.*$"})

    await ensure_trusted_endpoint_setting(context_for(make_cluster(store), fake_ollama))

    assert store.writes == [
        {"persistent": {TRUSTED_ENDPOINTS_SETTING: [r"^https://models\.example\.com/.*$", PATTERN]}}
    ]


async def test_private_ips_already_allowed_are_left_alone(
    environment: None, make_cluster: Any, fake_ollama: FakeOllama
) -> None:
    store = ClusterSettings({PRIVATE_IP_SETTING: "true"})

    await ensure_private_ip_setting(context_for(make_cluster(store), fake_ollama))

    assert store.writes == []


@pytest.mark.parametrize("scope", ["persistent", "transient"])
async def test_private_ips_refused_by_someone_else_stop_startup(
    environment: None, make_cluster: Any, fake_ollama: FakeOllama, scope: str
) -> None:
    store = ClusterSettings()
    store.scopes[scope][PRIVATE_IP_SETTING] = "false"

    with pytest.raises(StartupCheckError) as raised:
        await ensure_private_ip_setting(context_for(make_cluster(store), fake_ollama))

    message = str(raised.value)
    assert PRIVATE_IP_SETTING in message
    assert "expected true" in message
    assert "Ollama" in message
    assert store.writes == []
