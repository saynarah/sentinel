from datetime import timedelta
from decimal import Decimal

from sentinel.modules.banking.contracts import (
    Account,
    Customer,
    SpendingSummary,
    Transaction,
    TransactionPage,
)


class InvalidPeriod(ValueError):
    pass


def validate_period(start, end):
    if start >= end or end - start > timedelta(days=366):
        raise InvalidPeriod


class BankingService:
    def __init__(self, repository):
        self.repository = repository

    def me(self, customer_id):
        row = self.repository.customer(customer_id)

        return Customer.model_validate(dict(row)) if row is not None else None

    def accounts(self, customer_id):
        return [
            Account.model_validate(dict(row))
            for row in self.repository.accounts(customer_id)
        ]

    def transaction(self, customer_id, transaction_id):
        row = self.repository.transaction(
            customer_id,
            transaction_id,
        )

        return Transaction.model_validate(dict(row)) if row is not None else None

    def transactions(
        self,
        customer_id,
        start,
        end,
        category,
        limit,
        offset,
    ):
        validate_period(start, end)

        rows = self.repository.transactions(
            customer_id,
            start,
            end,
            category,
            limit + 1,
            offset,
        )

        return TransactionPage(
            items=[Transaction.model_validate(dict(row)) for row in rows[:limit]],
            next_offset=(offset + limit if len(rows) > limit else None),
        )

    def summary(self, customer_id, start, end, category):
        validate_period(start, end)

        row = self.repository.totals(
            customer_id,
            start,
            end,
            category,
        )

        debits, credits, refunds = (
            row[key] for key in ("debits", "credits", "refunds")
        )

        if not all(isinstance(value, Decimal) for value in (debits, credits, refunds)):
            raise ValueError("unexpected aggregate money type")

        known = row["unknown_refunds"] == 0

        return SpendingSummary(
            start=start,
            end=end,
            category=category,
            gross_posted_spending=debits,
            eligible_posted_refunds=(refunds if known else None),
            refund_adjusted_spending=(debits - refunds if known else None),
            net_posted_movement=credits - debits,
            posted_count=row["posted_count"],
        )
