from typing import List, Optional
import logging

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user_models import User, UserInfo
from services.rabbitmq_producer import get_producer
from repository.database import async_session
logger = logging.getLogger(__name__)

async def get_users_service(session: AsyncSession) -> List[UserInfo]:
    result = await session.execute(select(User))
    users = result.scalars().all()
    return [UserInfo(id=user.id, name=user.name) for user in users]


async def get_user_service(session: AsyncSession, user_id: int) -> Optional[User]:
    return await session.get(User, user_id)

async def create_user_service(user_id: int, username: str) -> None:
    async with async_session() as session:
        existing_user = await session.get(User, user_id)
        if existing_user:
            logger.info(f"User {user_id} already exists, skipping create")
            return
        user = User(id=user_id, name=username)
        session.add(user)
        try:
            await session.commit()
            await session.refresh(user)
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed creating user {user_id} from event, likely duplicate: {e}")


async def update_user_service(user: UserInfo) -> None:
    async with async_session() as session:
        user_db = await session.get(User, user_id)
        if not user_db:
            logger.info(f"User {user_id} not found, skipping update")
            return
        user_db.name = username
        try:
            await session.commit()
            await session.refresh(user_db)
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed updating user {user_id} from event: {e}")


async def delete_user_service(user_id: int) -> None:
    async with async_session() as session:
        user_db = await session.get(User, user_id)
        if user_db is None:
            logger.info(f"User {user_id} not found, skipping delete")
            return
        await session.delete(user_db)
        try:
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.warning(f"Failed deleting user {user_id} from event: {e}")

async def publish_create_user(username: str) -> User:
    producer = get_producer()
    producer.publish_user_event(
        event_type="created",
        user_id=user_id,
        user_data={"username": username},
    )

async def publish_update_user(user: UserInfo) -> None:
     producer = get_producer()
     producer.publish_user_event(
         event_type="updated",
         user_id=user.id,
         user_data={"username": user.name},
     )


async def publish_delete_users(user_ids: List[int]) -> None:
     producer = get_producer()
     for user_id in user_ids:
         producer.publish_user_event(
             event_type="deleted",
             user_id=user_id,
             user_data={},
         )