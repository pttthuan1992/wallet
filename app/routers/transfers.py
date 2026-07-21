from fastapi import APIRouter, status
from decimal import Decimal

from models.wallet_models import TransferRequest
from messaging.rabbitmq_producer import get_producer

router = APIRouter(tags=["transfers"])


@router.post("/transfer", status_code=status.HTTP_202_ACCEPTED)
async def transfer_funds(
    transfer: TransferRequest,
):
    """Initiate a transfer between two wallets.
    
    Publishes transfer event to RabbitMQ for asynchronous processing.
    Returns 202 Accepted indicating the request is being processed.
    """
    producer = await get_producer()
    await producer.publish_transfer_event(
        from_wallet_id=transfer.from_wallet_id,
        to_wallet_id=transfer.to_wallet_id,
        amount=float(transfer.amount),
    )
    return {
        "message": "Transfer initiated successfully",
        "from_wallet": transfer.from_wallet_id,
        "to_wallet": transfer.to_wallet_id,
        "amount": transfer.amount,
    }
