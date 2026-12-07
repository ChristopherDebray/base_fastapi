from abc import ABC, abstractmethod
from collections.abc import Sequence


class EmailPort(ABC):
    @abstractmethod
    async def send(
        self,
        *,
        to: Sequence[str],
        subject: str,
        html: str,
        text: str | None = None,
        cc: Sequence[str] = (),
        bcc: Sequence[str] = (),
    ) -> bool:
        """Send an email. Returns False on failure (must not raise).

        ``html`` is sent as is: escape any value coming from outside.
        """

    @property
    @abstractmethod
    def is_available(self) -> bool:
        """Return True if this service is configured and ready to send."""
