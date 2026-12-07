import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.users.application.use_cases.update_user import UpdateUserUseCase
from src.modules.users.domain.entities.user import UserRole
from src.modules.users.infrastructure.database.repositories.user_repository_impl import (  # noqa: E501
    UserRepositoryImpl,
)
from src.shared.exceptions.domain_exceptions import (
    EntityNotFoundError,
    InvalidOperationError,
)
from tests.factories import make_user
from tests.fakes import InMemoryUsers


async def test_update_changes_the_role_and_activation() -> None:
    admin, member = make_user(subject="a", role=UserRole.ADMIN), make_user()

    updated = await UpdateUserUseCase(InMemoryUsers(admin, member)).execute(
        member.id, admin.id, role=UserRole.READONLY, is_active=False
    )

    assert (updated.role, updated.is_active) == (UserRole.READONLY, False)


async def test_update_of_oneself_is_refused() -> None:
    admin = make_user(role=UserRole.ADMIN)

    with pytest.raises(InvalidOperationError):
        await UpdateUserUseCase(InMemoryUsers(admin)).execute(
            admin.id, admin.id, role=UserRole.MEMBER
        )


async def test_update_of_an_unknown_user_is_not_found() -> None:
    with pytest.raises(EntityNotFoundError):
        await UpdateUserUseCase(InMemoryUsers()).execute(
            "nope", "admin", is_active=True
        )


async def test_repository_stores_and_pages_users(db_session: AsyncSession) -> None:
    repository = UserRepositoryImpl(db_session)
    user = make_user()
    await repository.add(user)
    await repository.add(make_user(subject="subject-2"))
    user.role = UserRole.ADMIN
    await repository.save(user)

    found = await repository.get_by_identity(user.issuer, user.subject)
    page, total = await repository.list_page(skip=0, limit=1)

    assert found is not None and (found.id, found.role) == (user.id, UserRole.ADMIN)
    assert (len(page), total) == (1, 2)
