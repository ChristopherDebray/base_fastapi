"""OpenID Connect sign-in (authorization code with PKCE).

Works with any provider publishing a discovery document: Entra ID, Google,
Keycloak, Auth0…
"""

import logging
from typing import Any
from urllib.parse import urlencode, urlsplit

import httpx
import jwt

from src.core.config import OidcConfig
from src.modules.auth.application.ports.identity_provider import IdentityProviderPort
from src.modules.auth.domain.identity import ExternalIdentity
from src.shared.exceptions.domain_exceptions import (
    AuthenticationError,
    ExternalServiceError,
    ProviderNotConfiguredError,
)

logger = logging.getLogger(__name__)

_TIMEOUT_SECONDS = 10.0
_SCOPE = "openid profile email"
# Entra aliases accepting accounts of any organisation: emails cannot be trusted.
_MULTI_TENANT_SEGMENTS = frozenset({"common", "organizations", "consumers"})
# Anyone can create such an account: the domains must be restricted.
_PUBLIC_ISSUERS = frozenset({"accounts.google.com"})


class OidcIdentityProvider(IdentityProviderPort):
    def __init__(
        self,
        config: OidcConfig,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._config = config
        self._transport = transport

    async def authorization_url(
        self, state: str, nonce: str, code_challenge: str
    ) -> str:
        async with self._client() as client:
            discovery = await self._discover(client)
        query = {
            "client_id": self._config.client_id,
            "response_type": "code",
            "redirect_uri": self._config.redirect_uri,
            "scope": _SCOPE,
            "state": state,
            "nonce": nonce,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        return f"{discovery['authorization_endpoint']}?{urlencode(query)}"

    async def exchange_code(
        self, code: str, code_verifier: str, nonce: str
    ) -> ExternalIdentity:
        async with self._client() as client:
            discovery = await self._discover(client)
            tokens = await self._json(
                client,
                "POST",
                discovery["token_endpoint"],
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "code_verifier": code_verifier,
                    "redirect_uri": self._config.redirect_uri,
                    "client_id": self._config.client_id,
                    "client_secret": self._config.client_secret,
                },
            )
            keys = await self._json(client, "GET", discovery["jwks_uri"])
        claims = self._verify(tokens.get("id_token"), keys, discovery["issuer"])
        if claims.get("nonce") != nonce:
            raise AuthenticationError("Sign-in could not be verified")
        email = claims.get("email") or claims.get("preferred_username")
        if not email or "@" not in email:
            raise AuthenticationError("The identity provider gave no email")
        return ExternalIdentity(
            issuer=claims["iss"],
            subject=claims["sub"],
            email=email,
            display_name=claims.get("name") or email,
            email_verified=claims.get("email_verified"),
        )

    def _client(self) -> httpx.AsyncClient:
        self._check_configured()
        return httpx.AsyncClient(transport=self._transport, timeout=_TIMEOUT_SECONDS)

    def _check_configured(self) -> None:
        config = self._config
        issuer = urlsplit(config.issuer_url)
        usable = (
            config.issuer_url
            and config.client_id
            and config.client_secret
            and not _MULTI_TENANT_SEGMENTS & set(issuer.path.split("/"))
            and (issuer.hostname not in _PUBLIC_ISSUERS or config.restricts_domains)
        )
        if not usable:
            raise ProviderNotConfiguredError("Sign-in is not configured")

    async def _discover(self, client: httpx.AsyncClient) -> dict[str, Any]:
        base = self._config.issuer_url.rstrip("/")
        document = await self._json(
            client, "GET", f"{base}/.well-known/openid-configuration"
        )
        if str(document.get("issuer", "")).rstrip("/") != base:
            raise ExternalServiceError("Identity provider")
        return document

    async def _json(
        self, client: httpx.AsyncClient, method: str, url: str, **request: Any
    ) -> dict[str, Any]:
        try:
            response = await client.request(method, url, **request)
            response.raise_for_status()
            return dict(response.json())
        except (httpx.HTTPError, ValueError) as error:
            # Responses may hold secrets: log the error type only.
            logger.error("Identity provider call failed: %s", type(error).__name__)
            raise ExternalServiceError("Identity provider") from error

    def _verify(
        self, id_token: str | None, keys: dict[str, Any], issuer: str
    ) -> dict[str, Any]:
        try:
            key_id = jwt.get_unverified_header(id_token or "")["kid"]
            key = jwt.PyJWKSet.from_dict(keys)[key_id]
            return dict(
                jwt.decode(
                    id_token or "",
                    key,
                    algorithms=["RS256"],
                    audience=self._config.client_id,
                    issuer=issuer,
                    options={"require": ["exp", "iat", "sub", "iss", "aud"]},
                )
            )
        except (jwt.PyJWTError, KeyError) as error:
            logger.warning("Rejected id_token: %s", type(error).__name__)
            raise AuthenticationError("Sign-in could not be verified") from error
