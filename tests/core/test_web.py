import pytest
from httpx import ASGITransport, AsyncClient, Response
from pydantic import ValidationError

from src.core.config import Settings
from src.main import create_app


def _settings(**values: str) -> Settings:
    base = {
        "DATABASE_URL": "postgresql+asyncpg://user:pass@127.0.0.1/db",
        "SECRET_KEY": "x" * 32,
    }
    return Settings(_env_file=None, **(base | values))  # type: ignore[arg-type]


async def _get(
    settings: Settings,
    path: str,
    headers: dict[str, str] | None = None,
    auth: tuple[str, str] | None = None,
) -> Response:
    transport = ASGITransport(app=create_app(settings))
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(path, headers=headers, auth=auth)


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
async def test_docs_are_open_outside_production(path: str) -> None:
    assert (await _get(_settings(), path)).status_code == 200


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
async def test_docs_are_hidden_in_production_without_credentials(path: str) -> None:
    response = await _get(_settings(ENVIRONMENT="production"), path)

    assert response.status_code == 404


@pytest.mark.parametrize(
    ("auth", "status_code"),
    [(None, 401), (("doc", "wrong"), 401), (("doc", "s3cret"), 200)],
)
async def test_docs_with_credentials_require_them(
    auth: tuple[str, str] | None, status_code: int
) -> None:
    settings = _settings(
        ENVIRONMENT="production", DOCS_USERNAME="doc", DOCS_PASSWORD="s3cret"
    )

    assert (await _get(settings, "/openapi.json", auth=auth)).status_code == status_code


@pytest.mark.parametrize(
    ("origin", "allowed"),
    [("http://front.test", "http://front.test"), ("http://evil.test", None)],
)
async def test_cors_only_allows_the_configured_origins(
    origin: str, allowed: str | None
) -> None:
    settings = _settings(ALLOWED_ORIGINS="http://front.test, http://other.test")

    response = await _get(settings, "/openapi.json", headers={"Origin": origin})

    assert response.headers.get("access-control-allow-origin") == allowed


def test_a_wildcard_origin_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _settings(ALLOWED_ORIGINS="*")


def test_a_short_secret_key_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _settings(SECRET_KEY="short")
