from typing import List

from fastapi import APIRouter, Body, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.wallet_models import WalletCreate, WalletInfo, WalletUpdate
from repository.database import get_db
from app.errors.exceptions import WalletNotFound
from services.wallet_service import (
    get_wallets_service,
    get_wallet_service,
    publish_create_wallet,
    publish_delete_wallets,
    publish_update_wallet,
)

router = APIRouter(tags=["wallets"])


@router.get("/wallets", response_model=List[WalletInfo])
async def read_wallets(db: AsyncSession = Depends(get_db)):
    """Return all wallets."""
    return await get_wallets_service(db)


@router.get("/wallet/{wallet_id}", response_model=WalletInfo)
async def read_wallet(wallet_id: int, db: AsyncSession = Depends(get_db)):
    """Return a wallet by ID, or raise WalletNotFound if missing."""
    wallet = await get_wallet_service(db, wallet_id)
    if wallet is None:
        raise WalletNotFound(wallet_id)
    return WalletInfo(id=wallet.id, user_id=wallet.user_id, balance=wallet.balance)


@router.post("/wallet", status_code=status.HTTP_201_CREATED)
async def create_wallet_endpoint(wallet: WalletCreate):
    """Publish a wallet create event for the provided wallet payload."""
    await publish_create_wallet(
        wallet_id=wallet.user_id,
        user_id=wallet.user_id,
        balance=wallet.balance,
    )
    return {"message": f"Wallet for user {wallet.user_id} created successfully!"}


@router.put("/wallet", status_code=status.HTTP_200_OK)
async def update_wallet(wallet: WalletUpdate):
    """Publish a wallet update event for the requested wallet."""
    await publish_update_wallet(wallet)
    return {"message": f"Wallet '{wallet.id}' updated successfully!"}


@router.delete("/wallets", status_code=status.HTTP_200_OK)
async def delete_wallets_api(wallet_ids: List[int] = Body(...)):
    """Publish delete events for multiple wallets."""
    await publish_delete_wallets(wallet_ids)
    return "OK"
