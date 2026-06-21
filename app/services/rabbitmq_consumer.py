import asyncio
import json
import logging
import sys
from abc import ABC, abstractmethod
from decimal import Decimal

import pika

from app.services.transfer_service import transfer_funds_service
from app.services.user_service import (create_user_from_event,
                                       delete_user_from_event,
                                       update_user_from_event)
from app.services.wallet_service import (create_wallet_from_event,
                                         delete_wallet_from_event,
                                         update_wallet_from_event)
from models.user_models import User

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

class MessageHandler(ABC):
    """Abstract base class for message handlers."""

    @abstractmethod
    def handle(self, message: dict) -> bool:
        """
        Handle a message from the queue.
        
        Args:
            message: Parsed JSON message
            
        Returns:
            True if message was processed successfully, False otherwise
        """
        pass


class UserEventHandler(MessageHandler):
    """Handler for user events."""

    def handle(self, message: dict) -> bool:
        """Process user events (created, updated, deleted)."""
        try:
            event_type = message.get("event_type")
            user_id = message.get("user_id")
            data = message.get("data")
            
            logger.info(f"Processing user event: {event_type} for user {user_id}")
            logger.debug(f"User data: {data}")
            
            if event_type == "created":
                self._handle_user_created(user_id, data)
            elif event_type == "updated":
                self._handle_user_updated(user_id, data)
            elif event_type == "deleted":
                self._handle_user_deleted(user_id)

            return True
        except Exception as e:
            logger.error(f"Error processing user event: {e}")
            return False

    def _handle_user_created(self, user_id: int, data: dict) -> None:
        username = data.get("username") if data else None
        asyncio.run(create_user_from_event(user_id=user_id, username=username))

    def _handle_user_updated(self, user_id: int, data: dict) -> None:
        username = data.get("username") if data else None
        asyncio.run(update_user_from_event(user_id=user_id, username=username))

    def _handle_user_deleted(self, user_id: int) -> None:
        asyncio.run(delete_user_from_event(user_id=user_id))


class WalletEventHandler(MessageHandler):
    """Handler for wallet events."""

    def handle(self, message: dict) -> bool:
        """Process wallet events (created, updated, deleted)."""
        try:
            event_type = message.get("event_type")
            wallet_id = message.get("wallet_id")
            data = message.get("data")
            
            logger.info(f"Processing wallet event: {event_type} for wallet {wallet_id}")
            logger.debug(f"Wallet data: {data}")
            
            if event_type == "created":
                self._handle_wallet_created(wallet_id, data)
            elif event_type == "updated":
                self._handle_wallet_updated(wallet_id, data)
            elif event_type == "deleted":
                self._handle_wallet_deleted(wallet_id)

            return True
        except Exception as e:
            logger.error(f"Error processing wallet event: {e}")
            return False

    def _handle_wallet_created(self, wallet_id: int, data: dict) -> None:
        logger.info(f"Wallet {wallet_id} created for user {data.get('user_id')} with balance {data.get('balance')}")
        asyncio.run(create_wallet_from_event(wallet_id=wallet_id, user_id=data.get("user_id"), balance=data.get("balance")))

    def _handle_wallet_updated(self, wallet_id: int, data: dict) -> None:
        asyncio.run(update_wallet_from_event(wallet_id=wallet_id, balance=data.get("balance")))

    def _handle_wallet_deleted(self, wallet_id: int) -> None:
        asyncio.run(delete_wallet_from_event(wallet_id=wallet_id))


class TransferEventHandler(MessageHandler):
    """Handler for transfer events."""

    def handle(self, message: dict) -> bool:
        """Process transfer events (completed, failed)."""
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
            
            self._handle_transfer_completed(transfer_id, from_wallet_id, to_wallet_id, amount)
            
            return True
        except Exception as e:
            logger.error(f"Error processing transfer event: {e}")
            return False

    def _handle_transfer_completed(
        self, transfer_id: int, from_wallet_id: int, to_wallet_id: int, amount: float
    ) -> None:
        asyncio.run(
                transfer_funds_service(
                    from_wallet_id=from_wallet_id,
                    to_wallet_id=to_wallet_id,
                    amount=Decimal(str(amount)),
                )
            )


