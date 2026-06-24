import asyncio
import logging
import threading

from fastapi import FastAPI

from routers.transfers import router as transfers_router
from routers.users import router as users_router
from routers.wallets import router as wallets_router
from messaging.rabbitmq_producer import close_producer, get_producer
from messaging.rabbitmq_consumer import RabbitMQConsumer, UserEventHandler, WalletEventHandler, TransferEventHandler
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn.error")

app = FastAPI()

def start_consumer():
     loop = asyncio.new_event_loop()
     asyncio.set_event_loop(loop)
     consumer = RabbitMQConsumer()
     consumer.register_handler("user_events", UserEventHandler())
     consumer.register_handler("wallet_events", WalletEventHandler())
     consumer.register_handler("transfer_events", TransferEventHandler())
     consumer.start_consuming(["user_events", "wallet_events", "transfer_events"])

# Startup and shutdown events for RabbitMQ
@app.on_event("startup")
async def startup_event():
    """Initialize RabbitMQ producer on app startup."""
    try:
        producer = await get_producer()
        # Declare queues
        await producer.declare_queue("user_events")
        await producer.declare_queue("wallet_events")
        await producer.declare_queue("transfer_events")
        logger.info("RabbitMQ producer initialized")
        thread = threading.Thread(target=start_consumer, daemon=True)
        thread.start()
        logger.info("RabbitMQ consumer started in background thread")
    except Exception as e:
        logger.error(f"Failed to initialize RabbitMQ producer: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Close RabbitMQ connection on app shutdown."""
    await close_producer()
    logger.info("RabbitMQ producer closed")


@app.get("/")
def root():
    return {"message": "hellooo"}


app.include_router(users_router)
app.include_router(wallets_router)
app.include_router(transfers_router)
