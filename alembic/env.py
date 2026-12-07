import asyncio
from logging.config import fileConfig

from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from alembic import context
from src.core.config import get_settings
from src.core.database import TABLE_PREFIX, Base

# Import every SQLAlchemy model here so that autogenerate sees its table.
from src.modules.users.infrastructure.database.models.user_model import (  # noqa: F401
    UserModel,
)

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name)


_VERSION_TABLE = f"{TABLE_PREFIX}_alembic_version"


def include_name(name: str | None, type_: str, parent_names: object) -> bool:
    """Ignore the tables of other applications sharing the database."""
    return type_ != "table" or str(name).startswith(f"{TABLE_PREFIX}_")


def run_migrations_offline() -> None:
    context.configure(
        url=get_settings().DATABASE_URL,
        target_metadata=Base.metadata,
        version_table=_VERSION_TABLE,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        version_table=_VERSION_TABLE,
        include_name=include_name,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(get_settings().DATABASE_URL, poolclass=NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(run_migrations)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
