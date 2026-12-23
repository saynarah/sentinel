from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

# Replace only with a verified static SQL expression
# if an explicit refund classifier exists.
REFUND_SQL = "CAST(NULL AS boolean)"

TX_COLUMNS = f"""
    t.id, t.account_id, a.currency, t.amount, t.direction,
    t.status, t.category, t.posted_at,
    {REFUND_SQL} AS is_refund
"""
SCOPE = """
    FROM nova.transactions AS t
    JOIN nova.accounts AS a ON a.id = t.account_id
    WHERE a.customer_id = :customer_id
      AND a.currency = 'BRL'
"""

PERIOD = """
    AND t.status = 'POSTED'
    AND t.posted_at >= :start
    AND t.posted_at < :end
    AND (
        CAST(:category AS text) IS NULL
        OR CAST(t.category AS text) = CAST(:category AS text)
    )
"""


class BankingRepository:
    def __init__(self, session: Session):
        self.session = session

    def customer(self, customer_id: UUID):
        return (
            self.session.execute(
                text("SELECT id FROM nova.customers WHERE id = :customer_id"),
                {"customer_id": customer_id},
            )
            .mappings()
            .one_or_none()
        )

    def accounts(self, customer_id: UUID):
        return (
            self.session.execute(
                text("""
                SELECT id, currency
                FROM nova.accounts
                WHERE customer_id = :customer_id
                  AND currency = 'BRL'
                ORDER BY id
            """),
                {"customer_id": customer_id},
            )
            .mappings()
            .all()
        )

    def transaction(
        self,
        customer_id: UUID,
        transaction_id: UUID,
    ):
        return (
            self.session.execute(
                text(f"SELECT {TX_COLUMNS} {SCOPE} AND t.id = :transaction_id"),
                {
                    "customer_id": customer_id,
                    "transaction_id": transaction_id,
                },
            )
            .mappings()
            .one_or_none()
        )

    def transactions(
        self,
        customer_id,
        start,
        end,
        category,
        limit,
        offset,
    ):
        return (
            self.session.execute(
                text(f"""
                SELECT {TX_COLUMNS}
                {SCOPE}
                {PERIOD}
                ORDER BY t.posted_at DESC, t.id DESC
                LIMIT :limit OFFSET :offset
            """),
                dict(
                    customer_id=customer_id,
                    start=start,
                    end=end,
                    category=category,
                    limit=limit,
                    offset=offset,
                ),
            )
            .mappings()
            .all()
        )

    def totals(
        self,
        customer_id: UUID,
        start: datetime,
        end: datetime,
        category,
    ):
        return (
            self.session.execute(
                text(f"""
                SELECT
                    COUNT(*) AS posted_count,

                    COALESCE(SUM(
                        CASE WHEN direction = 'DEBIT'
                        THEN amount ELSE 0 END
                    ), 0) AS debits,

                    COALESCE(SUM(
                        CASE WHEN direction = 'CREDIT'
                        THEN amount ELSE 0 END
                    ), 0) AS credits,

                    COALESCE(SUM(
                        CASE WHEN direction = 'CREDIT'
                        AND is_refund IS TRUE
                        THEN amount ELSE 0 END
                    ), 0) AS refunds,

                    COUNT(
                        CASE WHEN direction = 'CREDIT'
                        AND is_refund IS NULL
                        THEN 1 END
                    ) AS unknown_refunds

                FROM (
                    SELECT {TX_COLUMNS}
                    {SCOPE}
                    {PERIOD}
                ) AS scoped
            """),
                dict(
                    customer_id=customer_id,
                    start=start,
                    end=end,
                    category=category,
                ),
            )
            .mappings()
            .one()
        )
