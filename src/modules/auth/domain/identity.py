from dataclasses import dataclass


@dataclass(frozen=True)
class ExternalIdentity:
    """Who the identity provider says is signing in."""

    issuer: str
    subject: str
    email: str
    display_name: str
    email_verified: bool | None
    """None when the provider does not say."""
