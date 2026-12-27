
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ContextViolation(Exception):
    """Safe error: upstream identity or resource scope is inconsistent."""


class CustomerIdentity(BaseModel):
    id: UUID


class AccountScope(BaseModel):
    id: UUID
    currency: Literal["BRL"]


class TransactionRecord(BaseModel):
    id: UUID
    account_id: UUID
    amount: Decimal = Field(gt=0, allow_inf_nan=False)
    direction: Literal["DEBIT", "CREDIT"]
    status: Literal["POSTED", "PENDING", "FAILED"]


class ContextGateway(Protocol):
    def me(self) -> CustomerIdentity: ...
    def accounts(self) -> Sequence[AccountScope]: ...
    def transaction(
        self, transaction_id: UUID
    ) -> TransactionRecord: ...


@dataclass(frozen=True, slots=True)
class VerifiedPrincipal:
    customer_id: UUID


class TransactionFacts(BaseModel):
    model_config = ConfigDict(frozen=True)

    amount: Decimal = Field(gt=0, allow_inf_nan=False)
    currency: Literal["BRL"] = "BRL"
    direction: Literal["DEBIT", "CREDIT"]
    status: Literal["POSTED", "PENDING", "FAILED"]


@dataclass(frozen=True, slots=True)
class ScopedCustomerContext:
    principal: VerifiedPrincipal
    _account_ids: frozenset[UUID] = field(repr=False)
    _gateway: ContextGateway = field(
        repr=False, compare=False
    )

    @classmethod
    def bind(
        cls,
        gateway: ContextGateway,
        *,
        expected_customer_id: UUID | None = None,
    ) -> "ScopedCustomerContext":
        identity = gateway.me()

        if (
            expected_customer_id is not None
            and identity.id != expected_customer_id
        ):
            raise ContextViolation(
                "Inconsistent customer scope"
            )

        accounts = gateway.accounts()
        account_ids = frozenset(
            account.id for account in accounts
        )

        return cls(
            VerifiedPrincipal(identity.id),
            account_ids,
            gateway,
        )

    def transaction(
        self, transaction_id: UUID
    ) -> TransactionFacts:
        record = self._gateway.transaction(
            transaction_id
        )

        if (
            record.id != transaction_id
            or record.account_id not in self._account_ids
        ):
            raise ContextViolation(
                "Inconsistent transaction scope"
            )

        return TransactionFacts(
            amount=record.amount,
            direction=record.direction,
            status=record.status,
        )


class TransactionToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transaction_id: UUID


def build_transaction_context(
    scope: ScopedCustomerContext,
    arguments: dict[str, object],
) -> dict[str, object]:
    request = TransactionToolInput.model_validate(
        arguments
    )

    facts = scope.transaction(request.transaction_id)

    return facts.model_dump(mode="json")


def deliver_transaction_context(
    scope: ScopedCustomerContext,
    arguments: dict[str, object],
    sink: Callable[[dict[str, object]], None],
) -> None:
    # A local test sink stands in for a future
    # approved model gateway.
    sink(build_transaction_context(scope, arguments))
