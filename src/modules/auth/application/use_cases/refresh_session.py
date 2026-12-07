from src.modules.auth.application.ports.token_service import (
    TokenKind,
    TokenPair,
    TokenServicePort,
)
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import AuthenticationError


class RefreshSessionUseCase:
    def __init__(self, users: UserRepository, tokens: TokenServicePort) -> None:
        self._users = users
        self._tokens = tokens

    async def execute(self, refresh_token: str | None) -> TokenPair:
        claims = self._tokens.read(refresh_token, TokenKind.REFRESH)
        user = await self._users.get_by_id(claims.user_id) if claims else None
        if (
            claims is None
            or user is None
            or not user.is_active
            or user.token_version != claims.version
        ):
            raise AuthenticationError("Not authenticated")
        return self._tokens.issue_pair(user.id, user.token_version)
