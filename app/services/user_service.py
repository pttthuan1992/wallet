from typing import List, Optional
import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user_models import User, UserInfo, UserRequest
from messaging.rabbitmq_producer import get_producer
from repository.database import async_session
from exceptions import QueueError, UserAlreadyExists, UserNotFound

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def get_existing_user_by_name(username: str,) -> Optional[User]:
    async with async_session() as session:
        query = select(User).where(func.upper(User.name) == username.upper())
        result = await session.execute(query)
        return result.scalars().first()

async def get_existing_user_by_id(user_id: int) -> Optional[User]:
    async with async_session() as session:
        return await session.get(User, user_id)

async def get_users_service(session: AsyncSession) -> List[UserInfo]:
    result = await session.execute(select(User))
    users = result.scalars().all()
    return [UserInfo(id=user.id, name=user.name) for user in users]


async def get_user_service(session: AsyncSession, user_id: int) -> Optional[User]:
    return await session.get(User, user_id)

async def create_user_service(username: str) -> None:
    if await get_existing_user_by_name(username):
        logger.info(f"User {username} already exists, skipping create")
        return
    async with async_session() as session:
        user = User(name=username)
        # print(f"create_user_service: {user}")
        session.add(user)
        try:
            await session.commit()
            await session.refresh(user)
        except Exception as e:
            await session.rollback()
            print(f"Failed creating user {username} from event: {e}")
            logger.warning(f"Failed creating user {username} from event: {e}")


async def update_user_service(user_id: int, username: str) -> None:
    async with async_session() as session:
        user_db = await session.get(User, user_id)
        if not await get_existing_user_by_id(user_id):
            raise UserNotFound(user_id)
        if await get_existing_user_by_name(username):
            raise UserAlreadyExists(username)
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
            logger.info(f"User {user_id} not found!")
            return
        await session.delete(user_db)
        try:
            await session.commit()
        except Exception as e:
            await session.rollback()
            # Do NOT swallow: re-raise so the consumer nacks the message and it
            # is dead-lettered instead of being acked as a false success.
            logger.error(f"Failed deleting user {user_id} from event: {e}")
            raise

async def publish_create_user(username: str) -> None:
    if await get_existing_user_by_name(username):
        raise UserAlreadyExists(username)
    producer = await get_producer()
    ok = await producer.publish_user_event(
        event_type="created",
        user_id=None,
        user_data={"username": username},
    )
    if not ok:
        raise QueueError("Failed to queue create-user event")

async def publish_update_user(user: UserRequest) -> None:
    if not await get_existing_user_by_id(user.id):
        raise UserNotFound(user.id)
    if await get_existing_user_by_name(user.name):
        raise UserAlreadyExists(user.name)
    producer = await get_producer()
    ok = await producer.publish_user_event(
        event_type="updated",
        user_id=user.id,
        user_data={"username": user.name},
    )
    if not ok:
        raise QueueError(f"Failed to queue update event for user {user.id}")


async def publish_delete_users(user_ids: List[int]) -> None:
     producer = await get_producer()
     for user_id in user_ids:
         ok = await producer.publish_user_event(
             event_type="deleted",
             user_id=user_id,
             user_data={},
         )
         if not ok:
             raise QueueError(f"Failed to queue delete event for user {user_id}")