import httpx

OPEN_OPERATIONS = {("/health", "get")}
KEYED: list[dict[str, list[str]]] = [{"ApiKey": []}]
SUMMARIES = {
    ("/clients", "post"): "Create a client",
    ("/clients/{client_id}/documents", "post"): "Upload a document for a client",
    ("/search", "get"): "Search clients and documents",
}


async def test_openapi_document_is_served(client: httpx.AsyncClient) -> None:
    response = await client.get("/openapi.json")

    assert response.status_code == 200
    document = response.json()
    assert document["openapi"].startswith("3.")
    assert "info" in document
    assert "paths" in document


async def test_the_openapi_document_has_the_api_s_title_version_and_description(
    client: httpx.AsyncClient,
) -> None:
    info = (await client.get("/openapi.json")).json()["info"]

    assert info["title"] == "Nevis Search API"
    assert info["version"] == "1.0.0"
    assert info["description"].strip()


async def test_each_business_operation_has_a_summary(client: httpx.AsyncClient) -> None:
    paths = (await client.get("/openapi.json")).json()["paths"]

    assert {
        (path, method): paths[path][method]["summary"] for path, method in SUMMARIES
    } == SUMMARIES


async def test_the_search_and_client_id_parameters_are_described(
    client: httpx.AsyncClient,
) -> None:
    paths = (await client.get("/openapi.json")).json()["paths"]

    for path, method, name in [
        ("/search", "get", "q"),
        ("/clients/{client_id}/documents", "post", "client_id"),
    ]:
        [parameter] = [p for p in paths[path][method]["parameters"] if p["name"] == name]
        assert parameter["description"].strip(), name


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
