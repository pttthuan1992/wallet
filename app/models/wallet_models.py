from decimal import Decimal

from pydantic import BaseModel
from sqlalchemy import Column, Integer, Numeric, ForeignKey
from models.user_models import Base


class Wallet(Base):
    __tablename__ = 'wallets'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    balance = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))

    class Config:
        orm_mode = True


class WalletCreate(BaseModel):
    user_id: int
    balance: Decimal = Decimal("0.00")


class WalletInfo(BaseModel):
    id: int
    user_id: int
    balance: Decimal

    class Config:
        orm_mode = True


class TransferRequest(BaseModel):
    from_wallet_id: int
    to_wallet_id: int
    amount: Decimal


class TransferResult(BaseModel):
    from_wallet: WalletInfo
    to_wallet: WalletInfo
