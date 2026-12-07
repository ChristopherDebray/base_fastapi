from src.modules.users.domain.entities.user import User
from src.modules.users.domain.repositories.user_repository import UserRepository


class InMemoryUsers(UserRepository):
    def __init__(self, *users: User) -> None:
        self.users = {user.id: user for user in users}

    async def get_by_id(self, user_id: str) -> User | None:
        return self.users.get(user_id)

    async def get_by_identity(self, issuer: str, subject: str) -> User | None:
        return next(
            (
                user
                for user in self.users.values()
                if (user.issuer, user.subject) == (issuer, subject)
            ),
            None,
        )

    async def list_page(self, skip: int, limit: int) -> tuple[list[User], int]:
        users = list(self.users.values())
        return users[skip : skip + limit], len(users)

    async def add(self, user: User) -> None:
        self.users[user.id] = user

    async def save(self, user: User) -> None:
        self.users[user.id] = user
