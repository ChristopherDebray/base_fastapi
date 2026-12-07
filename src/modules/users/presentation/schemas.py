from pydantic import BaseModel, ConfigDict

from src.modules.users.domain.entities.user import UserRole


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    display_name: str
    role: UserRole
    is_active: bool


class UpdateUserRequest(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None
