from src.modules.auth.application.ports.token_service import (
    TokenKind,
    TokenServicePort,
)
from src.modules.users.domain.entities.user import User
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import AuthenticationError


class AuthenticateUseCase:
    """Find the user behind an access token, as they are now in the database."""

    def __init__(self, users: UserRepository, tokens: TokenServicePort) -> None:
        self._users = users
        self._tokens = tokens

    async def execute(self, access_token: str | None) -> User:
        claims = self._tokens.read(access_token, TokenKind.ACCESS)
        user = await self._users.get_by_id(claims.user_id) if claims else None
        if (
            claims is None
            or user is None
            or not user.is_active
            or user.token_version != claims.version
        ):
            raise AuthenticationError("Not authenticated")
        return user
