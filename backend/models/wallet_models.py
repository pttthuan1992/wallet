from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String

from models.user_models import Base

TransferCategory = Literal[
    "Uncategorized", "Bills", "Family", "Reimbursement", "Shopping", "Salary", "Other"
]


class Wallet(Base):
    __tablename__ = 'wallets'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(12), ForeignKey('users.id'), nullable=False, index=True)
    balance = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"))

    class Config:
        orm_mode = True


class WalletCreate(BaseModel):
    user_id: str
    balance: Decimal =  Field(..., max_digits=15, decimal_places=2, ge=0)


class WalletInfo(BaseModel):
    id: int
    user_id: str
    balance: Decimal = Field(..., max_digits=15, decimal_places=2, ge=0)    

    class Config:
        orm_mode = True


class WalletUpdate(BaseModel):
    id: int
    balance: Decimal = Field(..., max_digits=15, decimal_places=2, ge=0)


class TransferRequest(BaseModel):
    from_wallet_id: int
    to_wallet_id: int
    amount: Decimal = Field(..., max_digits=15, decimal_places=2, ge=0)
    transfer_id: str | None = Field(None, min_length=1, max_length=255)  # client idempotency key
    note: str = Field("", max_length=500)
    category: TransferCategory = "Uncategorized"


class TransferResult(BaseModel):
    from_wallet: WalletInfo
    to_wallet: WalletInfo


class TransferInfo(BaseModel):
    id: int
    transfer_id: str
    from_wallet_id: int
    to_wallet_id: int
    amount: Decimal
    status: str
    created_at: datetime
    review_reason: str | None = None
    note: str = ""
    category: TransferCategory = "Uncategorized"

    model_config = ConfigDict(from_attributes=True)


class Transfer(Base):
    __tablename__ = 'transfers'

    id = Column(Integer, primary_key=True, index=True)
    transfer_id = Column(String(255), unique=True, nullable=False, index=True)
    from_wallet_id = Column(Integer, ForeignKey('wallets.id'), nullable=False)
    to_wallet_id = Column(Integer, ForeignKey('wallets.id'), nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    status = Column(String(50), default="completed")
    created_at = Column(DateTime, default=datetime.utcnow)
    review_reason = Column(String(255), nullable=True)
    note = Column(String(500), nullable=False, default="", server_default="")
    category = Column(String(32), nullable=False, default="Uncategorized", server_default="Uncategorized")

    class Config:
        orm_mode = True


class TransferAttempt(Base):
    __tablename__ = "transfer_attempts"

    id = Column(Integer, primary_key=True)
    from_wallet_id = Column(Integer, nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, index=True)
