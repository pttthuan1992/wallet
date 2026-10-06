"""Shared RabbitMQ topology (queues + dead-letter setup).

Both the producer and the consumer must declare queues with identical
arguments, otherwise RabbitMQ raises a PRECONDITION_FAILED (406) error.
Centralising the declaration here keeps them in sync.

Rejected messages (nacked with requeue=False) are routed to a dead-letter
exchange and land in a per-queue ``<queue>.dlq`` queue for later inspection,
instead of being silently discarded.
"""

import aio_pika

DLX_NAME = "wallet.dlx"

EVENT_QUEUES = ["user_events", "wallet_events"]
# Transfers run synchronously; unexpected failures are parked here for inspection/replay.
TRANSFER_DLQ = "transfers.dlq"


def dlq_name(queue_name: str) -> str:
    """Return the dead-letter queue name for a given main queue."""
    return f"{queue_name}.dlq"


async def declare_topology(channel: aio_pika.abc.AbstractChannel) -> None:
    """Declare the dead-letter exchange, dead-letter queues and main queues.

    Idempotent: safe to call from both producer and consumer on every startup.
    """
    dlx = await channel.declare_exchange(
        DLX_NAME, aio_pika.ExchangeType.DIRECT, durable=True
    )
    await channel.declare_queue(TRANSFER_DLQ, durable=True)
    for queue_name in EVENT_QUEUES:
        dl_queue = await channel.declare_queue(dlq_name(queue_name), durable=True)
        await dl_queue.bind(dlx, routing_key=dlq_name(queue_name))
        await channel.declare_queue(
            queue_name,
            durable=True,
            arguments={
                "x-dead-letter-exchange": DLX_NAME,
                "x-dead-letter-routing-key": dlq_name(queue_name),
            },
        )
