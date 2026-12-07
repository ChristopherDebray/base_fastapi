from fastapi import APIRouter, Depends

from src.modules.auth.presentation.dependencies import require_admin
from src.modules.users.application.use_cases.list_users import ListUsersUseCase
from src.modules.users.application.use_cases.update_user import UpdateUserUseCase
from src.modules.users.domain.entities.user import User
from src.modules.users.presentation.dependencies import (
    get_list_users_use_case,
    get_update_user_use_case,
)
from src.modules.users.presentation.schemas import UpdateUserRequest, UserResponse
from src.shared.pagination.api import Page, get_pagination
from src.shared.pagination.params import PaginationParams

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", dependencies=[Depends(require_admin)])
async def list_users(
    pagination: PaginationParams = Depends(get_pagination),
    use_case: ListUsersUseCase = Depends(get_list_users_use_case),
) -> Page[UserResponse]:
    users, total = await use_case.execute(pagination)
    items = [UserResponse.model_validate(user) for user in users]
    return Page[UserResponse].of(items, total, pagination)


@router.patch("/{user_id}")
async def update_user(
    user_id: str,
    request: UpdateUserRequest,
    admin: User = Depends(require_admin),
    use_case: UpdateUserUseCase = Depends(get_update_user_use_case),
) -> UserResponse:
    user = await use_case.execute(
        user_id, admin.id, role=request.role, is_active=request.is_active
    )
    return UserResponse.model_validate(user)
