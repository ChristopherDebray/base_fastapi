from dataclasses import dataclass

from src.modules.auth.application.ports.token_service import (
    TokenPair,
    TokenServicePort,
)
from src.modules.auth.domain.identity import ExternalIdentity
from src.modules.users.domain.entities.user import User, UserRole
from src.modules.users.domain.repositories.user_repository import UserRepository
from src.shared.exceptions.domain_exceptions import PermissionDeniedError


@dataclass(frozen=True)
class SignInRules:
    """Both sets hold lowercase values."""

    admin_emails: frozenset[str] = frozenset()
    allowed_domains: frozenset[str] = frozenset()
    """Empty: every account of the provider may sign in."""


class SignInUseCase:
    def __init__(
        self, users: UserRepository, tokens: TokenServicePort, rules: SignInRules
    ) -> None:
        self._users = users
        self._tokens = tokens
        self._rules = rules

    async def execute(self, identity: ExternalIdentity) -> TokenPair:
        self._check_domain(identity)
        user = await self._users.get_by_identity(identity.issuer, identity.subject)
        if user is None:
            user = self._new_user(identity)
            await self._users.add(user)
        elif not user.is_active:
            raise PermissionDeniedError("This account is deactivated")
        else:
            user.email = identity.email
            user.display_name = identity.display_name
            await self._users.save(user)
        return self._tokens.issue_pair(user.id, user.token_version)

    def _check_domain(self, identity: ExternalIdentity) -> None:
        if not self._rules.allowed_domains:
            return
        domain = identity.email.rpartition("@")[2].lower()
        if (
            identity.email_verified is False
            or domain not in self._rules.allowed_domains
        ):
            raise PermissionDeniedError("This account is not allowed")

    def _new_user(self, identity: ExternalIdentity) -> User:
        is_admin = (
            identity.email_verified is not False
            and identity.email.lower() in self._rules.admin_emails
        )
        return User(
            issuer=identity.issuer,
            subject=identity.subject,
            email=identity.email,
            display_name=identity.display_name,
            role=UserRole.ADMIN if is_admin else UserRole.READONLY,
        )
