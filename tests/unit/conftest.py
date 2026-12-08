import logging

import pytest

from app.bootstrap import runner
from app.bootstrap.context import StartupContext
from app.config import Settings
from tests.fakes import ContextFactory, FakeCluster, FakeOllama
from tests.logs import BOOTSTRAP


@pytest.fixture
def short_delays(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "RETRY_DELAY_SECONDS", 0.01)
    monkeypatch.setattr(runner, "MAX_RETRY_DELAY_SECONDS", 0.04)


@pytest.fixture
def short_timeout(environment: None) -> Settings:
    return Settings(
        opensearch_startup_timeout_seconds=0.2, embedding_model_deploy_timeout_seconds=0.3
    )


@pytest.fixture
def make_context(short_timeout: Settings, fake_ollama: FakeOllama) -> ContextFactory:
    def build(cluster: FakeCluster, embedding_model_id: str | None = None) -> StartupContext:
        return StartupContext(short_timeout, cluster.client, fake_ollama.client, embedding_model_id)

    return build


@pytest.fixture
def logs(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    caplog.set_level(logging.INFO, logger=BOOTSTRAP)
    return caplog
