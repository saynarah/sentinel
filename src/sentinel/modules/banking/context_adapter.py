
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from uuid import UUID

from pydantic import BaseModel, ValidationError

from sentinel.modules.banking.customer_context import (
    AccountScope,
    ContextViolation,
    CustomerIdentity,
    TransactionRecord,
)


def _data(value: object) -> object:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="python")
    return value


@dataclass(frozen=True, slots=True)
class NovaContextAdapter:
    fetch_me: Callable[[], object] = field(repr=False)

    fetch_accounts: Callable[
        [], Sequence[object]
    ] = field(repr=False)

    fetch_transaction: Callable[
        [UUID], object
    ] = field(repr=False)

    def me(self) -> CustomerIdentity:
        raw = self.fetch_me()

        try:
            return CustomerIdentity.model_validate(
                _data(raw)
            )
        except ValidationError:
            raise ContextViolation(
                "Invalid identity contract"
            ) from None

    def accounts(self) -> tuple[AccountScope, ...]:
        rows = self.fetch_accounts()

        if not isinstance(rows, (list, tuple)):
            raise ContextViolation(
                "Invalid account collection contract"
            )

        try:
            return tuple(
                AccountScope.model_validate(_data(row))
                for row in rows
            )
        except ValidationError:
            raise ContextViolation(
                "Invalid account contract"
            ) from None

    def transaction(
        self, transaction_id: UUID
    ) -> TransactionRecord:
        raw = self.fetch_transaction(transaction_id)

        try:
            return TransactionRecord.model_validate(
                _data(raw)
            )
        except ValidationError:
            raise ContextViolation(
                "Invalid transaction contract"
            ) from None
