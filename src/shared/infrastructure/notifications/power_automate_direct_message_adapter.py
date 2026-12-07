"""Direct messages delivered to Teams through a Power Automate flow."""

import logging

import httpx

from src.core.config import NotificationConfig, get_settings
from src.shared.application.ports.direct_message_port import DirectMessagePort
from src.shared.application.ports.notification_message import NotificationMessage
from src.shared.infrastructure.notifications.adaptive_card import build_adaptive_card
from src.shared.infrastructure.notifications.power_automate_flow import post_to_flow

logger = logging.getLogger(__name__)


class PowerAutomateDirectMessageAdapter(DirectMessagePort):
    """Post the recipient and an Adaptive Card to the direct message flow."""

    def __init__(
        self,
        config: NotificationConfig | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._config = config or get_settings().notification
        self._transport = transport

    @property
    def is_available(self) -> bool:
        return self._config.is_direct_message_available

    async def send(self, recipient_email: str, message: NotificationMessage) -> bool:
        url = self._config.direct_webhook_url
        secret = self._config.webhook_secret
        if not url or not secret:
            logger.info(
                "Direct messages not configured; skipping subject=%s", message.subject
            )
            return False

        payload = {
            "secret": secret,
            "recipient": recipient_email,
            "card": build_adaptive_card(self._config.project_name, message),
        }
        return await post_to_flow(url, payload, "direct message", self._transport)
