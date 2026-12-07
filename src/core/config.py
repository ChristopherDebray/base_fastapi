"""Application settings, read from the environment and validated by pydantic.

This is the only place where environment variables are read.
"""

from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


@dataclass(frozen=True)
class EmailConfig:
    host: str | None
    port: int
    sender: str | None
    user: str | None = None
    password: str | None = None
    starttls: bool = True


@dataclass(frozen=True)
class OidcConfig:
    """Sign-in through an OpenID Connect provider."""

    issuer_url: str
    client_id: str
    client_secret: str
    redirect_uri: str
    restricts_domains: bool = False


@dataclass(frozen=True)
class NotificationConfig:
    """Teams notifications, delivered through Power Automate flows."""

    project_name: str = "app"
    direct_webhook_url: str | None = None
    group_chat_webhook_url: str | None = None
    channel_webhook_url: str | None = None
    webhook_secret: str | None = None
    project_team_chat_id: str | None = None

    @property
    def is_direct_message_available(self) -> bool:
        """Check if the direct message flow is configured (URL and secret)."""
        return bool(self.direct_webhook_url and self.webhook_secret)


def _split(values: str) -> list[str]:
    return [value.strip() for value in values.split(",") if value.strip()]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "app"
    ENVIRONMENT: Literal["local", "staging", "production"] = "local"
    DEBUG: bool = False
    DATABASE_URL: str
    # Signs the session cookies: long, random, different per environment.
    SECRET_KEY: str = Field(min_length=32)

    # Comma separated origins of the front-ends allowed to call the API.
    ALLOWED_ORIGINS: str = "http://localhost:3000"
    DOCS_USERNAME: str = ""
    DOCS_PASSWORD: str = ""

    OIDC_ISSUER_URL: str = ""
    OIDC_CLIENT_ID: str = ""
    OIDC_CLIENT_SECRET: str = ""
    OIDC_REDIRECT_URI: str = "http://localhost:8000/auth/callback"
    # Where the browser goes once signed in.
    AUTH_SUCCESS_URL: str = "http://localhost:3000"
    # Comma separated. Promoted to administrator at their first sign-in.
    AUTH_ADMIN_EMAILS: str = ""
    # Comma separated. Empty: every account of the provider may sign in.
    AUTH_ALLOWED_EMAIL_DOMAINS: str = ""

    # Empty: message queue disabled.
    RABBITMQ_URL: str = ""

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_STARTTLS: bool = True
    EMAIL_FROM: str = ""

    NOTIFICATION_PROJECT_NAME: str = "app"
    TEAMS_WEBHOOK_SECRET: str = ""
    TEAMS_DIRECT_WEBHOOK_URL: str = ""
    TEAMS_GROUP_CHAT_WEBHOOK_URL: str = ""
    TEAMS_CHANNEL_WEBHOOK_URL: str = ""
    TEAMS_PROJECT_TEAM_CHAT_ID: str = ""

    @field_validator("ALLOWED_ORIGINS")
    @classmethod
    def _reject_wildcard(cls, value: str) -> str:
        if "*" in value:
            raise ValueError("list the origins: '*' is unsafe with cookies")
        return value

    @property
    def allowed_origins(self) -> list[str]:
        return _split(self.ALLOWED_ORIGINS)

    @property
    def admin_emails(self) -> frozenset[str]:
        return frozenset(_split(self.AUTH_ADMIN_EMAILS.lower()))

    @property
    def allowed_email_domains(self) -> frozenset[str]:
        return frozenset(_split(self.AUTH_ALLOWED_EMAIL_DOMAINS.lower()))

    @property
    def oidc(self) -> OidcConfig:
        return OidcConfig(
            issuer_url=self.OIDC_ISSUER_URL,
            client_id=self.OIDC_CLIENT_ID,
            client_secret=self.OIDC_CLIENT_SECRET,
            redirect_uri=self.OIDC_REDIRECT_URI,
            restricts_domains=bool(self.allowed_email_domains),
        )

    @property
    def email(self) -> EmailConfig:
        return EmailConfig(
            host=self.SMTP_HOST or None,
            port=self.SMTP_PORT,
            sender=self.EMAIL_FROM or None,
            user=self.SMTP_USER or None,
            password=self.SMTP_PASSWORD or None,
            starttls=self.SMTP_STARTTLS,
        )

    @property
    def notification(self) -> NotificationConfig:
        return NotificationConfig(
            project_name=self.NOTIFICATION_PROJECT_NAME,
            direct_webhook_url=self.TEAMS_DIRECT_WEBHOOK_URL or None,
            group_chat_webhook_url=self.TEAMS_GROUP_CHAT_WEBHOOK_URL or None,
            channel_webhook_url=self.TEAMS_CHANNEL_WEBHOOK_URL or None,
            webhook_secret=self.TEAMS_WEBHOOK_SECRET or None,
            project_team_chat_id=self.TEAMS_PROJECT_TEAM_CHAT_ID or None,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
