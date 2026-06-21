from typing import List

from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.user_models import UserInfo
from repository.database import get_db
from services.user_service import (
    create_user_service,
    delete_users_service,
    get_user_service,
    get_users_service,
    publish_create_user,
    publish_delete_users,
    publish_update_user,
    update_user_service,
)

router = APIRouter(tags=["users"])


@router.get("/users", response_model=List[UserInfo])
async def read_users(db: AsyncSession = Depends(get_db)):
    return await get_users_service(db)


@router.get("/user/{user_id}", response_model=UserInfo)
async def read_user(user_id: int, db: AsyncSession = Depends(get_db)):
    user = await get_user_service(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.post("/users")
async def create_user_endpoint(user: UserInfo):
    await publish_create_user(username=user.name)
    return {"message": f"User creation event published for id {user.id}"}

@router.put("/users", status_code=status.HTTP_202_ACCEPTED)
async def update_user(user: UserInfo):
    await publish_update_user(user)
    return {"message": f"User update event published for id {user.id}"}
 
 
@router.delete("/users", status_code=status.HTTP_202_ACCEPTED)
async def delete_users_api(user_ids: List[int] = Body(...)):
    await publish_delete_users(user_ids)