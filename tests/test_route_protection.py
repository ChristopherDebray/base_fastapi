"""Every route is protected, except the ones listed here."""

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import create_app
from src.modules.auth.presentation.dependencies import get_current_user
from src.modules.users.domain.entities.user import UserRole
from tests.factories import make_user

PUBLIC = {
    ("get", "/health"),
    ("get", "/auth/login"),
    ("get", "/auth/callback"),
    ("post", "/auth/refresh"),
    ("post", "/auth/logout"),
}
WRITE_METHODS = {"post", "put", "patch", "delete"}
ROUTES = [
    (method, path)
    for path, operations in create_app().openapi()["paths"].items()
    for method in operations
    if (method, path) not in PUBLIC
]


async def _status(method: str, path: str, role: UserRole | None) -> int:
    app = create_app()
    if role:
        app.dependency_overrides[get_current_user] = lambda: make_user(role=role)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        url = path.replace("{", "").replace("}", "")
        return (await client.request(method, url, json={})).status_code


@pytest.mark.parametrize(("method", "path"), ROUTES)
async def test_route_without_credentials_is_refused(method: str, path: str) -> None:
    assert await _status(method, path, None) == 401


@pytest.mark.parametrize(
    ("method", "path"), [route for route in ROUTES if route[0] in WRITE_METHODS]
)
async def test_write_route_is_refused_to_a_readonly_user(
    method: str, path: str
) -> None:
    assert await _status(method, path, UserRole.READONLY) == 403
