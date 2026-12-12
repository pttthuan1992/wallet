import os
from time import perf_counter
from typing import List, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from errors.exceptions import AppException
from models.wallet_models import Transfer, TransferInfo, TransferRequest
from repository.database import engine_async, get_db
from services.transfer_service import (
    get_pending_transfers_service, get_transfers_service, record_transfer_attempt,
    review_transfer_service, transfer_funds_service,
)
from models.assistant_models import FraudArguments, FraudAnswer
from services.assistant_service import fraud_explanation

router = APIRouter(tags=["transfers"])
wallet_id_adapter = TypeAdapter(int)
# ponytail: per-process counter; with several workers/replicas the total limit is N x this value.
MAX_TRANSFERS_IN_FLIGHT = int(os.getenv("TRANSFER_MAX_IN_FLIGHT", "50"))
transfers_in_flight = 0
BENCHMARK_MODE = os.getenv("TRANSFER_BENCHMARK_MODE") == "true"
if BENCHMARK_MODE and engine_async.url.host not in {"localhost", "127.0.0.1", "::1"}:
    raise RuntimeError("Transfer benchmark mode requires a local database.")


class ReviewRequest(BaseModel):
    action: Literal["approve", "reject"]


@router.get("/transfer/benchmark-mode")
async def benchmark_mode():
    return {"enabled": BENCHMARK_MODE}


@router.get("/transfers/pending", response_model=List[TransferInfo])
async def pending_transfers(db: AsyncSession = Depends(get_db)):
    return await get_pending_transfers_service(db)


@router.get("/transfers/{wallet_id}", response_model=List[TransferInfo])
async def read_transfers(wallet_id: int, db: AsyncSession = Depends(get_db)):
    """Return all transfers involving the given wallet."""
    return await get_transfers_service(db, wallet_id)


@router.post("/transfer", status_code=status.HTTP_200_OK)
async def transfer_funds(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Reject early when too many transfers are already running (backpressure)."""
    global transfers_in_flight
    if BENCHMARK_MODE and (
        request.client is None or request.client.host not in {"127.0.0.1", "::1"}
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Benchmark mode is local only.")
    if transfers_in_flight >= MAX_TRANSFERS_IN_FLIGHT:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Server is busy. Retry the transfer shortly.",
            headers={"Retry-After": "1", "X-Transfer-Backpressure": "1"},
        )
    transfers_in_flight += 1
    try:
        return await _transfer_funds(request, response, db)
    finally:
        transfers_in_flight -= 1


async def _transfer_funds(request: Request, response: Response, db: AsyncSession):
    """Record attributable attempts before validating or applying the transfer."""
    try:
        body = await request.json()
    except ValueError:
        raise AppException("Invalid JSON request", status_code=400) from None
    source = body.get("from_wallet_id") if isinstance(body, dict) else None
    try:
        source = wallet_id_adapter.validate_python(source)
    except ValidationError:
        source = None
    attempts = 0
    if not BENCHMARK_MODE and type(source) is int and 0 < source <= 2147483647:
        attempts = await record_transfer_attempt(source)
    try:
        transfer = TransferRequest.model_validate(body)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from None
    timing = {} if BENCHMARK_MODE else None
    started = perf_counter()
    transfer_id = await transfer_funds_service(
        transfer, attempts, check_fraud=not BENCHMARK_MODE, benchmark_timing=timing,
    )
    result = await db.execute(select(Transfer).where(Transfer.transfer_id == transfer_id))
    saved = result.scalar_one_or_none()
    if saved is None:
        raise AppException("Transfer result could not be found")
    if timing is not None:
        metrics = [f"transfer-db;dur={(perf_counter() - started) * 1000:.3f}"]
        if "wallet_lock_query_ms" in timing:
            metrics.append(f"wallet-lock-query;dur={timing['wallet_lock_query_ms']:.3f}")
        response.headers["Server-Timing"] = ", ".join(metrics)
    return {
        "message": "Transfer pending review" if saved.status == "pending_review" else f"Transfer {saved.status}",
        "transfer_id": transfer_id,
        "from_wallet": saved.from_wallet_id,
        "to_wallet": saved.to_wallet_id,
        "amount": saved.amount,
        "status": saved.status,
    }


@router.post("/transfers/{transfer_id}/review")
async def review_transfer(transfer_id: str, review: ReviewRequest):
    status_value = await review_transfer_service(transfer_id, review.action == "approve")
    return {"transfer_id": transfer_id, "status": status_value}


@router.get("/transfers/{transfer_id}/explanation", response_model=FraudAnswer)
async def explain_transfer(transfer_id: str, db: AsyncSession = Depends(get_db)):
    transfer = (await db.execute(
        select(Transfer).where(Transfer.transfer_id == transfer_id)
    )).scalar_one_or_none()
    if transfer is None:
        raise AppException("Transfer not found.", status_code=404)
    return await fraud_explanation(db, transfer.from_wallet_id, FraudArguments(transfer_id=transfer_id))
