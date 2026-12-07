from src.modules.users.domain.entities.user import User, UserRole
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import (
    EntityNotFoundError,
    InvalidOperationError,
)


class UpdateUserUseCase:
    def __init__(self, users: UserRepository) -> None:
        self._users = users

    async def execute(
        self,
        user_id: str,
        acting_user_id: str,
        role: UserRole | None = None,
        is_active: bool | None = None,
    ) -> User:
        # An administrator locking themselves out cannot be undone from the API.
        if user_id == acting_user_id:
            raise InvalidOperationError("You cannot change your own access")
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise EntityNotFoundError("User", user_id)
        if role is not None:
            user.role = role
        if is_active is not None:
            user.is_active = is_active
        await self._users.save(user)
        return user
