import asyncio
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from errors.exceptions import register_exception_handlers
from routers.transfers import router as transfers_router
from routers.users import router as users_router
from routers.wallets import router as wallets_router
from routers.chat import router as chat_router
from routers.demo_wallet_chat import router as demo_wallet_chat_router
from messaging.rabbitmq_producer import close_producer, get_producer
from messaging.rabbitmq_consumer import RabbitMQConsumer, UserEventHandler, WalletEventHandler
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn.error")

app = FastAPI()
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
    expose_headers=["Retry-After", "X-Transfer-Backpressure", "Server-Timing"],
)
register_exception_handlers(app)

consumer: RabbitMQConsumer | None = None
consumer_task: asyncio.Task | None = None


async def run_consumer():
    global consumer
    consumer = RabbitMQConsumer()
    consumer.register_handler("user_events", UserEventHandler())
    consumer.register_handler("wallet_events", WalletEventHandler())
    await consumer.start_consuming(["user_events", "wallet_events"])

@app.on_event("startup")
async def startup_event():
    """Initialize RabbitMQ producer on app startup."""
    global consumer_task
    try:
        producer = await get_producer()
        # Declare queues + dead-letter topology
        await producer.declare_topology()
        logger.info("RabbitMQ producer initialized")
        consumer_task = asyncio.create_task(run_consumer())
        logger.info("RabbitMQ consumer started in background task")
    except Exception as e:
        logger.error(f"Failed to initialize RabbitMQ producer: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Close RabbitMQ connection on app shutdown."""
    global consumer_task
    if consumer_task is not None:
        consumer_task.cancel()
        try:
            await consumer_task
        except asyncio.CancelledError:
            pass
    if consumer is not None:
        await consumer.stop_consuming()
    await close_producer()
    logger.info("RabbitMQ producer closed")


@app.get("/")
def root():
    return {"message": "hellooo"}


app.include_router(users_router)
app.include_router(wallets_router)
app.include_router(transfers_router)
app.include_router(chat_router)
app.include_router(demo_wallet_chat_router)
