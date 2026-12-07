"""The whole sign-in flow over HTTP, against a fake identity provider."""

from collections.abc import AsyncIterator
from urllib.parse import parse_qs, urlsplit

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.main import create_app
from src.modules.auth.infrastructure.oidc_identity_provider import (
    OidcIdentityProvider,
)
from src.modules.auth.presentation.dependencies import get_identity_provider
from tests.modules.auth.test_oidc_identity_provider import CONFIG, FakeIdp

FRONT = "http://localhost:3000"


@pytest.fixture
def idp() -> FakeIdp:
    return FakeIdp()


@pytest.fixture
async def browser(db_session: AsyncSession, idp: FakeIdp) -> AsyncIterator[AsyncClient]:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_identity_provider] = lambda: OidcIdentityProvider(
        CONFIG, transport=idp.transport
    )
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://localhost:8000"
    ) as client:
        yield client


async def _sign_in(browser: AsyncClient, idp: FakeIdp, state: str | None = None):
    login = await browser.get("/auth/login")
    query = parse_qs(urlsplit(login.headers["location"]).query)
    idp.claims["nonce"] = query["nonce"][0]
    return await browser.get(
        "/auth/callback",
        params={"code": "code-1", "state": state or query["state"][0]},
    )


async def test_sign_in_sets_http_only_cookies_and_no_token_in_the_url(
    browser: AsyncClient, idp: FakeIdp
) -> None:
    response = await _sign_in(browser, idp)

    assert response.status_code == 303
    assert response.headers["location"] == FRONT
    cookies = response.headers.get_list("set-cookie")
    access = next(value for value in cookies if value.startswith("access_token="))
    assert "HttpOnly" in access and "SameSite=lax" in access
    assert (await browser.get("/auth/me")).json()["role"] == "READONLY"


async def test_callback_with_another_state_is_refused(
    browser: AsyncClient, idp: FakeIdp
) -> None:
    response = await _sign_in(browser, idp, state="forged")

    assert response.status_code == 401
    assert "access_token" not in browser.cookies


async def test_callback_without_a_login_cookie_is_refused(
    browser: AsyncClient,
) -> None:
    response = await browser.get(
        "/auth/callback", params={"code": "code-1", "state": "s"}
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("origin", "status_code"),
    [(FRONT, 204), ("http://evil.test", 403), (None, 403)],
)
async def test_cookie_write_is_only_accepted_from_a_known_origin(
    browser: AsyncClient, idp: FakeIdp, origin: str | None, status_code: int
) -> None:
    await _sign_in(browser, idp)
    headers = {"Origin": origin} if origin else {}

    response = await browser.post("/auth/refresh", headers=headers)

    assert response.status_code == status_code


async def test_sign_out_ends_the_session(browser: AsyncClient, idp: FakeIdp) -> None:
    await _sign_in(browser, idp)
    stolen = browser.cookies["access_token"]

    response = await browser.post("/auth/logout", headers={"Origin": FRONT})

    assert response.status_code == 204
    replay = await browser.get(
        "/auth/me", headers={"Authorization": f"Bearer {stolen}"}
    )
    assert replay.status_code == 401
