from typing import List

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import logging
from decimal import Decimal

from models.user_models import User
from models.wallet_models import Wallet, WalletCreate, WalletInfo
from messaging.rabbitmq_producer import get_producer
from repository.database import async_session

logger = logging.getLogger(__name__)

async def get_wallets_service(session: AsyncSession) -> List[WalletInfo]:
    result = await session.execute(select(Wallet))
    wallets = result.scalars().all()
    return [
        WalletInfo(id=wallet.id, user_id=wallet.user_id, balance=wallet.balance)
        for wallet in wallets
    ]


# async def create_wallet_service(session: AsyncSession, wallet: WalletCreate) -> Wallet:
#     user_db = await session.get(User, wallet.user_id)
#     if not user_db:
#         raise HTTPException(status_code=404, detail="User not found")

#     db_wallet = Wallet(user_id=wallet.user_id, balance=wallet.balance)
#     session.add(db_wallet)
#     await session.commit()
#     await session.refresh(db_wallet)

#     producer = get_producer()
#     producer.publish_wallet_event(
#         event_type="created",
#         wallet_id=db_wallet.id,
#         wallet_data={
#             "id": db_wallet.id,
#             "user_id": db_wallet.user_id,
#             "balance": float(db_wallet.balance),
#         },
#     )
#     return db_wallet


# async def delete_wallets_service(session: AsyncSession, wallet_ids: List[int]) -> None:
#     nonexisted_wallets = set()
#     deleted_wallet_ids: List[int] = []

#     for wallet_id in wallet_ids:
#         wallet_db = await session.get(Wallet, wallet_id)
#         if wallet_db is None:
#             nonexisted_wallets.add(wallet_id)
#         else:
#             deleted_wallet_ids.append(wallet_db.id)
#             await session.delete(wallet_db)

#     await session.commit()

#     producer = get_producer()
#     for deleted_wallet_id in deleted_wallet_ids:
#         producer.publish_wallet_event(
#             event_type="deleted",
#             wallet_id=deleted_wallet_id,
#             wallet_data={"id": deleted_wallet_id},
#         )

#     if nonexisted_wallets:
#         raise HTTPException(
#             status_code=404,
#             detail=f"Wallets with ids {nonexisted_wallets} not found",
#         )


async def create_wallet_from_event(wallet_id: int, user_id: int, balance) -> None:
    async with async_session() as session:
        existing = await session.get(Wallet, wallet_id)
        if existing:
            logger.info(f"Wallet {wallet_id} already exists, skipping create")
            return
        wallet = Wallet(id=wallet_id, user_id=user_id, balance=Decimal(str(balance)))
        session.add(wallet)
        try:
            await session.commit()
            await session.refresh(wallet)
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed creating wallet {wallet_id} from event, likely duplicate: {e}")


async def update_wallet_from_event(wallet_id: int, balance) -> None:
    async with async_session() as session:
        wallet_db = await session.get(Wallet, wallet_id)
        if not wallet_db:
            logger.info(f"Wallet {wallet_id} not found, skipping update")
            return
        wallet_db.balance = Decimal(str(balance))
        try:
            await session.commit()
            await session.refresh(wallet_db)
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed updating wallet {wallet_id} from event: {e}")


async def delete_wallet_from_event(wallet_id: int) -> None:
    async with async_session() as session:
        wallet_db = await session.get(Wallet, wallet_id)
        if wallet_db is None:
            logger.info(f"Wallet {wallet_id} not found, skipping delete")
            return
        await session.delete(wallet_db)
        try:
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed deleting wallet {wallet_id} from event: {e}")
