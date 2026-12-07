"""Authentication and permissions. Protect a route with these dependencies."""

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.config import Settings, get_settings
from src.modules.auth.application.ports.identity_provider import IdentityProviderPort
from src.modules.auth.application.ports.token_service import TokenServicePort
from src.modules.auth.application.use_cases.authenticate import AuthenticateUseCase
from src.modules.auth.application.use_cases.refresh_session import (
    RefreshSessionUseCase,
)
from src.modules.auth.application.use_cases.sign_in import SignInRules, SignInUseCase
from src.modules.auth.application.use_cases.sign_out import SignOutUseCase
from src.modules.auth.infrastructure.jwt_token_service import JwtTokenService
from src.modules.auth.infrastructure.oidc_identity_provider import (
    OidcIdentityProvider,
)
from src.modules.auth.presentation.cookies import ACCESS_COOKIE
from src.modules.users.domain.entities.user import WRITE_ROLES, User, UserRole
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.modules.users.presentation.dependencies import get_user_repository
from src.shared.exceptions.domain_exceptions import PermissionDeniedError

_bearer = HTTPBearer(auto_error=False)
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def get_token_service() -> TokenServicePort:
    return JwtTokenService(get_settings().SECRET_KEY)


def get_identity_provider() -> IdentityProviderPort:
    return OidcIdentityProvider(get_settings().oidc)


def get_sign_in_use_case(
    users: UserRepository = Depends(get_user_repository),
    tokens: TokenServicePort = Depends(get_token_service),
) -> SignInUseCase:
    settings = get_settings()
    rules = SignInRules(
        admin_emails=settings.admin_emails,
        allowed_domains=settings.allowed_email_domains,
    )
    return SignInUseCase(users, tokens, rules)


def get_authenticate_use_case(
    users: UserRepository = Depends(get_user_repository),
    tokens: TokenServicePort = Depends(get_token_service),
) -> AuthenticateUseCase:
    return AuthenticateUseCase(users, tokens)


def get_refresh_session_use_case(
    users: UserRepository = Depends(get_user_repository),
    tokens: TokenServicePort = Depends(get_token_service),
) -> RefreshSessionUseCase:
    return RefreshSessionUseCase(users, tokens)


def get_sign_out_use_case(
    users: UserRepository = Depends(get_user_repository),
    tokens: TokenServicePort = Depends(get_token_service),
) -> SignOutUseCase:
    return SignOutUseCase(users, tokens)


def verify_origin(request: Request, settings: Settings = Depends(get_settings)) -> None:
    """Refuse cross-site writes: browsers attach cookies on their own."""
    if request.method in _SAFE_METHODS:
        return
    own_origin = f"{request.url.scheme}://{request.url.netloc}"
    if request.headers.get("origin") not in {own_origin, *settings.allowed_origins}:
        raise PermissionDeniedError("Unknown origin")


async def get_current_user(
    request: Request,
    bearer: HTTPAuthorizationCredentials | None = Depends(_bearer),
    use_case: AuthenticateUseCase = Depends(get_authenticate_use_case),
    settings: Settings = Depends(get_settings),
) -> User:
    if bearer:
        return await use_case.execute(bearer.credentials)
    user = await use_case.execute(request.cookies.get(ACCESS_COOKIE))
    verify_origin(request, settings)
    return user


def require_write_access(user: User = Depends(get_current_user)) -> User:
    """Mandatory on every route that creates, changes or deletes data."""
    if user.role not in WRITE_ROLES:
        raise PermissionDeniedError("Write access required")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.ADMIN:
        raise PermissionDeniedError("Admin access required")
    return user
