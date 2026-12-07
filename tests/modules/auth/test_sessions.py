import pytest

from src.modules.auth.application.use_cases.authenticate import AuthenticateUseCase
from src.modules.auth.application.use_cases.refresh_session import (
    RefreshSessionUseCase,
)
from src.modules.auth.application.use_cases.sign_in import SignInRules, SignInUseCase
from src.modules.auth.application.use_cases.sign_out import SignOutUseCase
from src.modules.auth.domain.identity import ExternalIdentity
from src.modules.auth.infrastructure.jwt_token_service import JwtTokenService
from src.modules.users.domain.entities.user import UserRole
from src.shared.exceptions.domain_exceptions import (
    AuthenticationError,
    PermissionDeniedError,
)
from tests.factories import make_user
from tests.fakes import InMemoryUsers

TOKENS = JwtTokenService("x" * 32)


def _identity(**values: object) -> ExternalIdentity:
    fields: dict = {
        "issuer": "https://idp.test",
        "subject": "subject-1",
        "email": "jane.doe@example.com",
        "display_name": "Jane Doe",
        "email_verified": None,
    }
    return ExternalIdentity(**(fields | values))


async def _sign_in(
    users: InMemoryUsers, rules: SignInRules | None = None, **identity: object
) -> None:
    await SignInUseCase(users, TOKENS, rules or SignInRules()).execute(
        _identity(**identity)
    )


async def test_first_sign_in_creates_a_readonly_user() -> None:
    users = InMemoryUsers()

    await _sign_in(users)

    [user] = users.users.values()
    assert (user.role, user.email) == (UserRole.READONLY, "jane.doe@example.com")


@pytest.mark.parametrize(
    ("email_verified", "role"),
    [(None, UserRole.ADMIN), (True, UserRole.ADMIN), (False, UserRole.READONLY)],
)
async def test_first_sign_in_of_a_listed_admin_depends_on_the_email_proof(
    email_verified: bool | None, role: UserRole
) -> None:
    users = InMemoryUsers()
    rules = SignInRules(admin_emails=frozenset({"jane.doe@example.com"}))

    await _sign_in(
        users, rules, email="Jane.Doe@example.com", email_verified=email_verified
    )

    [user] = users.users.values()
    assert user.role == role


async def test_next_sign_in_keeps_the_role_and_updates_the_profile() -> None:
    users = InMemoryUsers(make_user(role=UserRole.MEMBER, display_name="Old"))
    rules = SignInRules(admin_emails=frozenset({"jane.doe@example.com"}))

    await _sign_in(users, rules)

    [user] = users.users.values()
    assert (user.role, user.display_name) == (UserRole.MEMBER, "Jane Doe")


async def test_same_email_under_another_subject_is_another_account() -> None:
    users = InMemoryUsers(make_user(role=UserRole.ADMIN))

    await _sign_in(users, subject="someone-else")

    assert sorted(user.role for user in users.users.values()) == [
        UserRole.ADMIN,
        UserRole.READONLY,
    ]


async def test_sign_in_of_a_deactivated_user_is_refused() -> None:
    users = InMemoryUsers(make_user(is_active=False))

    with pytest.raises(PermissionDeniedError):
        await _sign_in(users)


@pytest.mark.parametrize(
    "identity",
    [{"email": "jane@other.com"}, {"email_verified": False}],
)
async def test_sign_in_outside_the_allowed_domains_is_refused(identity: dict) -> None:
    users = InMemoryUsers()
    rules = SignInRules(allowed_domains=frozenset({"example.com"}))

    with pytest.raises(PermissionDeniedError):
        await _sign_in(users, rules, **identity)
    assert users.users == {}


async def test_access_token_authenticates_its_user() -> None:
    user = make_user()
    pair = TOKENS.issue_pair(user.id, user.token_version)

    found = await AuthenticateUseCase(InMemoryUsers(user), TOKENS).execute(pair.access)

    assert found.id == user.id


@pytest.mark.parametrize("token", [None, "garbage", "refresh"])
async def test_authenticate_rejects_anything_but_an_access_token(
    token: str | None,
) -> None:
    user = make_user()
    if token == "refresh":
        token = TOKENS.issue_pair(user.id, user.token_version).refresh

    with pytest.raises(AuthenticationError):
        await AuthenticateUseCase(InMemoryUsers(user), TOKENS).execute(token)


async def test_authenticate_rejects_a_token_signed_with_another_key() -> None:
    user = make_user()
    forged = JwtTokenService("y" * 32).issue_pair(user.id, 0).access

    with pytest.raises(AuthenticationError):
        await AuthenticateUseCase(InMemoryUsers(user), TOKENS).execute(forged)


async def test_authenticate_rejects_a_deactivated_user() -> None:
    user = make_user(is_active=False)
    pair = TOKENS.issue_pair(user.id, user.token_version)

    with pytest.raises(AuthenticationError):
        await AuthenticateUseCase(InMemoryUsers(user), TOKENS).execute(pair.access)


async def test_sign_out_revokes_every_token_of_the_user() -> None:
    user = make_user()
    users = InMemoryUsers(user)
    pair = TOKENS.issue_pair(user.id, user.token_version)

    await SignOutUseCase(users, TOKENS).execute(None, pair.refresh)

    with pytest.raises(AuthenticationError):
        await AuthenticateUseCase(users, TOKENS).execute(pair.access)
    with pytest.raises(AuthenticationError):
        await RefreshSessionUseCase(users, TOKENS).execute(pair.refresh)


async def test_sign_out_without_a_valid_token_does_nothing() -> None:
    user = make_user()

    await SignOutUseCase(InMemoryUsers(user), TOKENS).execute(None, "garbage")

    assert user.token_version == 0


async def test_refresh_returns_a_usable_pair() -> None:
    user = make_user()
    users = InMemoryUsers(user)
    pair = TOKENS.issue_pair(user.id, user.token_version)

    renewed = await RefreshSessionUseCase(users, TOKENS).execute(pair.refresh)

    assert (await AuthenticateUseCase(users, TOKENS).execute(renewed.access)) == user
