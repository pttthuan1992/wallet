"""Wallet service with async database operations and RabbitMQ event publishing."""
from __future__ import annotations

from decimal import Decimal
import logging
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants.constants import (
    FAILED_TO_QUEUE_CREATE_WALLET_EVENT,
    FAILED_TO_QUEUE_DELETE_EVENT_FOR_WALLET,
    FAILED_TO_QUEUE_UPDATE_EVENT_FOR_WALLET,
)
from app.errors.exceptions import QueueError, WalletNotFound
from models.wallet_models import Wallet, WalletCreate, WalletInfo, WalletUpdate
from repository.database import async_session
from messaging.rabbitmq_producer import get_producer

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


async def create_wallet_service(wallet: WalletCreate) -> None:
    """Create a new wallet and publish event."""
    async with async_session() as session:
        existing = await session.get(Wallet, wallet.id)
        if existing:
            logger.info(f"Wallet {wallet.id} already exists, skipping create")
            return

        db_wallet = Wallet(id=wallet.id, user_id=wallet.user_id, balance=wallet.balance)
        session.add(db_wallet)
        try:
            await session.commit()
            await session.refresh(db_wallet)
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed creating wallet {wallet.id}: {e}")
            return

    producer = await get_producer()
    await producer.publish_wallet_event(
        event_type="created",
        wallet_id=db_wallet.id,
        wallet_data={
            "id": db_wallet.id,
            "user_id": db_wallet.user_id,
            "balance": float(db_wallet.balance),
        },
    )


async def update_wallet_service(wallet_id: int, balance) -> None:
    """Update a wallet's balance and publish event."""
    async with async_session() as session:
        wallet_db = await session.get(Wallet, wallet_id)
        if not wallet_db:
            logger.info(f"Wallet {wallet_id} not found")
            return

        wallet_db.balance = Decimal(str(balance))
        try:
            await session.commit()
            await session.refresh(wallet_db)
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed updating wallet {wallet_id}: {e}")
            return

        wallet_info = WalletInfo(
            id=wallet_db.id, user_id=wallet_db.user_id, balance=wallet_db.balance
        )

    producer = await get_producer()
    await producer.publish_wallet_event(
        event_type="updated",
        wallet_id=wallet_info.id,
        wallet_data={
            "id": wallet_info.id,
            "user_id": wallet_info.user_id,
            "balance": float(wallet_info.balance),
        },
    )


async def delete_wallets_service(wallet_ids: List[int]) -> None:
    """Delete wallets and publish events."""
    deleted_wallet_ids: List[int] = []

    async with async_session() as session:
        for wallet_id in wallet_ids:
            wallet_db = await session.get(Wallet, wallet_id)
            if wallet_db is None:
                logger.info(f"Wallet {wallet_id} not found, skipping delete")
                continue
            deleted_wallet_ids.append(wallet_db.id)
            await session.delete(wallet_db)

        try:
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed deleting wallets {wallet_ids}: {e}")
            return

    producer = await get_producer()
    for deleted_wallet_id in deleted_wallet_ids:
        await producer.publish_wallet_event(
            event_type="deleted",
            wallet_id=deleted_wallet_id,
            wallet_data={"id": deleted_wallet_id},
        )


async def publish_create_wallet(
    wallet_id: int, user_id: int, balance: Decimal
) -> None:
    """Publish wallet creation event to RabbitMQ."""
    producer = await get_producer()
    ok = await producer.publish_wallet_event(
        event_type="created",
        wallet_id=wallet_id,
        wallet_data={
            "id": wallet_id,
            "user_id": user_id,
            "balance": float(balance),
        },
    )
    if not ok:
        raise QueueError(
            FAILED_TO_QUEUE_CREATE_WALLET_EVENT.format(wallet_id=wallet_id)
        )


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
