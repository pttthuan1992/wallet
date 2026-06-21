from typing import List

from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from models.wallet_models import WalletCreate, WalletInfo
from repository.database import get_db
from services.wallet_service import get_wallets_service

router = APIRouter(tags=["wallets"])


@router.get("/wallets", response_model=List[WalletInfo])
async def read_wallets(db: AsyncSession = Depends(get_db)):
    return await get_wallets_service(db)


# @router.post("/wallets", response_model=WalletInfo)
# async def create_wallet_endpoint(wallet: WalletCreate, db: AsyncSession = Depends(get_db)):
#     return await create_wallet_service(db, wallet)


# @router.delete("/wallets", response_model=object)
# async def delete_wallets_api(
#     wallet_ids: List[int] = Body(...),
#     db: AsyncSession = Depends(get_db),
# ):
#     await delete_wallets_service(db, wallet_ids)
#     return {"ok": True}
