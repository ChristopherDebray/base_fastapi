from src.modules.auth.application.ports.token_service import (
    TokenKind,
    TokenServicePort,
)
from src.modules.users.domain.repositories.user_repository import UserRepository


class SignOutUseCase:
    """Revoke every token of the user: all their sessions end."""

    def __init__(self, users: UserRepository, tokens: TokenServicePort) -> None:
        self._users = users
        self._tokens = tokens

    async def execute(
        self, access_token: str | None, refresh_token: str | None
    ) -> None:
        claims = self._tokens.read(access_token, TokenKind.ACCESS) or self._tokens.read(
            refresh_token, TokenKind.REFRESH
        )
        user = await self._users.get_by_id(claims.user_id) if claims else None
        if claims is None or user is None or user.token_version != claims.version:
            return
        user.token_version += 1
        await self._users.save(user)
