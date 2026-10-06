from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.wallet_models import TransferInfo, TransferRequest
from repository.database import get_db
from services.transfer_service import transfer_funds_service, get_transfers_service

router = APIRouter(tags=["transfers"])


@router.get("/transfers/{wallet_id}", response_model=List[TransferInfo])
async def read_transfers(wallet_id: int, db: AsyncSession = Depends(get_db)):
    """Return all transfers involving the given wallet."""
    return await get_transfers_service(db, wallet_id)


@router.post("/transfer", status_code=status.HTTP_200_OK)
async def transfer_funds(
    transfer: TransferRequest,
):
    """Apply a transfer and return it once committed."""
    transfer_id = await transfer_funds_service(transfer)
    return {
        "message": "Transfer completed",
        "transfer_id": transfer_id,
        "from_wallet": transfer.from_wallet_id,
        "to_wallet": transfer.to_wallet_id,
        "amount": transfer.amount,
    }
