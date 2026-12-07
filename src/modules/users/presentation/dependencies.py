from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.modules.users.application.use_cases.list_users import ListUsersUseCase
from src.modules.users.application.use_cases.update_user import UpdateUserUseCase
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.modules.users.infrastructure.database.repositories.user_repository_impl import (  # noqa: E501
    UserRepositoryImpl,
)


def get_user_repository(session: AsyncSession = Depends(get_db)) -> UserRepository:
    return UserRepositoryImpl(session)


def get_list_users_use_case(
    users: UserRepository = Depends(get_user_repository),
) -> ListUsersUseCase:
    return ListUsersUseCase(users)


def get_update_user_use_case(
    users: UserRepository = Depends(get_user_repository),
) -> UpdateUserUseCase:
    return UpdateUserUseCase(users)
