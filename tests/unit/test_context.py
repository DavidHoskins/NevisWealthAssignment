from typing import Any

import pytest

from app.bootstrap.context import StartupContext
from app.config import Settings
from tests.fakes import ContextFactory, FakeClusterFactory


def test_the_context_needs_an_ollama_client(
    settings: Settings, fake_cluster: FakeClusterFactory
) -> None:
    build: Any = StartupContext

    with pytest.raises(TypeError, match="ollama"):
        build(settings, fake_cluster("green").client)


def test_the_context_has_no_model_id_until_the_embedding_model_step_sets_it(
    fake_cluster: FakeClusterFactory, make_context: ContextFactory
) -> None:
    assert make_context(fake_cluster("green")).embedding_model_id is None
