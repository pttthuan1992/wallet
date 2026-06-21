from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from models.wallet_models import TransferRequest, TransferResult
from repository.database import get_db
from services.transfer_service import transfer_funds_service

router = APIRouter(tags=["transfers"])


@router.post("/wallets/transfer", response_model=TransferResult)
async def transfer_wallet(
    transfer: TransferRequest,
    db: AsyncSession = Depends(get_db),
):
    return await transfer_funds_service(db, transfer)
