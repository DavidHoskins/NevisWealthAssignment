import httpx

from app.config import Settings
from app.main import create_app


async def test_health_reports_both_up_after_the_startup_check() -> None:
    app = create_app(Settings())

    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client,
    ):
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "up",
        "dependencies": {"opensearch": "up", "ollama": "up"},
    }