class RabbitMQConsumer:
    """
    RabbitMQ consumer for processing messages from queues.
    Supports multiple handlers for different event types.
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
        Initialize RabbitMQ consumer.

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
        self.handlers = {}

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
            logger.info(f"Consumer connected to RabbitMQ at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise

    def disconnect(self) -> None:
        """Close RabbitMQ connection."""
        try:
            if self.connection and not self.connection.is_closed:
                self.connection.close()
                logger.info("Consumer disconnected from RabbitMQ")
        except Exception as e:
            logger.error(f"Error closing RabbitMQ connection: {e}")

    def register_handler(self, queue_name: str, handler: MessageHandler) -> None:
        """
        Register a handler for a specific queue.

        Args:
            queue_name: Name of the queue
            handler: MessageHandler instance to process messages
        """
        self.handlers[queue_name] = handler
        logger.info(f"Registered handler for queue: {queue_name}")

    def _callback_factory(self, queue_name: str):
        """
        Create a callback function for a specific queue.

        Args:
            queue_name: Name of the queue

        Returns:
            Callback function for pika
        """
        def callback(ch, method, properties, body):
            try:
                # Parse message
                message = json.loads(body)
                logger.debug(f"Received message from {queue_name}: {message}")

                # Get handler for this queue
                handler = self.handlers.get(queue_name)
                if not handler:
                    logger.warning(f"No handler registered for queue: {queue_name}")
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                    return

                # Process message
                success = handler.handle(message)

                if success:
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    logger.debug(f"Message acknowledged from {queue_name}")
                else:
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                    logger.warning(f"Message nacked and requeued from {queue_name}")

            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse message from {queue_name}: {e}")
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            except Exception as e:
                logger.error(f"Error processing message from {queue_name}: {e}")
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

        return callback

    def start_consuming(self, queue_names: list, prefetch_count: int = 1) -> None:
        """
        Start consuming messages from registered queues.

        Args:
            queue_names: List of queue names to consume from
            prefetch_count: Number of messages to process at once
        """
        try:
            if not self.connection or self.connection.is_closed:
                self.connect()

            # Set quality of service
            self.channel.basic_qos(prefetch_count=prefetch_count)

            # Declare queues and set up consumers
            for queue_name in queue_names:
                self.channel.queue_declare(queue=queue_name, durable=True)
                callback = self._callback_factory(queue_name)
                self.channel.basic_consume(
                    queue=queue_name,
                    on_message_callback=callback,
                    auto_ack=False,
                )
                logger.info(f"Started consuming from queue: {queue_name}")

            logger.info("Starting RabbitMQ consumer...")
            self.channel.start_consuming()

        except Exception as e:
            logger.error(f"Error starting consumer: {e}")
            raise

    def stop_consuming(self) -> None:
        """Stop consuming messages."""
        try:
            if self.channel:
                self.channel.stop_consuming()
            self.disconnect()
            logger.info("Consumer stopped")
        except Exception as e:
            logger.error(f"Error stopping consumer: {e}")


def main():
    """Run the RabbitMQ consumer."""
    consumer = RabbitMQConsumer(
        host="localhost",
        port=5672,
        username="guest",
        password="guest",
    )

    consumer.register_handler("user_events", UserEventHandler())
    consumer.register_handler("wallet_events", WalletEventHandler())
    consumer.register_handler("transfer_events", TransferEventHandler())

    try:
        consumer.start_consuming(
            queue_names=["user_events", "wallet_events", "transfer_events"],
            prefetch_count=1,
        )
    except KeyboardInterrupt:
        logger.info("Received interrupt signal, shutting down...")
    except Exception as e:
        logger.error(f"Fatal consumer error: {e}")
        sys.exit(1)
    finally:
        consumer.stop_consuming()


if __name__ == "__main__":
    main()


