"""Port defining the capability to post a message in a shared channel."""

from abc import ABC, abstractmethod
from enum import StrEnum

from src.shared.application.ports.notification_message import NotificationMessage


class MessageChannel(StrEnum):
    """Shared conversations the application can post to, named after their audience.

    Whether a destination is a channel or a group chat is up to the adapter.
    """

    PROJECT_TEAM = "project_team"


class ChannelMessagePort(ABC):
    """Abstract interface for channel messages in the team's messaging tool."""

    @abstractmethod
    async def send(self, channel: MessageChannel, message: NotificationMessage) -> bool:
        """Post a message in the channel.

        Returns True once the message is accepted, False on failure
        (must not raise).
        """
        ...

    @abstractmethod
    def is_available(self, channel: MessageChannel) -> bool:
        """Return True if messages can be posted to this channel."""
        ...
