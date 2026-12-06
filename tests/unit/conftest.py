import asyncio
from collections.abc import Callable, Sequence

import pytest
from opensearchpy import AsyncOpenSearch

HANG = object()


class FakeCluster:
    def __init__(self, client: AsyncOpenSearch, replies: Sequence[object]) -> None:
        self.client = client
        self.replies = replies
        self.calls = 0
        self.closed = False

    async def health(self, **_: object) -> dict[str, str]:
        reply = self.replies[min(self.calls, len(self.replies) - 1)]
        self.calls += 1
        if reply is HANG:
            await asyncio.Event().wait()
        if isinstance(reply, BaseException):
            raise reply
        return {"status": str(reply)}

    async def close(self) -> None:
        self.closed = True


FakeClusterFactory = Callable[..., FakeCluster]


@pytest.fixture
def fake_cluster(monkeypatch: pytest.MonkeyPatch) -> FakeClusterFactory:
    def build(*replies: object) -> FakeCluster:
        client = AsyncOpenSearch(hosts=["http://opensearch.invalid:9200"])
        cluster = FakeCluster(client, replies)
        monkeypatch.setattr(client.cluster, "health", cluster.health)
        monkeypatch.setattr(client, "close", cluster.close)
        return cluster

    return build
