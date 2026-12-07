from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from src.modules.auth.application.ports.lifetimes import (
    ACCESS_LIFETIME,
    LOGIN_LIFETIME,
    REFRESH_LIFETIME,
)
from src.modules.auth.application.ports.token_service import (
    LoginAttempt,
    TokenClaims,
    TokenKind,
    TokenPair,
    TokenServicePort,
)

_ALGORITHM = "HS256"
_LOGIN = "login"


class JwtTokenService(TokenServicePort):
    def __init__(self, secret_key: str) -> None:
        self._secret_key = secret_key

    def issue_pair(self, user_id: str, version: int) -> TokenPair:
        claims = {"sub": user_id, "ver": version}
        return TokenPair(
            access=self._sign(claims, TokenKind.ACCESS, ACCESS_LIFETIME),
            refresh=self._sign(claims, TokenKind.REFRESH, REFRESH_LIFETIME),
        )

    def read(self, token: str | None, kind: TokenKind) -> TokenClaims | None:
        payload = self._verify(token, kind)
        if payload is None:
            return None
        return TokenClaims(user_id=payload["sub"], version=payload["ver"])

    def sign_login_attempt(self, attempt: LoginAttempt) -> str:
        return self._sign(asdict(attempt), _LOGIN, LOGIN_LIFETIME)

    def read_login_attempt(self, token: str | None) -> LoginAttempt | None:
        payload = self._verify(token, _LOGIN)
        if payload is None:
            return None
        return LoginAttempt(
            state=payload["state"],
            nonce=payload["nonce"],
            code_verifier=payload["code_verifier"],
        )

    def _sign(self, claims: dict[str, Any], kind: str, lifetime: timedelta) -> str:
        expires_at = datetime.now(UTC) + lifetime
        payload = claims | {"typ": kind, "exp": expires_at}
        return jwt.encode(payload, self._secret_key, algorithm=_ALGORITHM)

    def _verify(self, token: str | None, kind: str) -> dict[str, Any] | None:
        if not token:
            return None
        try:
            payload = jwt.decode(
                token,
                self._secret_key,
                algorithms=[_ALGORITHM],
                options={"require": ["exp", "typ"]},
            )
        except jwt.InvalidTokenError:
            return None
        return payload if payload["typ"] == kind else None
