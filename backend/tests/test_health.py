import pytest
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(fake_redis):
    from app.main import create_app
    async def fake_check_postgres():
        return True

    import app.routes

    app.routes.check_postgres = fake_check_postgres

    async with AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://test") as client:
        response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "redis": True, "postgres": True}
