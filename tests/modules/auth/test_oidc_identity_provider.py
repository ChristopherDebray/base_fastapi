import json
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from src.core.config import OidcConfig
from src.modules.auth.infrastructure.oidc_identity_provider import (
    OidcIdentityProvider,
)
from src.shared.exceptions.domain_exceptions import (
    AuthenticationError,
    ProviderNotConfiguredError,
)

ISSUER = "https://idp.test"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
CONFIG = OidcConfig(
    issuer_url=ISSUER,
    client_id="client-1",
    client_secret="client-secret",
    redirect_uri="http://localhost:8000/auth/callback",
)


class FakeIdp:
    """Discovery, keys and token endpoint of an OpenID provider."""

    def __init__(self, signing_key: rsa.RSAPrivateKey = KEY, **claims: object) -> None:
        now = int(time.time())
        self.claims: dict = {
            "iss": ISSUER,
            "aud": "client-1",
            "sub": "subject-1",
            "email": "jane.doe@example.com",
            "name": "Jane Doe",
            "nonce": "nonce-1",
            "iat": now,
            "exp": now + 60,
        } | claims
        self.signing_key = signing_key
        self.token_requests: list[dict] = []
        self.transport = httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json={
                    "issuer": ISSUER,
                    "authorization_endpoint": f"{ISSUER}/authorize",
                    "token_endpoint": f"{ISSUER}/token",
                    "jwks_uri": f"{ISSUER}/keys",
                },
            )
        if path == "/keys":
            jwk = json.loads(RSAAlgorithm.to_jwk(KEY.public_key()))
            return httpx.Response(200, json={"keys": [jwk | {"kid": "k1"}]})
        self.token_requests.append(parse_qs(request.content.decode()))
        id_token = jwt.encode(
            self.claims, self.signing_key, algorithm="RS256", headers={"kid": "k1"}
        )
        return httpx.Response(200, json={"id_token": id_token})


async def _exchange(idp: FakeIdp):
    provider = OidcIdentityProvider(CONFIG, transport=idp.transport)
    return await provider.exchange_code("code-1", "verifier-1", "nonce-1")


async def test_authorization_url_carries_state_nonce_and_pkce() -> None:
    provider = OidcIdentityProvider(CONFIG, transport=FakeIdp().transport)

    url = await provider.authorization_url("state-1", "nonce-1", "challenge-1")

    query = parse_qs(urlsplit(url).query)
    assert url.startswith(f"{ISSUER}/authorize?")
    assert query["state"] == ["state-1"]
    assert query["nonce"] == ["nonce-1"]
    assert query["code_challenge"] == ["challenge-1"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["scope"] == ["openid profile email"]


async def test_exchange_returns_the_identity_and_sends_the_verifier() -> None:
    idp = FakeIdp()

    identity = await _exchange(idp)

    assert (identity.issuer, identity.subject, identity.email) == (
        ISSUER,
        "subject-1",
        "jane.doe@example.com",
    )
    assert idp.token_requests[0]["code_verifier"] == ["verifier-1"]


@pytest.mark.parametrize(
    "idp",
    [
        FakeIdp(nonce="other"),
        FakeIdp(aud="other-client"),
        FakeIdp(iss="https://evil.test"),
        FakeIdp(exp=int(time.time()) - 600),
        FakeIdp(signing_key=OTHER_KEY),
        FakeIdp(email=None),
    ],
    ids=["nonce", "audience", "issuer", "expired", "signature", "no_email"],
)
async def test_exchange_rejects_an_untrustworthy_id_token(idp: FakeIdp) -> None:
    with pytest.raises(AuthenticationError):
        await _exchange(idp)


@pytest.mark.parametrize(
    "issuer",
    [
        "",
        "https://login.microsoftonline.com/common/v2.0",
        "https://login.microsoftonline.com/organizations/v2.0",
    ],
)
async def test_provider_without_a_single_tenant_issuer_is_unavailable(
    issuer: str,
) -> None:
    config = OidcConfig(issuer, "client-1", "secret", CONFIG.redirect_uri)
    provider = OidcIdentityProvider(config)

    with pytest.raises(ProviderNotConfiguredError):
        await provider.authorization_url("s", "n", "c")


async def test_google_without_an_allowed_domain_is_unavailable() -> None:
    config = OidcConfig(
        "https://accounts.google.com", "client-1", "secret", CONFIG.redirect_uri
    )

    with pytest.raises(ProviderNotConfiguredError):
        await OidcIdentityProvider(config).authorization_url("s", "n", "c")
