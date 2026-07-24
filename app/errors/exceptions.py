from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.constants.constants import (
    INSUFFICIENT_BALANCE,
    INVALID_TRANSFER_REQUEST,
    SAME_WALLET_TRANSFER,
    USER_ALREADY_EXISTS,
    USER_ALREADY_EXISTS_WITH_NAME,
    USER_NOT_FOUND,
    USER_NOT_FOUND_WITH_ID,
    WALLET_NOT_FOUND,
    WALLET_NOT_FOUND_WITH_ID,
)


def message_from_detail(detail: Any) -> str:
    if isinstance(detail, list) and detail:
        return message_from_detail(detail[0])
    if isinstance(detail, dict):
        return str(detail.get("msg", detail))
    return str(detail)


class AppException(HTTPException):
    default_status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_message = "Internal server error"

    def __init__(
        self,
        message: str | None = None,
        *,
        status_code: int | None = None,
    ) -> None:
        super().__init__(
            status_code=status_code or self.default_status_code,
            detail=message or self.default_message,
        )


class QueueError(AppException):
    default_status_code = status.HTTP_502_BAD_GATEWAY
    default_message = "Failed to queue event"


class UserNotFound(AppException):
    default_status_code = status.HTTP_404_NOT_FOUND

    def __init__(self, user_id: int | None = None, message: str | None = None) -> None:
        default_message = (
            USER_NOT_FOUND_WITH_ID.format(user_id=user_id)
            if user_id is not None
            else USER_NOT_FOUND
        )
        super().__init__(message or default_message)


class UserAlreadyExists(AppException):
    default_status_code = status.HTTP_409_CONFLICT

    def __init__(self, username: str | None = None, message: str | None = None) -> None:
        default_message = (
            USER_ALREADY_EXISTS_WITH_NAME.format(username=username)
            if username is not None
            else USER_ALREADY_EXISTS
        )
        super().__init__(message or default_message)


class WalletNotFound(AppException):
    default_status_code = status.HTTP_404_NOT_FOUND

    def __init__(
        self, wallet_id: int | None = None, message: str | None = None
    ) -> None:
        default_message = (
            WALLET_NOT_FOUND_WITH_ID.format(wallet_id=wallet_id)
            if wallet_id is not None
            else WALLET_NOT_FOUND
        )
        super().__init__(message or default_message)


class InvalidTransfer(AppException):
    default_status_code = status.HTTP_400_BAD_REQUEST
    default_message = INVALID_TRANSFER_REQUEST


class SameWalletTransfer(InvalidTransfer):
    default_message = SAME_WALLET_TRANSFER


class InsufficientBalance(InvalidTransfer):
    default_message = INSUFFICIENT_BALANCE


async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"message": message_from_detail(exc.detail)},
        headers=exc.headers,
    )


async def validation_exception_handler(
    _: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"message": message_from_detail(exc.errors())},
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
