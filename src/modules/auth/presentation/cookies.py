"""Session cookies: HttpOnly, so that scripts can never read the tokens."""

from datetime import timedelta

from fastapi import Response

from src.core.config import Settings
from src.modules.auth.application.ports.lifetimes import (
    ACCESS_LIFETIME,
    LOGIN_LIFETIME,
    REFRESH_LIFETIME,
)
from src.modules.auth.application.ports.token_service import TokenPair

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
LOGIN_COOKIE = "login_attempt"
_AUTH_PATH = "/auth"


def _set(
    response: Response,
    settings: Settings,
    name: str,
    value: str,
    lifetime: timedelta,
    path: str = _AUTH_PATH,
) -> None:
    response.set_cookie(
        name,
        value,
        max_age=int(lifetime.total_seconds()),
        path=path,
        httponly=True,
        secure=settings.ENVIRONMENT != "local",
        samesite="lax",
    )


def set_session(response: Response, settings: Settings, pair: TokenPair) -> None:
    _set(response, settings, ACCESS_COOKIE, pair.access, ACCESS_LIFETIME, path="/")
    _set(response, settings, REFRESH_COOKIE, pair.refresh, REFRESH_LIFETIME)


def clear_session(response: Response) -> None:
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path=_AUTH_PATH)


def set_login_attempt(response: Response, settings: Settings, value: str) -> None:
    _set(response, settings, LOGIN_COOKIE, value, LOGIN_LIFETIME)


def clear_login_attempt(response: Response) -> None:
    response.delete_cookie(LOGIN_COOKIE, path=_AUTH_PATH)
