from collections.abc import AsyncIterator

from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from src.core.config import get_settings

engine = create_async_engine(get_settings().DATABASE_URL, pool_pre_ping=True)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


# Keeps this application's tables apart when a database is shared.
# Choose it before the first migration: changing it later means renaming tables.
TABLE_PREFIX = "app"

# Predictable names, so that migrations can alter or drop any constraint.
_NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=_NAMING_CONVENTION)

    def __init_subclass__(cls, **kwargs: object) -> None:
        table = cls.__dict__.get("__tablename__")
        if table is not None and not table.startswith(f"{TABLE_PREFIX}_"):
            raise TypeError(f"Table '{table}' must start with '{TABLE_PREFIX}_'")
        super().__init_subclass__(**kwargs)


async def get_db() -> AsyncIterator[AsyncSession]:
    """One session per request: committed on success, rolled back on error."""
    async with SessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
