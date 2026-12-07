import pytest

from src.core.config import Settings

URL = "https://flow.example.com/trigger?sig=abc"


def _settings(**values: str) -> Settings:
    return Settings(
        _env_file=None,
        DATABASE_URL="postgresql+asyncpg://user:pass@127.0.0.1/db",
        SECRET_KEY="x" * 32,
        **values,
    )  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("setting", "attribute"),
    [
        ("TEAMS_DIRECT_WEBHOOK_URL", "direct_webhook_url"),
        ("TEAMS_GROUP_CHAT_WEBHOOK_URL", "group_chat_webhook_url"),
        ("TEAMS_CHANNEL_WEBHOOK_URL", "channel_webhook_url"),
        ("TEAMS_WEBHOOK_SECRET", "webhook_secret"),
        ("TEAMS_PROJECT_TEAM_CHAT_ID", "project_team_chat_id"),
    ],
)
@pytest.mark.parametrize(("value", "expected"), [(URL, URL), ("", None)])
def test_teams_setting_is_exposed_or_none_when_empty(
    setting: str, attribute: str, value: str, expected: str | None
) -> None:
    config = _settings(**{setting: value}).notification

    assert getattr(config, attribute) == expected


@pytest.mark.parametrize(
    ("url", "secret", "is_available"),
    [(URL, "s3cret", True), (URL, "", False), ("", "s3cret", False)],
)
def test_direct_messages_need_both_their_url_and_the_secret(
    url: str, secret: str, is_available: bool
) -> None:
    config = _settings(
        TEAMS_DIRECT_WEBHOOK_URL=url, TEAMS_WEBHOOK_SECRET=secret
    ).notification

    assert config.is_direct_message_available is is_available
