from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.wallet_models import TransferInfo, TransferRequest
from repository.database import get_db
from services.transfer_service import get_transfers_service, publish_transfer

router = APIRouter(tags=["transfers"])


@router.get("/transfers/{wallet_id}", response_model=List[TransferInfo])
async def read_transfers(wallet_id: int, db: AsyncSession = Depends(get_db)):
    """Return all transfers involving the given wallet."""
    return await get_transfers_service(db, wallet_id)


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
