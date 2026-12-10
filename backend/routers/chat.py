import asyncio
import logging
from typing import Literal

from fastapi import APIRouter, Depends, Header, Response
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from chatbot import ask_chatbot
from errors.exceptions import AppException
from models.assistant_models import AssistantAnswer, CategoryAnswer, CategoryArguments, ToolArguments
from models.wallet_models import Transfer, TransferCategory
from repository.database import get_db
from routers.demo_wallet_chat import (Selection, WalletAnswer, get_selection,
                                      read_selected_wallet, require_admin_demo)
from services.assistant_service import execute_assistant_tool, require_selected_wallet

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
    assistant_results: list[AssistantAnswer] = Field(default_factory=list)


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
    assistant_results = []
    if decision.tools:
        await require_selected_wallet(db, selection.wallet_id, selection.user_id)
        for tool in decision.tools:
            assistant_results.append(await execute_assistant_tool(db, selection.wallet_id, tool))
    get_selection(authorization)
    return ChatResponse(reply=decision.reply, wallet_results=results, assistant_results=assistant_results)


class CategoryRequest(ToolArguments):
    text: str = Field(min_length=1, max_length=500)
    consent: Literal[True]


@router.post("/chat/category", response_model=CategoryAnswer)
async def suggest_category(
    request: CategoryRequest,
    response: Response,
    selection: Selection = Depends(get_selection),
    authorization: str | None = Header(default=None),
):
    response.headers["Cache-Control"] = "no-store"
    try:
        decision = await asyncio.wait_for(ask_chatbot(request.text, [], category_only=True), timeout=90.0)
    except asyncio.TimeoutError:
        logger.warning("Categorization exceeded the overall time limit")
        raise AppException("Category suggestion timed out. Please try again.", status_code=504) from None
    selection = get_selection(authorization)
    if len(decision.tools) != 1 or not isinstance(decision.tools[0], CategoryArguments):
        raise AppException("The provider did not return a valid category suggestion.", status_code=502)
    return CategoryAnswer(wallet_id=selection.wallet_id, **decision.tools[0].model_dump())


class CategoryUpdate(ToolArguments):
    category: TransferCategory


@router.patch("/assistant/transfers/{transfer_id}/category")
async def update_category(
    transfer_id: str,
    request: CategoryUpdate,
    response: Response,
    selection: Selection = Depends(get_selection),
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    await require_selected_wallet(db, selection.wallet_id, selection.user_id)
    transfer = (await db.execute(
        select(Transfer).where(
            Transfer.transfer_id == transfer_id,
            (Transfer.from_wallet_id == selection.wallet_id) | (Transfer.to_wallet_id == selection.wallet_id),
        ).with_for_update()
    )).scalar_one_or_none()
    if transfer is None:
        raise AppException("Transfer not found in the selected wallet.", status_code=404)
    get_selection(authorization)
    transfer.category = request.category
    await db.commit()
    return {"transfer_id": transfer_id, "category": transfer.category}