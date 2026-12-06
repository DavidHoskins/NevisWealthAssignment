import httpx


def test_opensearch_cluster_health_is_green_or_yellow(opensearch_url: str) -> None:
    response = httpx.get(f"{opensearch_url}/_cluster/health")

    assert response.status_code == 200
    assert response.json()["status"] in {"green", "yellow"}


def test_ollama_lists_its_models(ollama_url: str) -> None:
    response = httpx.get(f"{ollama_url}/api/tags")

    assert response.status_code == 200
    assert "models" in response.json()
