from decimal import Decimal
import logging
from typing import List
from uuid import uuid4

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from constants.constants import TRANSFER_AMOUNT_MUST_BE_POSITIVE
from errors.exceptions import AppException, InsufficientBalance, InvalidTransfer, SameWalletTransfer, WalletNotFound
from messaging.queue_config import TRANSFER_DLQ
from messaging.rabbitmq_producer import get_producer
from models.wallet_models import Transfer, TransferRequest, Wallet
from repository.database import async_session

logger = logging.getLogger(__name__)


async def get_transfers_service(session: AsyncSession, wallet_id: int) -> List[Transfer]:
    """Return transfers where the wallet is sender or receiver, newest first."""
    result = await session.execute(
        select(Transfer)
        .where(
            or_(
                Transfer.from_wallet_id == wallet_id,
                Transfer.to_wallet_id == wallet_id,
            )
        )
        .order_by(Transfer.created_at.desc())
    )
    return result.scalars().all()


# async def execute_transfer(transfer: TransferRequest) -> str:
#     """Apply a transfer synchronously. Known errors raise 4xx; unexpected failures go to the DLQ and raise 500."""
#     transfer_id = str(uuid4())
#     try:
#         if await transfer_funds_service(
#             transfer.from_wallet_id, transfer.to_wallet_id, transfer.amount, transfer_id
#         ):
#             return transfer_id
#         error = "commit failed"
#     except AppException:
#         raise
#     except Exception as e:
#         logger.exception(f"Transfer {transfer_id} failed unexpectedly")
#         error = repr(e)

#     parked = await (await get_producer()).publish_message(TRANSFER_DLQ, {
#         "transfer_id": transfer_id,
#         "from_wallet_id": transfer.from_wallet_id,
#         "to_wallet_id": transfer.to_wallet_id,
#         "amount": str(transfer.amount),
#         "error": error,
#     })
#     raise AppException(
#         f"Transfer {transfer_id} failed; " + ("queued for retry" if parked else "not saved")
#     )


async def transfer_funds_service(
    transfer: TransferRequest
) -> str:
    """Execute a funds transfer between wallets while enforcing idempotency and balance checks."""
    from_wallet_id = transfer.from_wallet_id
    to_wallet_id = transfer.to_wallet_id
    amount = transfer.amount
    transfer_id = transfer.transfer_id or str(uuid4())

    if amount <= 0:
        raise InvalidTransfer(TRANSFER_AMOUNT_MUST_BE_POSITIVE)

    async with async_session() as session:
        existing_transfer = await session.execute(
            select(Transfer).where(Transfer.transfer_id == transfer_id)
        )
        if existing_transfer.scalar_one_or_none():
            logger.warning(f"Transfer {transfer_id} already processed, skipping")
            return transfer_id
    
    async with async_session() as session:
        await session.execute(
            select(Wallet)
            .where(Wallet.id.in_([from_wallet_id, to_wallet_id]))
            .order_by(Wallet.id)  # consistent lock order across workers avoids deadlocks
            .with_for_update()
        )

        from_wallet = await session.get(Wallet, from_wallet_id)
        if not from_wallet:
            raise WalletNotFound(message=f"Source wallet {from_wallet_id} not found")

        to_wallet = await session.get(Wallet, to_wallet_id)
        if not to_wallet:
            raise WalletNotFound(message=f"Destination wallet {to_wallet_id} not found")

        if from_wallet.id == to_wallet.id:
            raise SameWalletTransfer()

        from_balance = from_wallet.balance or Decimal("0.00")
        to_balance = to_wallet.balance or Decimal("0.00")

        if from_balance < amount:
            raise InsufficientBalance()

        from_wallet.balance = from_balance - amount
        to_wallet.balance = to_balance + amount
        session.add(
            Transfer(
                transfer_id=transfer_id,
                from_wallet_id=from_wallet_id,
                to_wallet_id=to_wallet_id,
                amount=amount,
                status="completed",
            )
        )
        try:
            await session.commit()
        except Exception as e:
            await session.rollback()
            # A concurrent request with the same transfer_id won the race and already committed.
            if isinstance(e, IntegrityError) and "ix_transfers_transfer_id" in str(e):
                logger.warning(f"Transfer {transfer_id} already processed concurrently, skipping")
                return transfer_id
            logger.exception(f"Transfer {transfer_id} failed to commit")
            parked = await (await get_producer()).publish_message(TRANSFER_DLQ, {
                "transfer_id": transfer_id, "from_wallet_id": from_wallet_id,
                "to_wallet_id": to_wallet_id, "amount": str(amount), "error": repr(e),
            })
            raise AppException(f"Transfer {transfer_id} failed; " + ("queued for retry" if parked else "not saved"))

    return transfer_id
