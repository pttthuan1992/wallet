from decimal import Decimal
import logging

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.wallet_models import Transfer, TransferRequest, TransferResult, Wallet
from repository.database import async_session
from messaging.rabbitmq_producer import get_producer

logger = logging.getLogger(__name__)

async def transfer_funds_service(
    from_wallet_id: int, to_wallet_id: int, amount: Decimal, transfer_id: str
) -> bool:
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Transfer amount must be positive")
    
    # Check if transfer already processed (idempotency)
    async with async_session() as session:
        existing_transfer = await session.execute(
            select(Transfer).where(Transfer.transfer_id == transfer_id)
        )
        if existing_transfer.scalar_one_or_none():
            logger.warning(f"Transfer {transfer_id} already processed, skipping")
            return True
    
    async with async_session() as session:
        await session.execute(
            select(Wallet)
            .where(Wallet.id.in_([from_wallet_id, to_wallet_id]))
            .with_for_update()
        )

        from_wallet = await session.get(Wallet, from_wallet_id)
        if not from_wallet:
            raise HTTPException(
                status_code=404,
                detail=f"Source wallet {from_wallet_id} not found",
            )

        to_wallet = await session.get(Wallet, to_wallet_id)
        if not to_wallet:
            raise HTTPException(
                status_code=404,
                detail=f"Destination wallet {to_wallet_id} not found",
            )

        if from_wallet.id == to_wallet.id:
            raise HTTPException(status_code=400, detail="Cannot transfer to the same wallet")

        from_balance = from_wallet.balance or Decimal("0.00")
        to_balance = to_wallet.balance or Decimal("0.00")

        if from_balance < amount:
            raise HTTPException(status_code=400, detail="Insufficient balance")

        from_wallet.balance = from_balance - amount
        to_wallet.balance = to_balance + amount
        try:
            await session.commit()
            await session.refresh(from_wallet)
            await session.refresh(to_wallet)
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed updating wallets from event: {e}")
            return False

    return True
