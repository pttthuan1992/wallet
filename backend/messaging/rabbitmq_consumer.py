import asyncio
import json
import logging
import os
import sys
from abc import ABC, abstractmethod
from decimal import Decimal
from functools import partial

import aio_pika
from aio_pika.abc import AbstractIncomingMessage

# Ensure the app root is on sys.path so `services` is importable when this
# script is run directly (e.g. `python messaging/rabbitmq_consumer.py`).
# sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.transfer_service import transfer_funds_service
from services.user_service import (create_user_service,
                                    delete_user_service,
                                    update_user_service)
from services.wallet_service import create_wallet_service, delete_wallets_service, update_wallet_service
from messaging.queue_config import declare_topology


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MessageHandler(ABC):
    """Abstract base class for message handlers."""

    @abstractmethod
    async def handle(self, message: dict) -> bool:
        """Handle a message from the queue. Returns True on success."""
        ...


class UserEventHandler(MessageHandler):
    """Handler for user events."""

    async def handle(self, message: dict) -> bool:
        """Process user events (created, updated, deleted) from the queue."""
        try:
            event_type = message.get("event_type")
            user_id = message.get("user_id")
            data = message.get("data")
            logger.info(f"Processing user event: {event_type} for user {user_id}")

            if event_type == "created":
                username = data.get("username") if data else None
                await create_user_service(username=username)
            elif event_type == "updated":
                username = data.get("username") if data else None
                await update_user_service(user_id=user_id, username=username)
            elif event_type == "deleted":
                await delete_user_service(user_id=user_id)
            return True
        except Exception as e:
            logger.error(f"Error processing user event: {e}")
            return False


class WalletEventHandler(MessageHandler):
    """Handler for wallet events."""

    async def handle(self, message: dict) -> bool:
        """Process wallet events (created, updated, deleted) from the queue."""
        try:
            event_type = message.get("event_type")
            wallet_id = message.get("wallet_id")
            data = message.get("data")
            logger.info(f"Processing wallet event: {event_type} for wallet {wallet_id}")

            if event_type == "created":
                await create_wallet_service(
                    wallet_id=wallet_id,
                    user_id=data.get("user_id"),
                    balance=data.get("balance"),
                )
            elif event_type == "updated":
                await update_wallet_service(
                    wallet_id=wallet_id, balance=data.get("balance")
                )
            elif event_type == "deleted":
                await delete_wallets_service(wallet_id=wallet_id)
            return True
        except Exception as e:
            logger.error(f"Error processing wallet event: {e}")
            return False


class TransferEventHandler(MessageHandler):
    """Handler for transfer events."""

    async def handle(self, message: dict) -> bool:
        """Process transfer events and execute fund transfers between wallets."""
        try:
            transfer_id = message.get("transfer_id")
            from_wallet_id = message.get("from_wallet_id")
            to_wallet_id = message.get("to_wallet_id")
            amount = message.get("amount")
            status = message.get("status")
            logger.info(
                f"Processing transfer {transfer_id}: "
                f"{from_wallet_id} -> {to_wallet_id}, Amount: {amount}, Status: {status}"
            )
            await transfer_funds_service(
                from_wallet_id=from_wallet_id,
                to_wallet_id=to_wallet_id,
                amount=Decimal(str(amount)),
                transfer_id=transfer_id,
            )
            return True
        except Exception as e:
            logger.error(f"Error processing transfer event: {e}")
            return False


class RabbitMQConsumer:
    """Async RabbitMQ consumer backed by aio-pika."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 5672,
        username: str = "guest",
        password: str = "guest",
        virtual_host: str = "/",
    ):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.virtual_host = virtual_host
        self.connection: aio_pika.RobustConnection | None = None
        self.channel: aio_pika.abc.AbstractRobustChannel | None = None
        self.handlers: dict[str, MessageHandler] = {}

    async def connect(self) -> None:
        """Connect to RabbitMQ and open a channel for consuming."""
        self.connection = await aio_pika.connect_robust(
            host=self.host,
            port=self.port,
            login=self.username,
            password=self.password,
            virtualhost=self.virtual_host,
        )
        self.channel = await self.connection.channel()
        logger.info(f"Consumer connected to RabbitMQ at {self.host}:{self.port}")

    def register_handler(self, queue_name: str, handler: MessageHandler) -> None:
        """Register a handler instance for a given queue name."""
        self.handlers[queue_name] = handler
        logger.info(f"Registered handler for queue: {queue_name}")

    async def _on_message(
        self, queue_name: str, message: AbstractIncomingMessage
    ) -> None:
        """Handle incoming RabbitMQ messages by dispatching to a registered handler."""
        try:
            data = json.loads(message.body)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse message from {queue_name}: {e}")
            await message.nack(requeue=False)
            return

        handler = self.handlers.get(queue_name)
        if not handler:
            logger.warning(f"No handler registered for queue: {queue_name}")
            await message.nack(requeue=True)
            return

        try:
            success = await handler.handle(data)
        except Exception as e:
            # Unexpected/transient error: requeue once so it can be retried.
            logger.error(f"Error processing message from {queue_name}: {e}")
            await message.nack(requeue=not message.redelivered)
            return

        if success:
            await message.ack()
        else:
            # Handler rejected the message (permanent/business failure, e.g. the
            # record already exists). Do NOT requeue, otherwise the same poison
            # message is redelivered forever in a tight loop. Drop it instead.
            logger.warning(f"Message rejected (not requeued) from {queue_name}")
            await message.nack(requeue=False)

    async def start_consuming(self, queue_names: list, prefetch_count: int = 1) -> None:
        """Start consuming messages from the given queues."""
        if self.connection is None or self.connection.is_closed:
            await self.connect()

        await self.channel.set_qos(prefetch_count=prefetch_count)
        await declare_topology(self.channel)
        for queue_name in queue_names:
            queue = await self.channel.get_queue(queue_name)
            await queue.consume(partial(self._on_message, queue_name))
            logger.info(f"Started consuming from queue: {queue_name}")

        logger.info("Starting RabbitMQ consumer...")
        await asyncio.Future()  # run forever until cancelled

    async def stop_consuming(self) -> None:
        """Stop consuming and close the RabbitMQ connection."""
        try:
            if self.connection and not self.connection.is_closed:
                await self.connection.close()
                logger.info("Consumer stopped")
        except Exception as e:
            logger.error(f"Error stopping consumer: {e}")


async def main() -> None:
    """Start the RabbitMQ consumer when the module is run directly."""
    consumer = RabbitMQConsumer(
        host="localhost", port=5672, username="guest", password="guest"
    )
    consumer.register_handler("user_events", UserEventHandler())
    consumer.register_handler("wallet_events", WalletEventHandler())
    consumer.register_handler("transfer_events", TransferEventHandler())

    try:
        await consumer.start_consuming(
            queue_names=["user_events", "wallet_events", "transfer_events"],
            prefetch_count=1,
        )
    finally:
        await consumer.stop_consuming()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Received interrupt signal, shutting down...")


