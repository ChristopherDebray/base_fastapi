from abc import ABC, abstractmethod
from typing import Any


class MessagePublisherPort(ABC):
    @abstractmethod
    async def publish(self, queue: str, message: dict[str, Any]) -> None:
        """Put a message in a queue. Raises if it cannot be stored."""
