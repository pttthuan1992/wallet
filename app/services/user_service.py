from typing import List, Optional
import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user_models import User, UserInfo, UserRequest
from messaging.rabbitmq_producer import get_producer
from repository.database import async_session
from app.constants.constants import (
    FAILED_TO_QUEUE_CREATE_USER_EVENT,
    FAILED_TO_QUEUE_DELETE_EVENT_FOR_USER,
    FAILED_TO_QUEUE_UPDATE_EVENT_FOR_USER,
)
from app.errors.exceptions import QueueError, UserAlreadyExists, UserNotFound

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def get_existing_user_by_name(username: str,) -> Optional[User]:
    """Return an existing user matching the supplied username.

    The query is case-insensitive and returns the first matching user.
    """
    async with async_session() as session:
        query = select(User).where(func.upper(User.name) == username.upper())
        result = await session.execute(query)
        return result.scalars().first()

async def get_existing_user_by_id(user_id: int) -> Optional[User]:
    """Return a user by its database ID.

    Returns None when no user exists for the given ID.
    """
    async with async_session() as session:
        return await session.get(User, user_id)

async def get_users_service(session: AsyncSession) -> List[UserInfo]:
    """Retrieve all users and return them as user info objects."""
    result = await session.execute(select(User))
    users = result.scalars().all()
    return [UserInfo(id=user.id, name=user.name) for user in users]


async def get_user_service(session: AsyncSession, user_id: int) -> Optional[User]:
    """Load a single user by ID from the provided session."""
    return await session.get(User, user_id)

async def create_user_service(username: str) -> None:
    """Create a new user record when the username does not already exist."""
    if await get_existing_user_by_name(username):
        logger.info(f"User {username} already exists, skipping create")
        return
    async with async_session() as session:
        user = User(name=username)
        session.add(user)
        try:
            await session.commit()
            await session.refresh(user)
        except Exception as e:
            await session.rollback()
            print(f"Failed creating user {username} from event: {e}")
            logger.warning(f"Failed creating user {username} from event: {e}")


async def update_user_service(user_id: int, username: str) -> None:
    """Update a user's username after validating existence and uniqueness."""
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
    """Delete a user by ID, raising if the delete commit fails."""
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
    """Publish a create-user event to RabbitMQ after ensuring the user does not already exist."""
    if await get_existing_user_by_name(username):
        raise UserAlreadyExists(username)
    producer = await get_producer()
    ok = await producer.publish_user_event(
        event_type="created",
        user_id=None,
        user_data={"username": username},
    )
    if not ok:
        raise QueueError(FAILED_TO_QUEUE_CREATE_USER_EVENT)

async def publish_update_user(user: UserRequest) -> None:
    """Publish a user update event, validating the user exists first."""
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
            raise QueueError(
                FAILED_TO_QUEUE_UPDATE_EVENT_FOR_USER.format(user_id=user.id)
            )

async def publish_delete_users(user_ids: List[int]) -> None:
    """Publish delete events for a list of user IDs."""
    producer = await get_producer()
    for user_id in user_ids:
        delete_success = await producer.publish_user_event(
             event_type="deleted",
             user_id=user_id,
             user_data={},
        )
        if not delete_success:
            raise QueueError(
                FAILED_TO_QUEUE_DELETE_EVENT_FOR_USER.format(user_id=user_id)
            )