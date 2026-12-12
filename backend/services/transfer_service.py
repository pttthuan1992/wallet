from decimal import Decimal
from datetime import datetime, timedelta
import logging
from time import perf_counter
from typing import List
from uuid import uuid4

from sqlalchemy import case, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from constants.constants import TRANSFER_AMOUNT_MUST_BE_POSITIVE
from errors.exceptions import AppException, InsufficientBalance, InvalidTransfer, SameWalletTransfer, WalletNotFound
from messaging.queue_config import TRANSFER_DLQ
from messaging.rabbitmq_producer import get_producer
from models.wallet_models import Transfer, TransferAttempt, TransferRequest, Wallet
from repository.database import async_session

logger = logging.getLogger(__name__)


async def record_transfer_attempt(wallet_id: int) -> int:
    async with async_session() as session:
        async with session.begin():
            # ponytail: serialize attempt counting per wallet; revisit if throughput suffers.
            await session.execute(select(func.pg_advisory_xact_lock(wallet_id)))
            now = (await session.execute(select(func.timezone("UTC", func.clock_timestamp())))).scalar_one()
            session.add(TransferAttempt(from_wallet_id=wallet_id, created_at=now))
            await session.flush()
            count = await session.execute(
                select(func.count(TransferAttempt.id)).where(
                    TransferAttempt.from_wallet_id == wallet_id,
                    TransferAttempt.created_at >= now - timedelta(seconds=60),
                )
            )
            return count.scalar_one()


async def get_pending_transfers_service(session: AsyncSession) -> List[Transfer]:
    result = await session.execute(
        select(Transfer).where(Transfer.status == "pending_review").order_by(Transfer.created_at.desc())
    )
    return result.scalars().all()


async def review_transfer_service(transfer_id: str, approve: bool) -> str:
    async with async_session() as session:
        async with session.begin():
            result = await session.execute(
                select(Transfer).where(Transfer.transfer_id == transfer_id).with_for_update()
            )
            transfer = result.scalar_one_or_none()
            if not transfer:
                raise AppException("Transfer not found", status_code=404)
            if transfer.status != "pending_review":
                raise AppException("Transfer is no longer pending review", status_code=409)
            if not approve:
                transfer.status = "rejected"
                return transfer.status

            await session.execute(
                select(Wallet)
                .where(Wallet.id.in_([transfer.from_wallet_id, transfer.to_wallet_id]))
                .order_by(Wallet.id)
                .with_for_update()
            )
            sender = await session.get(Wallet, transfer.from_wallet_id)
            recipient = await session.get(Wallet, transfer.to_wallet_id)
            if not sender or not recipient:
                raise WalletNotFound(message="A transfer wallet no longer exists")
            if sender.id == recipient.id:
                raise SameWalletTransfer()
            if sender.balance < transfer.amount:
                raise InsufficientBalance()
            sender.balance -= transfer.amount
            recipient.balance += transfer.amount
            transfer.status = "completed"
            return transfer.status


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


async def get_transfer_summary_service(
    session: AsyncSession, wallet_id: int,
    start: datetime | None = None, end: datetime | None = None,
) -> dict:
    query = select(
            func.count(Transfer.id),
            func.coalesce(
                func.sum(case(
                    (Transfer.to_wallet_id == wallet_id, Transfer.amount),
                    else_=Decimal("0.00"),
                )),
                Decimal("0.00"),
            ),
            func.coalesce(
                func.sum(case(
                    (Transfer.from_wallet_id == wallet_id, Transfer.amount),
                    else_=Decimal("0.00"),
                )),
                Decimal("0.00"),
            ),
        ).where(
            Transfer.status == "completed",
            or_(
                Transfer.from_wallet_id == wallet_id,
                Transfer.to_wallet_id == wallet_id,
            ),
        )
    if start is not None:
        query = query.where(Transfer.created_at >= start)
    if end is not None:
        query = query.where(Transfer.created_at < end)
    result = await session.execute(query)
    count, incoming, outgoing = result.one()
    return {
        "transfer_count": count,
        "incoming": str(incoming),
        "outgoing": str(outgoing),
        "net": str(incoming - outgoing),
    }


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
    transfer: TransferRequest, attempts: int = 1, *,
    check_fraud: bool = True,
    benchmark_timing: dict[str, float] | None = None,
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
        if benchmark_timing is not None:
            await session.connection()
            lock_started = perf_counter()
        locked = await session.execute(
            select(Wallet)
            .where(Wallet.id.in_([from_wallet_id, to_wallet_id]))
            .order_by(Wallet.id)  # consistent lock order across workers avoids deadlocks
            .with_for_update()
        )
        if benchmark_timing is not None:
            benchmark_timing["wallet_lock_query_ms"] = (perf_counter() - lock_started) * 1000
        wallets = {wallet.id: wallet for wallet in locked.scalars()}

        existing_transfer = await session.execute(
            select(Transfer).where(Transfer.transfer_id == transfer_id)
        )
        if existing_transfer.scalar_one_or_none():
            logger.warning(f"Transfer {transfer_id} already processed, skipping")
            return transfer_id

        from_wallet = wallets.get(from_wallet_id)
        if not from_wallet:
            raise WalletNotFound(message=f"Source wallet {from_wallet_id} not found")

        to_wallet = wallets.get(to_wallet_id)
        if not to_wallet:
            raise WalletNotFound(message=f"Destination wallet {to_wallet_id} not found")

        if from_wallet.id == to_wallet.id:
            raise SameWalletTransfer()

        from_balance = from_wallet.balance or Decimal("0.00")
        to_balance = to_wallet.balance or Decimal("0.00")

        if from_balance < amount:
            raise InsufficientBalance()

        reasons = []
        if check_fraud and amount >= Decimal("1000000000"):
            reasons.append("Amount >= 1,000,000,000 VND")
        if check_fraud and attempts >= 5:
            reasons.append("At least 5 outgoing attempts in 60 seconds")
        if not reasons:
            from_wallet.balance = from_balance - amount
            to_wallet.balance = to_balance + amount
        session.add(
            Transfer(
                transfer_id=transfer_id,
                from_wallet_id=from_wallet_id,
                to_wallet_id=to_wallet_id,
                amount=amount,
                status="pending_review" if reasons else "completed",
                review_reason="; ".join(reasons) or None,
                note=transfer.note,
                category=transfer.category,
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
                "note": transfer.note, "category": transfer.category,
            })
            raise AppException(f"Transfer {transfer_id} failed; " + ("queued for retry" if parked else "not saved"))

    return transfer_id
