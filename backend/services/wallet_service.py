"""Wallet service with async database operations and RabbitMQ event publishing."""
from __future__ import annotations

from decimal import Decimal
import logging
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from constants.constants import (
    FAILED_TO_QUEUE_CREATE_WALLET_EVENT,
    FAILED_TO_QUEUE_DELETE_EVENT_FOR_WALLET,
    FAILED_TO_QUEUE_UPDATE_EVENT_FOR_WALLET,
)
from errors.exceptions import QueueError, UserNotFound, WalletNotFound
from models.wallet_models import Wallet, WalletInfo, WalletUpdate
from repository.database import async_session
from messaging.rabbitmq_producer import get_producer
from services.user_service import get_existing_user_by_id

logger = logging.getLogger(__name__)


async def get_wallets_service(session: AsyncSession) -> List[WalletInfo]:
    """Retrieve all wallets from the database."""
    result = await session.execute(select(Wallet))
    wallets = result.scalars().all()
    return [
        WalletInfo(id=wallet.id, user_id=wallet.user_id, balance=wallet.balance)
        for wallet in wallets
    ]


async def get_wallet_service(session: AsyncSession, wallet_id: int) -> Optional[Wallet]:
    """Retrieve a single wallet by ID."""
    return await session.get(Wallet, wallet_id)


async def get_existing_wallet_by_id(wallet_id: int) -> Optional[Wallet]:
    """Return a wallet by its database ID, or None if it does not exist."""
    async with async_session() as session:
        return await session.get(Wallet, wallet_id)


async def create_wallet_service(user_id: str, balance) -> None:
    """Consumer side: insert a wallet. Errors propagate so the event is dead-lettered."""
    async with async_session() as session:
        session.add(Wallet(user_id=user_id, balance=Decimal(str(balance))))
        await session.commit()


async def update_wallet_service(wallet_id: int, balance) -> None:
    """Consumer side: set a wallet's balance. Errors propagate so the event is dead-lettered."""
    async with async_session() as session:
        wallet_db = await session.get(Wallet, wallet_id)
        if not wallet_db:
            raise WalletNotFound(wallet_id)
        wallet_db.balance = Decimal(str(balance))
        await session.commit()


async def delete_wallet_service(wallet_id: int) -> None:
    """Consumer side: delete a wallet (no-op if already gone). Errors propagate so the event is dead-lettered."""
    async with async_session() as session:
        wallet_db = await session.get(Wallet, wallet_id)
        if wallet_db is None:
            logger.info(f"Wallet {wallet_id} not found, skipping delete")
            return
        await session.delete(wallet_db)
        await session.commit()


async def publish_create_wallet(user_id: str, balance: Decimal) -> None:
    """Publish wallet creation event to RabbitMQ; the database assigns the wallet id."""
    if not await get_existing_user_by_id(user_id):
        raise UserNotFound(user_id)
    producer = await get_producer()
    ok = await producer.publish_wallet_event(
        event_type="created",
        wallet_id=None,
        wallet_data={
            "user_id": user_id,
            "balance": float(balance),
        },
    )
    if not ok:
        raise QueueError(FAILED_TO_QUEUE_CREATE_WALLET_EVENT.format(user_id=user_id))


async def publish_update_wallet(wallet: WalletUpdate) -> None:
    """Publish wallet update event to RabbitMQ."""
    if not await get_existing_wallet_by_id(wallet.id):
        raise WalletNotFound(wallet.id)
    producer = await get_producer()
    ok = await producer.publish_wallet_event(
        event_type="updated",
        wallet_id=wallet.id,
        wallet_data={
            "balance": float(wallet.balance),
        },
    )
    if not ok:
        raise QueueError(
            FAILED_TO_QUEUE_UPDATE_EVENT_FOR_WALLET.format(wallet_id=wallet.id)
        )


async def publish_delete_wallets(wallet_ids: List[int]) -> None:
    """Publish wallet deletion events to RabbitMQ."""
    producer = await get_producer()
    for wallet_id in wallet_ids:
        ok = await producer.publish_wallet_event(
            event_type="deleted",
            wallet_id=wallet_id,
            wallet_data={"id": wallet_id},
        )
        if not ok:
            raise QueueError(
                FAILED_TO_QUEUE_DELETE_EVENT_FOR_WALLET.format(wallet_id=wallet_id)
            )
