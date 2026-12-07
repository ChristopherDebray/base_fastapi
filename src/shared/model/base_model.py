"""Base model for SQLAlchemy models."""

from datetime import datetime

from sqlalchemy import DateTime, String, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base
from src.shared.entity.clock import utc_now

_UTC_NOW = text("(now() AT TIME ZONE 'utc')")


class BaseModel(Base):
    """UUID v4 primary key, UTC timestamps and soft delete."""

    __abstract__ = True

    # No index=True: primary_key already creates the unique index.
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=_UTC_NOW)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=_UTC_NOW, onupdate=utc_now
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime)
