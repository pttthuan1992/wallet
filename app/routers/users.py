from typing import List

from fastapi import APIRouter, Body, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.user_models import CreateUserRequest, UserInfo, UserRequest
from repository.database import get_db
from app.errors.exceptions import UserNotFound
from services.user_service import (
    get_user_service,
    get_users_service,
    publish_create_user,
    publish_delete_users,
    publish_update_user,
)

router = APIRouter(tags=["users"])


@router.get("/users", response_model=List[UserInfo])
async def read_users(db: AsyncSession = Depends(get_db)):
    """Return all users."""
    return await get_users_service(db)


@router.get("/user/{user_id}", response_model=UserInfo)
async def read_user(user_id: int, db: AsyncSession = Depends(get_db)):
    """Return a user by its ID, or raise UserNotFound if not found."""
    user = await get_user_service(db, user_id)
    if user is None:
        raise UserNotFound(user_id)
    return user

@router.post("/user", status_code=status.HTTP_201_CREATED)
async def create_user_endpoint(user: CreateUserRequest):
    """Create a new user by publishing a create event."""
    await publish_create_user(username=user.name)
    return {"message": f"User '{user.name}' created successfully!"}

@router.put("/user", status_code=status.HTTP_200_OK)
async def update_user(user: UserRequest):
    """Publish an update event for a user."""
    await publish_update_user(user)
    return {"message": f"User '{user.name}' updated successfully!"}
 
 
@router.delete("/users", status_code=status.HTTP_200_OK)
async def delete_users_api(user_ids: List[int] = Body(...)):
    """Publish delete events for multiple users."""
    await publish_delete_users(user_ids)
    return "OK"