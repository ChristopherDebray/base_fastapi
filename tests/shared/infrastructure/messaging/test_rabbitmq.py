import asyncio
import json
import os
import uuid
from dataclasses import dataclass, field
from unittest.mock import AsyncMock

import aio_pika
import pytest

from src.core.config import get_settings
from src.shared.infrastructure.messaging.rabbitmq import (
    MAX_RETRIES,
    RETRY_HEADER,
    RabbitMQPublisher,
    handle_delivery,
    queue_name,
)
from src.worker import consume_once


@dataclass
class Delivery:
    body: bytes
    headers: dict = field(default_factory=dict)
    ack: AsyncMock = field(default_factory=AsyncMock)


async def _handle(
    delivery: Delivery, handler: AsyncMock
) -> tuple[AsyncMock, AsyncMock]:
    republish = AsyncMock()
    await handle_delivery(delivery, handler, "app.jobs", republish)
    return handler, republish


async def test_handled_message_is_acknowledged() -> None:
    delivery = Delivery(b'{"id": 1}')

    handler, republish = await _handle(delivery, AsyncMock())

    handler.assert_awaited_once_with({"id": 1})
    republish.assert_not_awaited()
    delivery.ack.assert_awaited_once()


async def test_failed_message_goes_back_to_its_queue_with_a_counter() -> None:
    delivery = Delivery(b"{}")

    _, republish = await _handle(delivery, AsyncMock(side_effect=RuntimeError))

    republish.assert_awaited_once_with("app.jobs", b"{}", {RETRY_HEADER: 1})
    delivery.ack.assert_awaited_once()


async def test_message_failing_too_often_goes_to_the_dead_queue() -> None:
    delivery = Delivery(b"{}", {RETRY_HEADER: MAX_RETRIES})

    _, republish = await _handle(delivery, AsyncMock(side_effect=RuntimeError))

    assert republish.await_args.args[0] == "app.jobs.dead"


async def test_unreadable_message_goes_to_the_dead_queue_unhandled() -> None:
    delivery = Delivery(b"not json")

    handler, republish = await _handle(delivery, AsyncMock())

    handler.assert_not_awaited()
    assert republish.await_args.args[0] == "app.jobs.dead"


def test_queue_names_are_prefixed() -> None:
    assert queue_name("jobs") == "app.jobs"


async def test_publisher_without_url_refuses_to_publish() -> None:
    with pytest.raises(RuntimeError):
        await RabbitMQPublisher("").publish("jobs", {})


async def test_published_message_is_consumed_then_dead_lettered() -> None:
    url = get_settings().RABBITMQ_URL
    try:
        await (await aio_pika.connect(url or "amqp://127.0.0.1:1/")).close()
    except (aio_pika.exceptions.AMQPError, OSError):
        if os.environ.get("CI"):
            raise
        pytest.skip("RabbitMQ not available (make db)")
    name = f"test-{uuid.uuid4()}"
    attempts: list[dict] = []
    enough = asyncio.Event()

    async def always_failing(message: dict) -> None:
        attempts.append(message)
        if len(attempts) > MAX_RETRIES:
            enough.set()
        raise RuntimeError("boom")

    publisher = RabbitMQPublisher(url)
    await publisher.publish(name, {"id": 1})
    worker = asyncio.create_task(consume_once(url, {name: always_failing}))
    try:
        await asyncio.wait_for(enough.wait(), 10)
        dead = await publisher.take(f"{queue_name(name)}.dead", timeout=10)
    finally:
        worker.cancel()
        await publisher.delete(name)
        await publisher.close()

    assert json.loads(dead) == {"id": 1}
    assert len(attempts) == MAX_RETRIES + 1
