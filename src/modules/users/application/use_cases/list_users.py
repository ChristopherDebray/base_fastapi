from src.modules.users.domain.entities.user import User
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.pagination.params import PaginationParams


class ListUsersUseCase:
    def __init__(self, users: UserRepository) -> None:
        self._users = users

    async def execute(self, pagination: PaginationParams) -> tuple[list[User], int]:
        return await self._users.list_page(pagination.skip, pagination.limit)
