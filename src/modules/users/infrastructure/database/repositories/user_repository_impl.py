from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.users.domain.entities.user import User, UserRole
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.modules.users.infrastructure.database.models.user_model import UserModel

_FIELDS = (
    "id",
    "issuer",
    "subject",
    "email",
    "display_name",
    "is_active",
    "token_version",
    "created_at",
    "updated_at",
    "deleted_at",
)


def _to_entity(model: UserModel) -> User:
    values = {name: getattr(model, name) for name in _FIELDS}
    return User(**values, role=UserRole(model.role))


def _to_model(user: User) -> UserModel:
    values = {name: getattr(user, name) for name in _FIELDS}
    return UserModel(**values, role=user.role.value)


class UserRepositoryImpl(UserRepository):
    """Flushes only: the request transaction is committed by ``get_db``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: str) -> User | None:
        model = await self._session.get(UserModel, user_id)
        return _to_entity(model) if model and model.deleted_at is None else None

    async def get_by_identity(self, issuer: str, subject: str) -> User | None:
        model = await self._session.scalar(
            select(UserModel).where(
                UserModel.issuer == issuer,
                UserModel.subject == subject,
                UserModel.deleted_at.is_(None),
            )
        )
        return _to_entity(model) if model else None

    async def list_page(self, skip: int, limit: int) -> tuple[list[User], int]:
        active = UserModel.deleted_at.is_(None)
        total = await self._session.scalar(
            select(func.count()).select_from(UserModel).where(active)
        )
        models = await self._session.scalars(
            select(UserModel)
            .where(active)
            .order_by(UserModel.email, UserModel.id)
            .offset(skip)
            .limit(limit)
        )
        return [_to_entity(model) for model in models], total or 0

    async def add(self, user: User) -> None:
        self._session.add(_to_model(user))
        await self._session.flush()

    async def save(self, user: User) -> None:
        await self._session.merge(_to_model(user))
        await self._session.flush()
