import httpx

OPEN_OPERATIONS = {("/health", "get")}
KEYED: list[dict[str, list[str]]] = [{"ApiKey": []}]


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


async def test_the_app_has_the_health_client_and_search_routes(client: httpx.AsyncClient) -> None:
    document = (await client.get("/openapi.json")).json()

    assert {path: list(item) for path, item in document["paths"].items()} == {
        "/health": ["get"],
        "/clients": ["post"],
        "/clients/{client_id}/documents": ["post"],
        "/search": ["get"],
    }
    assert set(document["components"]["securitySchemes"]) == {"ApiKey"}


async def test_every_operation_but_the_open_ones_needs_the_api_key(
    client: httpx.AsyncClient,
) -> None:
    document = (await client.get("/openapi.json")).json()
    operations = {
        (path, method): operation
        for path, item in document["paths"].items()
        for method, operation in item.items()
    }

    assert set(operations) >= OPEN_OPERATIONS
    for key, operation in operations.items():
        expected = None if key in OPEN_OPERATIONS else KEYED
        assert operation.get("security") == expected, key
