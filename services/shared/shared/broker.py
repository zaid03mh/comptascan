"""RabbitMQ connection helpers using aio-pika: connect, publish, consume."""

from __future__ import annotations

import os
from typing import Any, Awaitable, Callable

import aio_pika
from aio_pika import DeliveryMode, ExchangeType, Message
from pydantic import BaseModel

from .events import DEAD_LETTER_QUEUE, EXCHANGE_NAME
from .logging import get_logger

logger = get_logger(__name__)

RABBITMQ_URL = os.getenv(
    "RABBITMQ_URL",
    "amqp://{user}:{password}@{host}:{port}/".format(
        user=os.getenv("RABBITMQ_USER", "guest"),
        password=os.getenv("RABBITMQ_PASSWORD", "guest"),
        host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
        port=os.getenv("RABBITMQ_PORT", "5672"),
    ),
)


async def connect() -> aio_pika.abc.AbstractRobustConnection:
    """Open a robust connection to RabbitMQ."""
    connection = await aio_pika.connect_robust(RABBITMQ_URL)
    logger.info("rabbitmq_connected")
    return connection


async def _get_exchange(
    channel: aio_pika.abc.AbstractChannel,
) -> aio_pika.abc.AbstractExchange:
    """Declare (or fetch) the shared topic exchange."""
    return await channel.declare_exchange(
        EXCHANGE_NAME,
        ExchangeType.TOPIC,
        durable=True,
    )


async def publish_event(
    connection: aio_pika.abc.AbstractRobustConnection,
    routing_key: str,
    event: BaseModel,
) -> None:
    """Publish a Pydantic event to the topic exchange.

    Args:
        connection: An open RabbitMQ connection.
        routing_key: Routing key (e.g. ``invoice.uploaded``).
        event: A Pydantic model whose ``.model_dump_json()`` becomes the body.
    """
    async with connection.channel() as channel:
        exchange = await _get_exchange(channel)
        message = Message(
            body=event.model_dump_json().encode(),
            delivery_mode=DeliveryMode.PERSISTENT,
            content_type="application/json",
        )
        await exchange.publish(message, routing_key=routing_key)
        logger.info("event_published", routing_key=routing_key)


async def declare_bound_queue(
    channel: aio_pika.abc.AbstractChannel,
    queue_name: str,
    routing_key: str,
) -> aio_pika.abc.AbstractQueue:
    """Declare a durable queue bound to the shared topic exchange.

    Each service must use its own *queue_name* (e.g. ``ocr-service.invoice.uploaded``):
    the events are published on the exchange, so a queue that is not bound to it
    never receives anything, and two services sharing one queue would split the
    messages between them instead of each receiving a copy.
    """
    exchange = await _get_exchange(channel)
    queue = await channel.declare_queue(queue_name, durable=True)
    await queue.bind(exchange, routing_key=routing_key)
    return queue


async def consume_events(
    connection: aio_pika.abc.AbstractRobustConnection,
    queue_name: str,
    routing_key: str,
    callback: Callable[[aio_pika.abc.AbstractIncomingMessage], Awaitable[Any]],
) -> None:
    """Declare a durable queue bound to the exchange and start consuming.

    The *callback* receives each incoming message and must ``ack`` or ``reject``
    it.  This coroutine runs forever (blocks until the connection closes).

    Args:
        connection: An open RabbitMQ connection.
        queue_name: Name of the queue to declare.
        routing_key: Routing key pattern to bind.
        callback: Async function called for every incoming message.
    """
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=10)

    queue = await declare_bound_queue(channel, queue_name, routing_key)

    logger.info("consuming_started", queue=queue_name, routing_key=routing_key)
    await queue.consume(callback)


async def park_dead_letter(
    connection: aio_pika.abc.AbstractRobustConnection,
    origin_queue: str,
    body: bytes,
    error: str,
) -> None:
    """Range un message impossible à traiter dans la file des messages en échec.

    Rien n'est perdu en silence : le message d'origine est conservé tel quel, avec
    la file d'où il vient et l'erreur, pour être analysé ou republié à la main.
    """
    try:
        async with connection.channel() as channel:
            await channel.declare_queue(DEAD_LETTER_QUEUE, durable=True)
            await channel.default_exchange.publish(
                Message(
                    body=body,
                    delivery_mode=DeliveryMode.PERSISTENT,
                    content_type="application/json",
                    headers={"x-origin-queue": origin_queue, "x-error": error[:500]},
                ),
                routing_key=DEAD_LETTER_QUEUE,
            )
        logger.warning("message_dead_lettered", origin_queue=origin_queue, error=error[:200])
    except Exception as exc:  # dernier recours : au moins une trace exploitable
        logger.error("dead_letter_failed", origin_queue=origin_queue, error=str(exc), body=body[:500])
