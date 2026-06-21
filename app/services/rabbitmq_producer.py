import json
import logging
from contextlib import contextmanager
from typing import Any, Dict, Optional

import pika

logger = logging.getLogger(__name__)


class RabbitMQProducer:
    """
    A RabbitMQ producer for publishing messages to various queues.
    Handles connection pooling and provides methods to publish events.
    """

    def __init__(
        self,
        host: str = "localhost",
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

    def connect(self) -> None:
        """Establish connection to RabbitMQ server."""
        try:
            credentials = pika.PlainCredentials(self.username, self.password)
            parameters = pika.ConnectionParameters(
                host=self.host,
                port=self.port,
                virtual_host=self.virtual_host,
                credentials=credentials,
                connection_attempts=3,
                retry_delay=2,
            )
            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()
            logger.info(f"Connected to RabbitMQ at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise

    def disconnect(self) -> None:
        """Close RabbitMQ connection."""
        try:
            if self.connection and not self.connection.is_closed:
                self.connection.close()
                logger.info("Disconnected from RabbitMQ")
        except Exception as e:
            logger.error(f"Error closing RabbitMQ connection: {e}")

    @contextmanager
    def get_channel(self):
        """Context manager to ensure proper channel handling."""
        if self.connection is None or self.connection.is_closed:
            self.connect()
        try:
            yield self.channel
        except Exception as e:
            logger.error(f"Channel error: {e}")
            raise

    def declare_queue(self, queue_name: str, durable: bool = True) -> None:
        """
        Declare a queue for publishing messages.

        Args:
            queue_name: Name of the queue
            durable: If True, queue survives broker restarts
        """
        try:
            with self.get_channel() as channel:
                channel.queue_declare(queue=queue_name, durable=durable)
                logger.info(f"Declared queue: {queue_name}")
        except Exception as e:
            logger.error(f"Failed to declare queue {queue_name}: {e}")
            raise

    def publish_message(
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
            with self.get_channel() as channel:
                channel.basic_publish(
                    exchange="",
                    routing_key=routing_key,
                    body=json.dumps(message),
                    properties=pika.BasicProperties(
                        delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE,
                        content_type="application/json",
                    ),
                )
                logger.info(f"Published message to {queue_name}: {message}")
                return True
        except Exception as e:
            logger.error(f"Failed to publish message to {queue_name}: {e}")
            return False

    def publish_user_event(self, event_type: str, user_id: int, user_data: Dict[str, Any]) -> bool:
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
        return self.publish_message("user_events", message)

    def publish_wallet_event(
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
        return self.publish_message("wallet_events", message)

    def publish_transfer_event(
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
        return self.publish_message("transfer_events", message)


# Global producer instance
_producer: Optional[RabbitMQProducer] = None


def get_producer(
    host: str = "localhost",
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
        _producer.connect()
    return _producer


def close_producer() -> None:
    """Close the global producer connection."""
    global _producer
    if _producer is not None:
        _producer.disconnect()
        _producer = None
