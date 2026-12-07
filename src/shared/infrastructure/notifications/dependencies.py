"""Providers to inject the notification ports with ``Depends``."""

from src.shared.application.ports.channel_message_port import ChannelMessagePort
from src.shared.application.ports.direct_message_port import DirectMessagePort
from src.shared.infrastructure.notifications.power_automate_channel_message_adapter import (  # noqa: E501
    PowerAutomateChannelMessageAdapter,
)
from src.shared.infrastructure.notifications.power_automate_direct_message_adapter import (  # noqa: E501
    PowerAutomateDirectMessageAdapter,
)


def get_channel_messages() -> ChannelMessagePort:
    return PowerAutomateChannelMessageAdapter()


def get_direct_messages() -> DirectMessagePort:
    return PowerAutomateDirectMessageAdapter()
