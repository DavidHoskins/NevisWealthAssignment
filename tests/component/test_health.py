import time
from collections.abc import Callable

import httpx
import pytest
from fastapi import FastAPI
from opensearchpy import ConnectionError as OpenSearchConnectionError

from app.api.errors import PROBLEM_JSON
from app.api.routes.health import Health, HealthProblem
from app.bootstrap.context import StartupContext
from app.config import Settings
from app.main import create_app
from tests.component.conftest import Lines
from tests.fakes import (
    DEPLOYED_MODEL_ID,
    HANG,
    FakeCluster,
    FakeClusterFactory,
    FakeOllama,
    Script,
)

pytestmark = pytest.mark.usefixtures("isolated_logging")

SetDeps = Callable[[str, str], None]


@pytest.fixture
def settings(environment: None, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("HEALTH_CHECK_TIMEOUT_SECONDS", "0.2")
    return Settings()


@pytest.fixture
def cluster(fake_cluster: FakeClusterFactory) -> FakeCluster:
    return fake_cluster("green")


@pytest.fixture
def ollama(fake_ollama: FakeOllama) -> FakeOllama:
    return fake_ollama


@pytest.fixture
def app(settings: Settings, cluster: FakeCluster, ollama: FakeOllama) -> FastAPI:
    app = create_app(settings)
    app.state.startup = StartupContext(settings, cluster.client, ollama.client, DEPLOYED_MODEL_ID)
    return app


@pytest.fixture
def deps(cluster: FakeCluster, ollama: FakeOllama) -> SetDeps:
    def set_deps(opensearch: str, ollama_status: str) -> None:
        if opensearch == "down":
            cluster.health_script = Script(["red"])
        if ollama_status == "down":
            ollama.status = 500

    return set_deps


@pytest.mark.parametrize(
    ("opensearch", "ollama_status"),
    [("up", "up"), ("down", "up"), ("up", "down"), ("down", "down")],
)
async def test_health_reports_each_combination(
    client: httpx.AsyncClient, deps: SetDeps, opensearch: str, ollama_status: str
) -> None:
    deps(opensearch, ollama_status)

    response = await client.get("/health")

    dependencies = {"opensearch": opensearch, "ollama": ollama_status}
    if opensearch == ollama_status == "up":
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        assert response.json() == {"status": "up", "dependencies": dependencies}
    else:
        assert response.status_code == 503
        assert response.headers["content-type"] == PROBLEM_JSON
        assert response.json() == {
            "type": "about:blank",
            "title": "Service Unavailable",
            "status": 503,
            "detail": "A dependency is down",
            "dependencies": dependencies,
        }
    assert response.headers["X-Request-ID"]


@pytest.mark.parametrize("hung", ["opensearch", "ollama"])
async def test_a_hung_dependency_reads_as_down_within_the_timeout(
    client: httpx.AsyncClient, cluster: FakeCluster, ollama: FakeOllama, hung: str
) -> None:
    if hung == "opensearch":
        cluster.health_script = Script([HANG])
    else:
        ollama.error = HANG
    start = time.monotonic()

    response = await client.get("/health")

    assert time.monotonic() - start < 1
    assert response.status_code == 503
    assert response.json()["dependencies"] == {
        name: "down" if name == hung else "up" for name in ("opensearch", "ollama")
    }


async def test_health_is_down_while_no_node_has_the_model_loaded(
    client: httpx.AsyncClient, cluster: FakeCluster
) -> None:
    cluster.ml.profile_script = Script([{}])

    response = await client.get("/health")

    assert response.status_code == 503
    assert response.json()["dependencies"] == {"opensearch": "down", "ollama": "up"}


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong-key"}], ids=["no-key", "wrong-key"])
async def test_health_needs_no_key(client: httpx.AsyncClient, headers: dict[str, str]) -> None:
    response = await client.get("/health", headers=headers)

    assert response.status_code == 200


async def test_the_body_names_no_host_version_or_error(
    client: httpx.AsyncClient, cluster: FakeCluster
) -> None:
    cluster.errors["cluster.health"] = OpenSearchConnectionError(
        "N/A", "Cannot connect to host opensearch.invalid:9200", None
    )

    response = await client.get("/health")

    assert response.status_code == 503
    assert "opensearch.invalid" not in response.text
    assert "ConnectionError" not in response.text


async def test_health_is_documented_in_openapi(client: httpx.AsyncClient) -> None:
    document = (await client.get("/openapi.json")).json()

    operation = document["paths"]["/health"]["get"]
    assert operation["tags"] == ["operations"]
    assert "security" not in operation
    responses = operation["responses"]
    assert responses["200"]["content"] == {
        "application/json": {"schema": {"$ref": f"#/components/schemas/{Health.__name__}"}}
    }
    assert responses["503"]["content"] == {
        PROBLEM_JSON: {"schema": {"$ref": f"#/components/schemas/{HealthProblem.__name__}"}}
    }
    assert "dependencies" in document["components"]["schemas"]["HealthProblem"]["required"]


async def test_only_a_failing_health_check_is_logged_at_info(
    client: httpx.AsyncClient, deps: SetDeps, logs: Lines
) -> None:
    await client.get("/health")
    assert [line for line in logs() if line["event"] == "Request handled"] == []

    deps("down", "up")
    response = await client.get("/health")

    lines = logs()
    [handled] = [line for line in lines if line["event"] == "Request handled"]
    assert handled["path"] == "/health"
    assert handled["status"] == 503
    [down] = [line for line in lines if line["event"] == "Dependency down"]
    assert down["level"] == "WARNING"
    assert down["dependency"] == "opensearch"
    assert down["request_id"] == handled["request_id"] == response.headers["X-Request-ID"]
