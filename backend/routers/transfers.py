from fastapi import APIRouter, status

from models.wallet_models import TransferRequest
from services.transfer_service import publish_transfer

router = APIRouter(tags=["transfers"])


@router.post("/transfer", status_code=status.HTTP_202_ACCEPTED)
async def transfer_funds(
    transfer: TransferRequest,
):
    """Publish a transfer event and return the initiated transfer details."""
    await publish_transfer(transfer)
    return {
        "message": "Transfer initiated successfully",
        "from_wallet": transfer.from_wallet_id,
        "to_wallet": transfer.to_wallet_id,
        "amount": transfer.amount,
    }
