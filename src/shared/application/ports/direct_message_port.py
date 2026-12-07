"""Port defining the capability to send a private message to one person."""

from abc import ABC, abstractmethod

from src.shared.application.ports.notification_message import NotificationMessage


class DirectMessagePort(ABC):
    """Abstract interface for private messages in the team's messaging tool."""

    @abstractmethod
    async def send(self, recipient_email: str, message: NotificationMessage) -> bool:
        """Send a private message to the person owning this email address.

        Returns True once the message is accepted, False on failure
        (must not raise).
        """
        ...

    @property
    @abstractmethod
    def is_available(self) -> bool:
        """Return True if this service is configured and ready to send."""
        ...
