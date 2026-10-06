import os
import json
import logging
from typing import Any, Dict, Optional

import aio_pika

from messaging.queue_config import declare_topology

logger = logging.getLogger(__name__)



class RabbitMQProducer:
    """
    A RabbitMQ producer for publishing messages to various queues.
    Handles connection pooling and provides methods to publish events.
    """

    def __init__(
        self,
        host: str = os.getenv("RABBITMQ_HOST", "localhost"),
        port: int = 5672,
        username: str = "guest",
        password: str = "guest",
        virtual_host: str = "/",
    ):
        """
        Initialize RabbitMQ producer with connection parameters.

        Args:
            host: RabbitMQ server hostname
            port: RabbitMQ server port
            username: RabbitMQ username
            password: RabbitMQ password
            virtual_host: RabbitMQ virtual host
        """
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.virtual_host = virtual_host
        self.connection = None
        self.channel = None

    async def connect(self) -> None:
        """Establish connection to RabbitMQ server."""
        try:
            self.connection = await aio_pika.connect_robust(
                host=self.host,
                port=self.port,
                login=self.username,
                password=self.password,
                virtualhost=self.virtual_host,
            )
            self.channel = await self.connection.channel()
            logger.info(f"Connected to RabbitMQ at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise

    async def disconnect(self) -> None:
        """Close RabbitMQ connection."""
        try:
            if self.connection and not self.connection.is_closed:
                await self.connection.close()
                logger.info("Disconnected from RabbitMQ")
        except Exception as e:
            logger.error(f"Error closing RabbitMQ connection: {e}")

    async def _ensure_channel(self) -> aio_pika.abc.AbstractChannel:
        """Ensure an open connection/channel is available and return the channel."""
        if self.connection is None or self.connection.is_closed:
            await self.connect()
        elif self.channel is None or self.channel.is_closed:
            # Connection is alive but the channel was closed (e.g. by a
            # channel-level error). Reopen it instead of reusing the dead one.
            self.channel = await self.connection.channel()
            logger.info("Reopened closed RabbitMQ channel")
        return self.channel

    async def declare_topology(self) -> None:
        """Declare all queues and the dead-letter topology (idempotent)."""
        channel = await self._ensure_channel()
        await declare_topology(channel)
        logger.info("Declared RabbitMQ topology (queues + dead-letter)")

    async def declare_queue(self, queue_name: str, durable: bool = True) -> None:
        """
        Declare a queue for publishing messages.

        Args:
            queue_name: Name of the queue
            durable: If True, queue survives broker restarts
        """
        try:
            channel = await self._ensure_channel()
            await channel.declare_queue(queue_name, durable=durable)
            logger.info(f"Declared queue: {queue_name}")
        except Exception as e:
            logger.error(f"Failed to declare queue {queue_name}: {e}")
            raise

    async def publish_message(
        self,
        queue_name: str,
        message: Dict[str, Any],
        routing_key: Optional[str] = None,
    ) -> bool:
        """
        Publish a message to a queue.

        Args:
            queue_name: Name of the target queue
            message: Dictionary containing message data
            routing_key: Optional routing key (defaults to queue_name)

        Returns:
            True if message was published successfully, False otherwise
        """
        routing_key = routing_key or queue_name
        try:
            channel = await self._ensure_channel()
            await channel.default_exchange.publish(
                aio_pika.Message(
                    body=json.dumps(message).encode(),
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                    content_type="application/json",
                ),
                routing_key=routing_key,
            )
            logger.info(f"Published message to {queue_name}: {message}")
            return True
        except Exception as e:
            logger.error(f"Failed to publish message to {queue_name}: {e}")
            return False

    async def publish_user_event(self, event_type: str, user_id: str, user_data: Dict[str, Any]) -> bool:
        """
        Publish a user-related event.

        Args:
            event_type: Type of event (created, updated, deleted)
            user_id: User ID
            user_data: User data dictionary

        Returns:
            True if published successfully, False otherwise
        """
        message = {
            "event_type": event_type,
            "user_id": user_id,
            "data": user_data,
        }
        return await self.publish_message("user_events", message)

    async def publish_wallet_event(
        self, event_type: str, wallet_id: int, wallet_data: Dict[str, Any]
    ) -> bool:
        """
        Publish a wallet-related event.

        Args:
            event_type: Type of event (created, updated, deleted)
            wallet_id: Wallet ID
            wallet_data: Wallet data dictionary

        Returns:
            True if published successfully, False otherwise
        """
        message = {
            "event_type": event_type,
            "wallet_id": wallet_id,
            "data": wallet_data,
        }
        return await self.publish_message("wallet_events", message)

    async def publish_transfer_event(
        self,
        transfer_id: int,
        from_wallet_id: int,
        to_wallet_id: int,
        amount: float,
        status: str,
    ) -> bool:
        """
        Publish a transfer event.

        Args:
            transfer_id: Transfer ID
            from_wallet_id: Source wallet ID
            to_wallet_id: Destination wallet ID
            amount: Transfer amount
            status: Transfer status (pending, completed, failed)

        Returns:
            True if published successfully, False otherwise
        """
        message = {
            "transfer_id": transfer_id,
            "from_wallet_id": from_wallet_id,
            "to_wallet_id": to_wallet_id,
            "amount": amount,
            "status": status,
        }
        return await self.publish_message("transfer_events", message)


# Global producer instance
_producer: Optional[RabbitMQProducer] = None


async def get_producer(
    host: str = os.getenv("RABBITMQ_HOST", "localhost"),
    port: int = 5672,
    username: str = "guest",
    password: str = "guest",
    virtual_host: str = "/",
) -> RabbitMQProducer:
    """
    Get or create a global RabbitMQ producer instance (singleton pattern).

    Args:
        host: RabbitMQ server hostname
        port: RabbitMQ server port
        username: RabbitMQ username
        password: RabbitMQ password
        virtual_host: RabbitMQ virtual host

    Returns:
        RabbitMQProducer instance
    """
    global _producer
    if _producer is None:
        _producer = RabbitMQProducer(
            host=host, port=port, username=username, password=password, virtual_host=virtual_host
        )
        await _producer.connect()
    return _producer


async def close_producer() -> None:
    """Close the global producer connection."""
    global _producer
    if _producer is not None:
        await _producer.disconnect()
        _producer = None
