from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from models.wallet_models import TransferCategory, TransferInfo


class ToolArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SearchArguments(ToolArguments):
    start_date: date | None = None
    end_date: date | None = None
    min_amount: Decimal | None = Field(None, ge=0, max_digits=15, decimal_places=2)
    max_amount: Decimal | None = Field(None, ge=0, max_digits=15, decimal_places=2)
    recipient: str | None = Field(None, min_length=1, max_length=80)
    direction: Literal["all", "incoming", "outgoing"] = "all"
    status: Literal["all", "completed", "pending_review", "rejected"] = "all"
    limit: int = Field(10, ge=1, le=20)

    @model_validator(mode="after")
    def ordered_ranges(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("Start date must not follow end date.")
        if self.end_date == date.max:
            raise ValueError("End date is outside the supported range.")
        if self.min_amount is not None and self.max_amount is not None and self.min_amount > self.max_amount:
            raise ValueError("Minimum amount must not exceed maximum amount.")
        return self


class MonthlyArguments(ToolArguments):
    month: str | None = Field(None, pattern=r"^\d{4}-\d{2}$")

    @model_validator(mode="after")
    def valid_month(self):
        if self.month:
            year, month = map(int, self.month.split("-"))
            date(year, month, 1)
            if year < 2 or year > 9998:
                raise ValueError("Month is outside the supported range.")
        return self


class DraftArguments(ToolArguments):
    recipient: str = Field(min_length=1, max_length=80, description="Exact recipient name or user ID, never a wallet ID.")
    amount: Decimal = Field(ge=1000, max_digits=15, decimal_places=2)
    note: str = Field("", max_length=500)


class HelpArguments(ToolArguments):
    question: str = Field(min_length=1, max_length=500)


class FraudArguments(ToolArguments):
    transfer_id: str | None = Field(None, min_length=1, max_length=255)


class CategoryArguments(ToolArguments):
    category: TransferCategory
    confidence: Literal["low", "medium", "high"]
    explanation: str = Field(min_length=1, max_length=500)


AssistantArguments = SearchArguments | MonthlyArguments | DraftArguments | HelpArguments | FraudArguments | CategoryArguments


class LocalAnswer(BaseModel):
    wallet_id: int
    source: Literal["local_database"] = "local_database"
    text: str


class SearchAnswer(LocalAnswer):
    kind: Literal["search"] = "search"
    transfers: list[TransferInfo]


class MonthlyTotals(BaseModel):
    transfer_count: int
    incoming: str
    outgoing: str
    net: str


class MonthlyAnswer(LocalAnswer):
    kind: Literal["monthly"] = "monthly"
    month: str
    current: MonthlyTotals
    previous: MonthlyTotals


class Recipient(BaseModel):
    wallet_id: int
    user_id: str
    name: str


class DraftAnswer(LocalAnswer):
    kind: Literal["draft"] = "draft"
    amount: str
    note: str
    recipients: list[Recipient]


class HelpSource(BaseModel):
    id: str
    title: str
    excerpt: str
    path: Literal["/transfer", "/management", "/technologies"]


class HelpAnswer(BaseModel):
    kind: Literal["help"] = "help"
    source: Literal["application_docs"] = "application_docs"
    wallet_id: int
    text: str
    sources: list[HelpSource]


class FraudAnswer(LocalAnswer):
    kind: Literal["fraud"] = "fraud"
    transfer: TransferInfo | None = None
    related_count: int = 0


class CategoryAnswer(BaseModel):
    kind: Literal["category"] = "category"
    source: Literal["user_submitted_text"] = "user_submitted_text"
    wallet_id: int
    category: TransferCategory
    confidence: Literal["low", "medium", "high"]
    explanation: str


AssistantAnswer = Annotated[
    SearchAnswer | MonthlyAnswer | DraftAnswer | HelpAnswer | FraudAnswer | CategoryAnswer,
    Field(discriminator="kind"),
]
