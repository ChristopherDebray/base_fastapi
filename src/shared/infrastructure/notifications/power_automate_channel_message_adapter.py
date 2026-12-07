"""Shared messages posted to Teams through Power Automate flows."""

import logging
from collections.abc import Mapping
from dataclasses import dataclass

import httpx

from src.core.config import NotificationConfig, get_settings
from src.shared.application.ports.channel_message_port import (
    ChannelMessagePort,
    MessageChannel,
)
from src.shared.application.ports.notification_message import NotificationMessage
from src.shared.infrastructure.notifications.adaptive_card import build_adaptive_card
from src.shared.infrastructure.notifications.power_automate_flow import post_to_flow
from src.shared.infrastructure.notifications.teams_destinations import (
    TeamsChannel,
    TeamsDestination,
    TeamsGroupChat,
    teams_destinations,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _FlowTarget:
    """The flow to call and the fields telling it where to post."""

    url: str | None
    fields: dict[str, str]


class PowerAutomateChannelMessageAdapter(ChannelMessagePort):
    """Post an Adaptive Card to a Teams group chat or channel.

    Each kind of destination has its own flow.
    """

    def __init__(
        self,
        config: NotificationConfig | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        destinations: Mapping[MessageChannel, TeamsDestination] | None = None,
    ) -> None:
        self._config = config or get_settings().notification
        self._transport = transport
        self._destinations = (
            teams_destinations(self._config) if destinations is None else destinations
        )

    def is_available(self, channel: MessageChannel) -> bool:
        target = self._flow_target(channel)
        return bool(self._config.webhook_secret and target and target.url)

    async def send(self, channel: MessageChannel, message: NotificationMessage) -> bool:
        secret = self._config.webhook_secret
        target = self._flow_target(channel)
        if not secret or not target or not target.url:
            logger.info(
                "Channel %s not configured; skipping subject=%s",
                channel,
                message.subject,
            )
            return False

        payload = {
            "secret": secret,
            **target.fields,
            "card": build_adaptive_card(self._config.project_name, message),
        }
        return await post_to_flow(
            target.url, payload, f"channel message {channel}", self._transport
        )

    def _flow_target(self, channel: MessageChannel) -> _FlowTarget | None:
        match self._destinations.get(channel):
            case TeamsGroupChat(chat_id=chat_id):
                return _FlowTarget(
                    url=self._config.group_chat_webhook_url,
                    fields={"chatId": chat_id},
                )
            case TeamsChannel(team_id=team_id, channel_id=channel_id):
                return _FlowTarget(
                    url=self._config.channel_webhook_url,
                    fields={"channelId": channel_id, "teamId": team_id},
                )
            case None:
                return None
