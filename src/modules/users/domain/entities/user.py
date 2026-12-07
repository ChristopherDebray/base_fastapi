from dataclasses import dataclass
from enum import StrEnum

from src.shared.entity.base_entity import BaseEntity


class UserRole(StrEnum):
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"
    READONLY = "READONLY"


WRITE_ROLES = frozenset({UserRole.ADMIN, UserRole.MEMBER})


@dataclass
class User(BaseEntity):
    """A person, identified by the pair given by the identity provider."""

    issuer: str
    subject: str
    email: str
    display_name: str
    role: UserRole = UserRole.READONLY
    is_active: bool = True
    # Bumped on sign-out: tokens carrying an older version are rejected.
    token_version: int = 0
