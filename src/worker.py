"""Consumer process, run next to the API: ``python -m src.worker``."""

import asyncio
import logging
from collections.abc import Mapping
from functools import partial

import aio_pika

from src.core.config import get_settings
from src.core.logging import configure_logging
from src.shared.infrastructure.messaging.rabbitmq import (
    Handler,
    handle_delivery,
    publish_to,
    queue_name,
)

logger = logging.getLogger(__name__)

# Register each consumer here: {"queue name": async handler}.
HANDLERS: Mapping[str, Handler] = {}

_PREFETCH = 10
_RECONNECT_DELAY_SECONDS = 5


async def consume_once(url: str, handlers: Mapping[str, Handler]) -> None:
    """Consume until the connection or the channel closes."""
    connection = await aio_pika.connect(url)
    async with connection:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=_PREFETCH)
        closed = asyncio.Event()
        channel.close_callbacks.add(lambda *_: closed.set())
        for name, handler in handlers.items():
            queue = await channel.declare_queue(queue_name(name), durable=True)
            await queue.consume(
                partial(
                    handle_delivery,
                    handler=handler,
                    queue=queue.name,
                    republish=partial(publish_to, channel),
                )
            )
            logger.info("Consuming %s", queue.name)
        await closed.wait()


async def run(url: str, handlers: Mapping[str, Handler]) -> None:
    while True:
        try:
            await consume_once(url, handlers)
        except (aio_pika.exceptions.AMQPError, OSError) as error:
            # The error text may contain the broker credentials.
            logger.error("RabbitMQ unavailable: %s", type(error).__name__)
        await asyncio.sleep(_RECONNECT_DELAY_SECONDS)


def main() -> None:
    settings = get_settings()
    configure_logging(settings.DEBUG)
    if not settings.RABBITMQ_URL or not HANDLERS:
        raise SystemExit("Set RABBITMQ_URL and register a handler in src/worker.py")
    asyncio.run(run(settings.RABBITMQ_URL, HANDLERS))


if __name__ == "__main__":
    main()
