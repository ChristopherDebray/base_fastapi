"""RabbitMQ publishing, and the retry rules applied to consumed messages."""

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

import aio_pika
from aio_pika.abc import AbstractChannel, AbstractRobustConnection

from src.shared.application.ports.message_publisher_port import MessagePublisherPort

logger = logging.getLogger(__name__)

# Keeps this application's queues apart when a broker is shared.
QUEUE_PREFIX = "app."
MAX_RETRIES = 5
RETRY_HEADER = "x-retry-count"
_CONNECT_TIMEOUT_SECONDS = 10

Handler = Callable[[dict[str, Any]], Awaitable[None]]
Republish = Callable[[str, bytes, dict[str, Any]], Awaitable[None]]


def queue_name(name: str) -> str:
    return f"{QUEUE_PREFIX}{name}"


async def publish_to(
    channel: AbstractChannel, queue: str, body: bytes, headers: dict[str, Any]
) -> None:
    """Store a persistent message in a durable queue, declared if needed."""
    await channel.declare_queue(queue, durable=True)
    await channel.default_exchange.publish(
        aio_pika.Message(
            body=body,
            headers=headers,
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        ),
        routing_key=queue,
    )


async def handle_delivery(
    delivery: Any, handler: Handler, queue: str, republish: Republish
) -> None:
    """Run the handler. A failure is retried, then parked in ``<queue>.dead``.

    The message is acknowledged only once handled or stored again, so that it is
    never lost. Handlers may receive a message twice: make them idempotent.
    """
    dead_queue = f"{queue}.dead"
    headers = dict(delivery.headers or {})
    try:
        message = json.loads(delivery.body)
    except ValueError:
        logger.error("Unreadable message moved to %s", dead_queue)
        await republish(dead_queue, delivery.body, headers)
        await delivery.ack()
        return

    try:
        await handler(message)
    except Exception:
        retries = int(headers.get(RETRY_HEADER, 0))
        logger.exception("Handler of %s failed (retry %s)", queue, retries)
        if retries >= MAX_RETRIES:
            await republish(dead_queue, delivery.body, headers)
        else:
            await republish(queue, delivery.body, {RETRY_HEADER: retries + 1})
    await delivery.ack()


class RabbitMQPublisher(MessagePublisherPort):
    """Connects on first use: the API starts even when the broker is down."""

    def __init__(self, url: str) -> None:
        self._url = url
        self._connection: AbstractRobustConnection | None = None
        self._lock = asyncio.Lock()

    async def publish(self, queue: str, message: dict[str, Any]) -> None:
        async with (await self._connect()).channel() as channel:
            body = json.dumps(message).encode()
            await publish_to(channel, queue_name(queue), body, {})

    async def take(self, full_queue_name: str, timeout: float) -> bytes:
        """Remove and return one message: to inspect a dead letter queue."""
        async with (await self._connect()).channel() as channel:
            queue = await channel.declare_queue(full_queue_name, durable=True)
            async with asyncio.timeout(timeout):
                while True:
                    delivery = await queue.get(fail=False)
                    if delivery:
                        await delivery.ack()
                        return delivery.body
                    await asyncio.sleep(0.1)

    async def delete(self, queue: str) -> None:
        """Drop a queue and its dead letters."""
        async with (await self._connect()).channel() as channel:
            for name in (queue_name(queue), f"{queue_name(queue)}.dead"):
                await channel.queue_delete(name)

    async def close(self) -> None:
        if self._connection:
            await self._connection.close()
            self._connection = None

    async def _connect(self) -> AbstractRobustConnection:
        if not self._url:
            raise RuntimeError("RabbitMQ is not configured (RABBITMQ_URL)")
        async with self._lock:
            if self._connection is None or self._connection.is_closed:
                self._connection = await aio_pika.connect_robust(
                    self._url, timeout=_CONNECT_TIMEOUT_SECONDS
                )
        return self._connection
