from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
)


def exact_money(value: object) -> object:
    if not isinstance(value, (str, Decimal)):
        raise ValueError("money must be a decimal string or Decimal")
    return value


Money = Annotated[
    Decimal,
    BeforeValidator(exact_money),
    Field(decimal_places=2, allow_inf_nan=False),
]

Currency = Literal["BRL"]


class DTO(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Customer(DTO):
    id: UUID


class Account(DTO):
    id: UUID
    currency: Currency


class Transaction(DTO):
    id: UUID
    account_id: UUID
    currency: Currency
    amount: Annotated[Money, Field(gt=0)]
    direction: Literal["DEBIT", "CREDIT"]
    status: Literal["POSTED", "PENDING", "FAILED"]
    category: str | None
    posted_at: AwareDatetime | None
    is_refund: bool | None


class TransactionPage(DTO):
    items: list[Transaction]
    next_offset: int | None


class SpendingSummary(DTO):
    start: AwareDatetime
    end: AwareDatetime
    category: str | None
    currency: Currency = "BRL"

    gross_posted_spending: Money
    eligible_posted_refunds: Money | None
    refund_adjusted_spending: Money | None
    net_posted_movement: Money
    posted_count: int = Field(ge=0)
