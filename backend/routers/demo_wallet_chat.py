import hashlib
import logging
import os
import secrets
import time
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Header, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from errors.exceptions import AppException, WalletNotFound
from repository.database import get_db
from services.transfer_service import get_transfer_summary_service
from services.wallet_service import get_wallet_service

logger = logging.getLogger(__name__)
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
TOKEN_LIFETIME = 15 * 60


def require_admin_demo(request: Request) -> None:
    if os.getenv("ADMIN_DEMO_MODE") != "true":
        raise AppException(
            "Local wallet chat is disabled. Set ADMIN_DEMO_MODE=true and restart.",
            status_code=403,
        )
    try:
        origin = request.headers.get("origin")
        origin_url = urlsplit(origin) if origin else None
        hostname = request.url.hostname
        origin_host = origin_url.hostname if origin_url else None
    except ValueError:
        raise AppException("Invalid demo request origin.", status_code=403) from None
    if (
        request.client is None
        or request.client.host not in LOOPBACK_HOSTS
        or hostname not in LOOPBACK_HOSTS
        or (
            origin_url is not None
            and (
                origin_url.scheme not in {"http", "https"}
                or origin_host not in LOOPBACK_HOSTS
            )
        )
    ):
        logger.warning("Non-local access to admin demo wallet chat rejected")
        raise AppException("Admin demo wallet chat is localhost-only.", status_code=403)


router = APIRouter(
    prefix="/demo/wallet-chat",
    tags=["admin demo wallet chat"],
    dependencies=[Depends(require_admin_demo)],
)


@dataclass(frozen=True)
class Selection:
    user_id: str
    wallet_id: int
    expires_at: float


# ponytail: process-local tokens; use shared sessions with real auth before deployment.
selections: dict[str, Selection] = {}


def token_hash(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise AppException("Select a user to start wallet chat.", status_code=401)
    return hashlib.sha256(authorization[7:].encode()).hexdigest()


def get_selection(authorization: str | None = Header(default=None)) -> Selection:
    key = token_hash(authorization)
    selection = selections.get(key)
    if selection is None or selection.expires_at <= time.monotonic():
        selections.pop(key, None)
        raise AppException(
            "Selection token expired or invalid. Select the user again.",
            status_code=401,
        )
    return selection


class SelectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1, max_length=12)
    wallet_id: int = Field(gt=0)


class SelectionResponse(BaseModel):
    token: str
    expires_in: int


class WalletQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["balance", "transfers"]


class WalletAnswer(BaseModel):
    source: Literal["local_database"] = "local_database"
    wallet_id: int
    currency: Literal["VND"] = "VND"
    balance: str | None = None
    transfer_count: int | None = None
    incoming: str | None = None
    outgoing: str | None = None
    net: str | None = None


@router.post("/selection", response_model=SelectionResponse)
async def select_wallet(
    payload: SelectionRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    wallet = await get_wallet_service(db, payload.wallet_id)
    if wallet is None or wallet.user_id != payload.user_id:
        raise WalletNotFound(payload.wallet_id)

    now = time.monotonic()
    for key, selection in list(selections.items()):
        if selection.expires_at <= now:
            del selections[key]
    if len(selections) >= 1000:
        raise AppException("Too many demo selections. Try again later.", status_code=429)

    token = secrets.token_urlsafe(32)
    selections[token_hash(f"Bearer {token}")] = Selection(
        user_id=wallet.user_id,
        wallet_id=wallet.id,
        expires_at=now + TOKEN_LIFETIME,
    )
    return SelectionResponse(token=token, expires_in=TOKEN_LIFETIME)


@router.delete("/selection", status_code=204)
async def revoke_selection(authorization: str | None = Header(default=None)):
    selections.pop(token_hash(authorization), None)
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


@router.post("/query", response_model=WalletAnswer, response_model_exclude_none=True)
async def query_wallet(
    payload: WalletQuestion,
    response: Response,
    selection: Selection = Depends(get_selection),
    db: AsyncSession = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    return await read_selected_wallet(selection, payload.action, db)


async def read_selected_wallet(
    selection: Selection, action: Literal["balance", "transfers"], db: AsyncSession
) -> WalletAnswer:
    wallet = await get_wallet_service(db, selection.wallet_id)
    if wallet is None or wallet.user_id != selection.user_id:
        raise WalletNotFound(selection.wallet_id)
    if action == "balance":
        return WalletAnswer(wallet_id=wallet.id, balance=str(wallet.balance))

    summary = await get_transfer_summary_service(db, wallet.id)
    return WalletAnswer(wallet_id=wallet.id, **summary)
