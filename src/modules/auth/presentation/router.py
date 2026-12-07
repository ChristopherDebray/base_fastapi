import base64
import hashlib
import secrets

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import RedirectResponse

from src.core.config import Settings, get_settings
from src.modules.auth.application.ports.identity_provider import IdentityProviderPort
from src.modules.auth.application.ports.token_service import (
    LoginAttempt,
    TokenServicePort,
)
from src.modules.auth.application.use_cases.refresh_session import (
    RefreshSessionUseCase,
)
from src.modules.auth.application.use_cases.sign_in import SignInUseCase
from src.modules.auth.application.use_cases.sign_out import SignOutUseCase
from src.modules.auth.presentation import cookies
from src.modules.auth.presentation.dependencies import (
    get_current_user,
    get_identity_provider,
    get_refresh_session_use_case,
    get_sign_in_use_case,
    get_sign_out_use_case,
    get_token_service,
    verify_origin,
)
from src.modules.users.domain.entities.user import User
from src.modules.users.presentation.schemas import UserResponse
from src.shared.exceptions.domain_exceptions import AuthenticationError

router = APIRouter(prefix="/auth", tags=["auth"])


def _code_challenge(code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


@router.get("/login")
async def login(
    provider: IdentityProviderPort = Depends(get_identity_provider),
    tokens: TokenServicePort = Depends(get_token_service),
    settings: Settings = Depends(get_settings),
) -> RedirectResponse:
    attempt = LoginAttempt(
        state=secrets.token_urlsafe(32),
        nonce=secrets.token_urlsafe(32),
        code_verifier=secrets.token_urlsafe(48),
    )
    url = await provider.authorization_url(
        attempt.state, attempt.nonce, _code_challenge(attempt.code_verifier)
    )
    response = RedirectResponse(url, status_code=303)
    cookies.set_login_attempt(response, settings, tokens.sign_login_attempt(attempt))
    return response


@router.get("/callback")
async def callback(
    request: Request,
    state: str = "",
    code: str = "",
    provider: IdentityProviderPort = Depends(get_identity_provider),
    tokens: TokenServicePort = Depends(get_token_service),
    use_case: SignInUseCase = Depends(get_sign_in_use_case),
    settings: Settings = Depends(get_settings),
) -> RedirectResponse:
    attempt = tokens.read_login_attempt(request.cookies.get(cookies.LOGIN_COOKIE))
    if (
        attempt is None
        or not code
        or not secrets.compare_digest(attempt.state.encode(), state.encode())
    ):
        raise AuthenticationError("Sign-in could not be verified")
    identity = await provider.exchange_code(code, attempt.code_verifier, attempt.nonce)
    pair = await use_case.execute(identity)
    response = RedirectResponse(settings.AUTH_SUCCESS_URL, status_code=303)
    cookies.set_session(response, settings, pair)
    cookies.clear_login_attempt(response)
    return response


@router.post("/refresh", status_code=204, dependencies=[Depends(verify_origin)])
async def refresh(
    request: Request,
    response: Response,
    use_case: RefreshSessionUseCase = Depends(get_refresh_session_use_case),
    settings: Settings = Depends(get_settings),
) -> None:
    pair = await use_case.execute(request.cookies.get(cookies.REFRESH_COOKIE))
    cookies.set_session(response, settings, pair)


@router.post("/logout", status_code=204, dependencies=[Depends(verify_origin)])
async def logout(
    request: Request,
    response: Response,
    use_case: SignOutUseCase = Depends(get_sign_out_use_case),
) -> None:
    await use_case.execute(
        request.cookies.get(cookies.ACCESS_COOKIE),
        request.cookies.get(cookies.REFRESH_COOKIE),
    )
    cookies.clear_session(response)


@router.get("/me")
async def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)
