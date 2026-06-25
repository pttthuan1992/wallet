from __future__ import annotations

from decimal import Decimal
import logging
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.wallet_models import Wallet, WalletCreate, WalletInfo
from repository.database import async_session
from messaging.rabbitmq_producer import get_producer





logger = logging.getLogger(__name__)


async def get_wallets_service(session: AsyncSession) -> List[WalletInfo]:
    result = await session.execute(select(Wallet))
    wallets = result.scalars().all()
    return [
        WalletInfo(id=wallet.id, user_id=wallet.user_id, balance=wallet.balance)
        for wallet in wallets
    ]


async def get_wallet_service(session: AsyncSession, wallet_id: int) -> Optional[Wallet]:
    return await session.get(Wallet, wallet_id)


async def create_wallet_service(wallet: WalletCreate) -> None:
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

        wallet_info = WalletInfo(id=wallet_db.id, user_id=wallet_db.user_id, balance=wallet_db.balance)

    producer = await get_producer()
    await producer.publish_wallet_event(
        event_type="updated",
        wallet_id=wallet_info.id,
        wallet_data={"id": wallet_info.id, "user_id": wallet_info.user_id, "balance": float(wallet_info.balance)},
    )


async def delete_wallets_service(wallet_ids: List[int]) -> None:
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


async def publish_create_wallet(wallet: WalletInfo) -> None:
    producer = await get_producer()
    await producer.publish_wallet_event(
        event_type="created",
        wallet_id=wallet.id,
        wallet_data={
            "id": wallet.id,
            "user_id": wallet.user_id,
            "balance": float(wallet.balance),
        },
    )


async def publish_update_wallet(wallet: WalletInfo) -> None:
    producer = await get_producer()
    await producer.publish_wallet_event(
        event_type="updated",
        wallet_id=wallet.id,
        wallet_data={
            "id": wallet.id,
            "user_id": wallet.user_id,
            "balance": float(wallet.balance),
        },
    )


async def publish_delete_wallets(wallet_ids: List[int]) -> None:
    producer = await get_producer()
    for wallet_id in wallet_ids:
        await producer.publish_wallet_event(
            event_type="deleted",
            wallet_id=wallet_id,
            wallet_data={"id": wallet_id},
        )

