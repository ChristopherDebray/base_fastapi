"""Tests for the Power Automate channel message adapter."""

import json
import logging
from typing import cast

import httpx
import pytest

from src.core.config import NotificationConfig
from src.shared.application.ports.channel_message_port import MessageChannel
from src.shared.application.ports.notification_message import NotificationMessage
from src.shared.infrastructure.notifications.adaptive_card import build_adaptive_card
from src.shared.infrastructure.notifications.power_automate_channel_message_adapter import (  # noqa: E501
    PowerAutomateChannelMessageAdapter,
)
from src.shared.infrastructure.notifications.teams_destinations import (
    TeamsChannel,
    TeamsGroupChat,
)

CHANNEL_URL = "https://flow.example.com/channel?api-version=1&sig=TOPSIGNATURE"
GROUP_CHAT_URL = "https://flow.example.com/group?api-version=1&sig=TOPSIGNATURE"
SECRET = "TOPSECRET"
GROUP = MessageChannel.PROJECT_TEAM
CHANNEL = cast(MessageChannel, "announcements")
UNMAPPED = cast(MessageChannel, "alerts")
DESTINATIONS = {
    GROUP: TeamsGroupChat(chat_id="19:team@thread.v2"),
    CHANNEL: TeamsChannel(team_id="team-1", channel_id="19:news@thread.tacv2"),
}
MESSAGE = NotificationMessage(subject="Test", lines=("contenu",))


def _config(**overrides: object) -> NotificationConfig:
    values: dict = dict(
        project_name="app",
        channel_webhook_url=CHANNEL_URL,
        group_chat_webhook_url=GROUP_CHAT_URL,
        webhook_secret=SECRET,
    )
    values.update(overrides)
    return NotificationConfig(**values)


def _adapter(
    requests: list[httpx.Request],
    config: NotificationConfig | None = None,
    status_code: int = 202,
) -> PowerAutomateChannelMessageAdapter:
    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status_code)

    return PowerAutomateChannelMessageAdapter(
        config=config or _config(),
        transport=httpx.MockTransport(handle),
        destinations=DESTINATIONS,
    )


class TestPowerAutomateChannelMessageAdapter:
    @pytest.mark.asyncio
    async def test_send_to_a_group_chat_calls_the_group_chat_flow(self) -> None:
        requests: list[httpx.Request] = []

        sent = await _adapter(requests).send(GROUP, MESSAGE)

        assert sent is True
        [request] = requests
        assert str(request.url) == GROUP_CHAT_URL
        assert json.loads(request.content) == {
            "secret": SECRET,
            "chatId": "19:team@thread.v2",
            "card": build_adaptive_card("app", MESSAGE),
        }

    def test_by_default_the_configured_chat_is_reachable(self) -> None:
        adapter = PowerAutomateChannelMessageAdapter(
            config=_config(project_team_chat_id="19:team@thread.v2")
        )

        assert adapter.is_available(MessageChannel.PROJECT_TEAM) is True

    def test_by_default_a_destination_without_chat_id_is_disabled(self) -> None:
        adapter = PowerAutomateChannelMessageAdapter(config=_config())

        assert adapter.is_available(MessageChannel.PROJECT_TEAM) is False

    @pytest.mark.asyncio
    async def test_send_to_a_channel_calls_the_channel_flow_with_its_team(
        self,
    ) -> None:
        requests: list[httpx.Request] = []

        sent = await _adapter(requests).send(CHANNEL, MESSAGE)

        assert sent is True
        [request] = requests
        assert str(request.url) == CHANNEL_URL
        assert json.loads(request.content) == {
            "secret": SECRET,
            "channelId": "19:news@thread.tacv2",
            "teamId": "team-1",
            "card": build_adaptive_card("app", MESSAGE),
        }

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("destination", "missing"),
        [
            (GROUP, "group_chat_webhook_url"),
            (GROUP, "webhook_secret"),
            (CHANNEL, "channel_webhook_url"),
            (CHANNEL, "webhook_secret"),
        ],
    )
    async def test_send_when_not_configured_calls_nothing_and_returns_false(
        self, destination: MessageChannel, missing: str
    ) -> None:
        requests: list[httpx.Request] = []
        adapter = _adapter(requests, _config(**{missing: None}))

        sent = await adapter.send(destination, MESSAGE)

        assert adapter.is_available(destination) is False
        assert sent is False
        assert requests == []

    @pytest.mark.asyncio
    async def test_send_to_a_destination_without_identifiers_calls_nothing(
        self,
    ) -> None:
        requests: list[httpx.Request] = []
        adapter = _adapter(requests)

        sent = await adapter.send(UNMAPPED, MESSAGE)

        assert adapter.is_available(UNMAPPED) is False
        assert sent is False
        assert requests == []

    def test_a_missing_flow_does_not_disable_the_other_kind(self) -> None:
        adapter = _adapter([], _config(channel_webhook_url=None))

        assert adapter.is_available(GROUP) is True

    @pytest.mark.asyncio
    async def test_send_when_flow_rejects_the_request_returns_false(self) -> None:
        sent = await _adapter([], status_code=500).send(GROUP, MESSAGE)

        assert sent is False

    @pytest.mark.asyncio
    async def test_send_failure_log_names_the_destination(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        await _adapter([], status_code=500).send(CHANNEL, MESSAGE)

        assert "announcements" in caplog.text

    @pytest.mark.asyncio
    async def test_send_never_logs_the_url_signature_nor_the_secret(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.DEBUG)

        await _adapter([]).send(GROUP, MESSAGE)

        assert "sig=***" in caplog.text
        assert "TOPSIGNATURE" not in caplog.text
        assert SECRET not in caplog.text
