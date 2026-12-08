import httpx


async def test_openapi_document_is_served(client: httpx.AsyncClient) -> None:
    response = await client.get("/openapi.json")

    assert response.status_code == 200
    document = response.json()
    assert document["openapi"].startswith("3.")
    assert "info" in document
    assert "paths" in document


async def test_swagger_ui_is_served(client: httpx.AsyncClient) -> None:
    response = await client.get("/docs")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


async def test_unknown_path_returns_404(client: httpx.AsyncClient) -> None:
    response = await client.get("/no-such-path")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


async def test_the_app_has_only_the_health_route(client: httpx.AsyncClient) -> None:
    document = (await client.get("/openapi.json")).json()

    assert list(document["paths"]) == ["/health"]
    assert "securitySchemes" not in document.get("components", {})
