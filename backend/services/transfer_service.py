from decimal import Decimal
import logging
from typing import List
from uuid import uuid4

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from constants.constants import FAILED_TO_QUEUE_TRANSFER_EVENT, TRANSFER_AMOUNT_MUST_BE_POSITIVE
from errors.exceptions import InsufficientBalance, InvalidTransfer, QueueError, SameWalletTransfer, WalletNotFound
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


async def publish_transfer(transfer: TransferRequest) -> None:
    """Validate and publish a transfer event to RabbitMQ."""
    if transfer.amount <= 0:
        raise InvalidTransfer(TRANSFER_AMOUNT_MUST_BE_POSITIVE)
    if transfer.from_wallet_id == transfer.to_wallet_id:
        raise SameWalletTransfer()

    producer = await get_producer()
    ok = await producer.publish_transfer_event(
        transfer_id=str(uuid4()),
        from_wallet_id=transfer.from_wallet_id,
        to_wallet_id=transfer.to_wallet_id,
        amount=float(transfer.amount),
        status="pending",
    )
    if not ok:
        raise QueueError(FAILED_TO_QUEUE_TRANSFER_EVENT)


async def transfer_funds_service(
    from_wallet_id: int, to_wallet_id: int, amount: Decimal, transfer_id: str
) -> bool:
    """Execute a funds transfer between wallets while enforcing idempotency and balance checks."""
    if amount <= 0:
        raise InvalidTransfer(TRANSFER_AMOUNT_MUST_BE_POSITIVE)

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
            await session.refresh(from_wallet)
            await session.refresh(to_wallet)
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed updating wallets from event: {e}")
            return False

    return True
