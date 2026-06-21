import logging

from fastapi import FastAPI

from routers.transfers import router as transfers_router
from routers.users import router as users_router
from routers.wallets import router as wallets_router
from services.rabbitmq_producer import close_producer, get_producer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn.error")

app = FastAPI()


# Startup and shutdown events for RabbitMQ
@app.on_event("startup")
async def startup_event():
    """Initialize RabbitMQ producer on app startup."""
    try:
        producer = get_producer(
            host="localhost",  # Configure with your RabbitMQ host
            port=5672,
            username="guest",
            password="guest",
            virtual_host="/",
        )
        # Declare queues
        producer.declare_queue("user_events")
        producer.declare_queue("wallet_events")
        producer.declare_queue("transfer_events")
        logger.info("RabbitMQ producer initialized")
    except Exception as e:
        logger.error(f"Failed to initialize RabbitMQ producer: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Close RabbitMQ connection on app shutdown."""
    close_producer()
    logger.info("RabbitMQ producer closed")


@app.get("/")
def root():
    return {"message": "hellooo"}


app.include_router(users_router)
app.include_router(wallets_router)
app.include_router(transfers_router)
