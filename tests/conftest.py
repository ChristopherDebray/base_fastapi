"""Shared fixtures.

Only the connection settings are read from the local ``.env``: every other setting
takes its default, so that tests neither depend on it nor reach real services.
"""

import os
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import Settings, get_settings

_FROM_LOCAL_ENV = {"DATABASE_URL", "SECRET_KEY", "RABBITMQ_URL"}
os.environ.update(
    {
        name: str(field.default)
        for name, field in Settings.model_fields.items()
        if name not in _FROM_LOCAL_ENV
    }
)

# Imported after the isolation: these modules read the settings when loaded.
from src.core.database import Base, get_db  # noqa: E402
from src.main import create_app  # noqa: E402


def _test_database_url() -> URL:
    """Same server as DATABASE_URL, in a separate ``<name>_test`` database."""
    url = make_url(get_settings().DATABASE_URL)
    name = str(url.database).removesuffix("_test")
    return url.set(database=f"{name}_test")


_TEST_URL = _test_database_url()


def _assert_local() -> None:
    """Tests create and drop tables: never against a remote server."""
    if _TEST_URL.host not in ("localhost", "127.0.0.1"):
        raise pytest.UsageError("Tests need a DATABASE_URL pointing to this machine")


async def _create_database_if_missing() -> None:
    admin = create_async_engine(
        _TEST_URL.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    try:
        async with admin.connect() as connection:
            exists = await connection.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": _TEST_URL.database},
            )
            if not exists:
                await connection.execute(
                    text(f'CREATE DATABASE "{_TEST_URL.database}"')
                )
    finally:
        await admin.dispose()


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """A session on an empty schema. Skipped when PostgreSQL is not running."""
    _assert_local()
    try:
        await _create_database_if_missing()
    except OSError:
        if os.environ.get("CI"):
            raise
        pytest.skip("PostgreSQL not available (make db)")
    engine = create_async_engine(_TEST_URL)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as http_client:
        yield http_client
