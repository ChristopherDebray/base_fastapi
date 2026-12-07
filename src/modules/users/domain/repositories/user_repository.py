from abc import ABC, abstractmethod

from src.modules.users.domain.entities.user import User


class UserRepository(ABC):
    @abstractmethod
    async def get_by_id(self, user_id: str) -> User | None: ...

    @abstractmethod
    async def get_by_identity(self, issuer: str, subject: str) -> User | None: ...

    @abstractmethod
    async def list_page(self, skip: int, limit: int) -> tuple[list[User], int]:
        """Return the users of the page and the total number of users."""

    @abstractmethod
    async def add(self, user: User) -> None: ...

    @abstractmethod
    async def save(self, user: User) -> None: ...
