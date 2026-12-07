import pytest
from opensearchpy import AsyncOpenSearch

from tests.unit.fakes import FakeCluster, FakeClusterFactory


@pytest.fixture
def fake_cluster(monkeypatch: pytest.MonkeyPatch) -> FakeClusterFactory:
    def build(*replies: object) -> FakeCluster:
        client = AsyncOpenSearch(hosts=["http://opensearch.invalid:9200"])
        cluster = FakeCluster(client, replies)
        monkeypatch.setattr(client.cluster, "health", cluster.health)
        monkeypatch.setattr(client.cluster, "get_settings", cluster.get_settings)
        monkeypatch.setattr(client.cluster, "put_settings", cluster.put_settings)
        for method in ("search_models", "register_model", "deploy_model", "get_task", "get_model"):
            monkeypatch.setattr(client.plugins.ml, method, getattr(cluster.ml, method))
        monkeypatch.setattr(client.ingest, "get_pipeline", cluster.ingest.get)
        monkeypatch.setattr(client.ingest, "put_pipeline", cluster.ingest.put)
        monkeypatch.setattr(client.search_pipeline, "get", cluster.search_pipeline.get)
        monkeypatch.setattr(client.search_pipeline, "put", cluster.search_pipeline.put)
        monkeypatch.setattr(client.indices, "get", cluster.indices.get)
        monkeypatch.setattr(client.indices, "create", cluster.indices.create)
        monkeypatch.setattr(client, "close", cluster.close)
        return cluster

    return build
