from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum


class TokenKind(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"


@dataclass(frozen=True)
class TokenPair:
    access: str
    refresh: str


@dataclass(frozen=True)
class TokenClaims:
    user_id: str
    version: int


@dataclass(frozen=True)
class LoginAttempt:
    """What must be found again when the provider calls back."""

    state: str
    nonce: str
    code_verifier: str


class TokenServicePort(ABC):
    @abstractmethod
    def issue_pair(self, user_id: str, version: int) -> TokenPair: ...

    @abstractmethod
    def read(self, token: str | None, kind: TokenKind) -> TokenClaims | None:
        """Claims of a valid token of this kind, None otherwise."""

    @abstractmethod
    def sign_login_attempt(self, attempt: LoginAttempt) -> str: ...

    @abstractmethod
    def read_login_attempt(self, token: str | None) -> LoginAttempt | None: ...
