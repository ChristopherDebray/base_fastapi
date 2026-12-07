from functools import lru_cache

from src.core.config import get_settings
from src.shared.application.ports.message_publisher_port import MessagePublisherPort
from src.shared.infrastructure.messaging.rabbitmq import RabbitMQPublisher


@lru_cache
def get_message_publisher() -> MessagePublisherPort:
    """One connection shared by the whole process."""
    return RabbitMQPublisher(get_settings().RABBITMQ_URL)
