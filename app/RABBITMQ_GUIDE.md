# RabbitMQ Producer Implementation Guide

## Overview

The RabbitMQ producer has been implemented in `services/rabbitmq_producer.py` and integrated into your FastAPI application.

## Key Features

- **Connection Management**: Handles RabbitMQ connections with automatic reconnection attempts
- **Message Publishing**: JSON-encoded messages with delivery guarantees
- **Event Types**: Specialized methods for user, wallet, and transfer events
- **Singleton Pattern**: Global producer instance for efficient resource usage
- **Error Handling**: Comprehensive logging and exception handling

## Files Modified/Created

### New File
- `app/services/rabbitmq_producer.py` - RabbitMQ producer implementation

### Updated File
- `app/main.py` - Integrated producer initialization, startup/shutdown events, and event publishing in endpoints

## Configuration

Update the RabbitMQ connection parameters in `main.py` startup event:

```python
@app.on_event("startup")
async def startup_event():
    producer = get_producer(
        host="localhost",           # Your RabbitMQ host
        port=5672,                 # Your RabbitMQ port
        username="guest",          # Your RabbitMQ username
        password="guest",          # Your RabbitMQ password
        virtual_host="/",          # Your virtual host
    )
```

## API Reference

### RabbitMQProducer Class

#### `__init__(host, port, username, password, virtual_host)`
Initialize the producer with connection parameters.

#### `connect()`
Establish connection to RabbitMQ server.

#### `disconnect()`
Close RabbitMQ connection.

#### `declare_queue(queue_name, durable=True)`
Declare a queue for publishing messages.

#### `publish_message(queue_name, message, routing_key=None)`
Publish a generic message to a queue.

```python
producer = get_producer()
producer.publish_message(
    queue_name="my_queue",
    message={"key": "value", "timestamp": "2026-06-18"}
)
```

#### `publish_user_event(event_type, user_id, user_data)`
Publish user-related events (created, updated, deleted).

```python
producer.publish_user_event(
    event_type="created",
    user_id=1,
    user_data={"name": "John Doe", "id": 1}
)
```

#### `publish_wallet_event(event_type, wallet_id, wallet_data)`
Publish wallet-related events.

```python
producer.publish_wallet_event(
    event_type="created",
    wallet_id=123,
    wallet_data={"id": 123, "user_id": 1, "balance": 1000.00}
)
```

#### `publish_transfer_event(transfer_id, from_wallet_id, to_wallet_id, amount, status)`
Publish transfer events.

```python
producer.publish_transfer_event(
    transfer_id=1,
    from_wallet_id=123,
    to_wallet_id=456,
    amount=100.50,
    status="completed"
)
```

## Using the Producer in Endpoints

All event publishing is done through the global producer instance:

```python
from services.rabbitmq_producer import get_producer

@app.post("/users")
async def create_user_endpoint(username: str, db: AsyncSession = Depends(get_db)):
    db_user = await create_user(db, username)
    
    # Publish event
    producer = get_producer()
    producer.publish_user_event(
        event_type="created",
        user_id=db_user.id,
        user_data={"name": db_user.name, "id": db_user.id}
    )
    
    return f"User {db_user.name} created"
```

## Example: Consumer Implementation

Here's an example of how to create a consumer to process events:

```python
# File: app/services/rabbitmq_consumer.py
import pika
import json
import logging

logger = logging.getLogger(__name__)

class RabbitMQConsumer:
    def __init__(self, host="localhost", port=5672, username="guest", password="guest"):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.connection = None
        self.channel = None

    def connect(self):
        credentials = pika.PlainCredentials(self.username, self.password)
        parameters = pika.ConnectionParameters(
            host=self.host,
            port=self.port,
            credentials=credentials
        )
        self.connection = pika.BlockingConnection(parameters)
        self.channel = self.connection.channel()

    def start_consuming(self, queue_name, callback):
        self.channel.queue_declare(queue=queue_name, durable=True)
        self.channel.basic_consume(
            queue=queue_name,
            on_message_callback=callback,
            auto_ack=False
        )
        logger.info(f"Started consuming from {queue_name}")
        self.channel.start_consuming()

    def disconnect(self):
        if self.connection and not self.connection.is_closed:
            self.connection.close()

# Usage
def process_user_event(ch, method, properties, body):
    try:
        message = json.loads(body)
        logger.info(f"Received user event: {message}")
        # Process the event
        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        logger.error(f"Error processing message: {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag)

if __name__ == "__main__":
    consumer = RabbitMQConsumer()
    consumer.connect()
    consumer.start_consuming("user_events", process_user_event)
```

## Running the Application

1. **Start RabbitMQ** (if using Docker):
```bash
docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 rabbitmq:3-management
```

2. **Start the FastAPI application**:
```bash
cd app
python -m uvicorn main:app --reload
```

3. **Verify RabbitMQ is working**:
   - Access RabbitMQ Management UI: http://localhost:15672
   - Default credentials: guest / guest

## Best Practices

1. **Connection Pooling**: The producer uses a singleton pattern for efficiency
2. **Error Handling**: All publish operations return boolean success status
3. **Message Format**: Messages are JSON-encoded with timestamps for traceability
4. **Queue Durability**: Queues are durable by default to survive broker restarts
5. **Delivery Guarantee**: Messages use persistent delivery mode
6. **Logging**: All operations are logged for debugging and monitoring

## Troubleshooting

### Connection Refused
- Verify RabbitMQ is running
- Check host, port, and credentials
- Ensure firewall allows connections to port 5672

### Messages Not Published
- Check RabbitMQ logs
- Verify queue names match between producer and consumer
- Check that producer.connect() was called during startup

### Memory Issues
- Implement consumer to process messages
- Set up message TTL (time-to-live) for automatic expiration
- Monitor queue length in RabbitMQ management UI

## Next Steps

1. Implement a consumer service to process events
2. Add persistence for transfer records with transaction IDs
3. Implement retry logic for failed message publishing
4. Add metrics and monitoring for queue depth
5. Set up dead-letter queues for failed messages
