from abc import ABC, abstractmethod

from src.modules.auth.domain.identity import ExternalIdentity


class IdentityProviderPort(ABC):
    @abstractmethod
    async def authorization_url(
        self, state: str, nonce: str, code_challenge: str
    ) -> str:
        """Page of the provider where the user signs in."""

    @abstractmethod
    async def exchange_code(
        self, code: str, code_verifier: str, nonce: str
    ) -> ExternalIdentity:
        """Turn the callback code into a verified identity."""
