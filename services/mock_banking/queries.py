from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from services.mock_banking.models import (
    Account,
    BankTransaction,
)


def gross_spending(
    session: Session,
    *,
    customer_id: UUID,
    category: str,
    start: datetime,
    end: datetime,
) -> Decimal:
    if start.utcoffset() is None or end.utcoffset() is None:
        raise ValueError("Reporting boundaries must be timezone-aware")

    if start >= end:
        raise ValueError("Invalid reporting interval")

    statement = (
        select(
            func.coalesce(
                func.sum(BankTransaction.amount),
                Decimal("0.00"),
            )
        )
        .join(
            Account,
            Account.id == BankTransaction.account_id,
        )
        .where(
            Account.customer_id == customer_id,
            Account.currency == "BRL",
            BankTransaction.status == "POSTED",
            BankTransaction.direction == "DEBIT",
            BankTransaction.category == category,
            BankTransaction.posted_at >= start,
            BankTransaction.posted_at < end,
        )
    )

    result = session.execute(statement).scalar_one()

    return result.quantize(Decimal("0.01"))
