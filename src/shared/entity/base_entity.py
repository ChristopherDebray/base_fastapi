import uuid
from dataclasses import dataclass, field
from datetime import datetime

from src.shared.entity.clock import utc_now


@dataclass
class BaseEntity:
    """Base entity for all domain entities, with a UUID v4 and soft delete."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()), kw_only=True)
    created_at: datetime | None = field(default=None, kw_only=True)
    updated_at: datetime | None = field(default=None, kw_only=True)
    deleted_at: datetime | None = field(default=None, kw_only=True)

    def __post_init__(self) -> None:
        if self.created_at is None:
            self.created_at = utc_now()
        if self.updated_at is None:
            self.updated_at = self.created_at

    def soft_delete(self) -> None:
        self.deleted_at = utc_now()

    def is_deleted(self) -> bool:
        return self.deleted_at is not None
