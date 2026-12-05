import asyncio
import logging
from typing import Literal

from fastapi import APIRouter, Depends, Header, Response
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from chatbot import ask_chatbot
from errors.exceptions import AppException
from repository.database import get_db
from routers.demo_wallet_chat import (Selection, WalletAnswer, get_selection,
                                      read_selected_wallet, require_admin_demo)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"], dependencies=[Depends(require_admin_demo)])


class HistoryMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("History content cannot be blank.")
        return value


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=4000)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=10)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank.")
        return value


class ChatResponse(BaseModel):
    reply: str
    wallet_results: list[WalletAnswer] = Field(default_factory=list)


@router.post("/chat", response_model=ChatResponse, response_model_exclude_none=True)
async def chat(
    request: ChatRequest,
    response: Response,
    selection: Selection = Depends(get_selection),
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    history: list[ChatCompletionMessageParam] = [
        {"role": "user", "content": item.content}
        if item.role == "user"
        else {"role": "assistant", "content": item.content}
        for item in request.history
    ]
    try:
        decision = await asyncio.wait_for(
            ask_chatbot(request.message, history), timeout=90.0
        )
    except asyncio.TimeoutError:
        logger.warning("Chat request exceeded the overall time limit")
        raise AppException(
            "The chat service timed out. Please try again.", status_code=504
        ) from None
    # Selection can expire or be revoked while the provider is responding.
    selection = get_selection(authorization)
    results = [
        await read_selected_wallet(selection, action, db)
        for action in decision.actions
    ]
    return ChatResponse(reply=decision.reply, wallet_results=results)