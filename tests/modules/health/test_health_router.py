from unittest.mock import AsyncMock

from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import OperationalError

from src.core.database import get_db
from src.main import create_app


async def _get_health(session: AsyncMock) -> tuple[int, dict[str, str]]:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: session
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/health")
    return response.status_code, response.json()


async def test_health_with_a_reachable_database_returns_ok() -> None:
    assert await _get_health(AsyncMock()) == (200, {"status": "ok"})


async def test_health_with_an_unreachable_database_returns_503() -> None:
    session = AsyncMock()
    session.execute.side_effect = OperationalError("SELECT 1", {}, Exception())

    assert await _get_health(session) == (503, {"status": "unavailable"})


async def test_health_against_a_real_database_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
