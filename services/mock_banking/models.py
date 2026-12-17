from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    Numeric,
    String,
    Uuid,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
)


class NovaBase(DeclarativeBase):
    metadata = MetaData(schema="nova")


class Customer(NovaBase):
    __tablename__ = "customers"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )

    display_name: Mapped[str] = mapped_column(
        String(100),
    )

    city: Mapped[str] = mapped_column(
        String(80),
    )


class Account(NovaBase):
    __tablename__ = "accounts"

    __table_args__ = (
        CheckConstraint(
            "account_type IN ('CHECKING', 'SAVINGS')",
            name="ck_account_type",
        ),
        CheckConstraint(
            "currency = 'BRL'",
            name="ck_account_currency",
        ),
        Index(
            "ix_accounts_customer",
            "customer_id",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )

    customer_id: Mapped[UUID] = mapped_column(
        ForeignKey(
            "nova.customers.id",
            ondelete="RESTRICT",
            name="fk_account_customer",
        ),
    )

    account_type: Mapped[str] = mapped_column(
        String(16),
    )

    currency: Mapped[str] = mapped_column(
        String(3),
    )


class BankTransaction(NovaBase):
    __tablename__ = "transactions"

    __table_args__ = (
        CheckConstraint(
            "amount > 0 AND amount <= 9999999999999999.99",
            name="ck_transaction_amount",
        ),
        CheckConstraint(
            "direction IN ('DEBIT', 'CREDIT')",
            name="ck_transaction_direction",
        ),
        CheckConstraint(
            "status IN ('POSTED', 'PENDING', 'FAILED')",
            name="ck_transaction_status",
        ),
        CheckConstraint(
            "channel IN ('PIX', 'CARD', 'TRANSFER', 'BOLETO')",
            name="ck_transaction_channel",
        ),
        CheckConstraint(
            "(status = 'POSTED' "
            "AND posted_at IS NOT NULL "
            "AND posted_at >= occurred_at) "
            "OR "
            "(status IN ('PENDING', 'FAILED') "
            "AND posted_at IS NULL)",
            name="ck_transaction_posting",
        ),
        Index(
            "ix_transactions_account_posted",
            "account_id",
            "posted_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )

    account_id: Mapped[UUID] = mapped_column(
        ForeignKey(
            "nova.accounts.id",
            ondelete="RESTRICT",
            name="fk_transaction_account",
        ),
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
    )

    direction: Mapped[str] = mapped_column(String(6))
    status: Mapped[str] = mapped_column(String(8))
    category: Mapped[str] = mapped_column(String(32))
    channel: Mapped[str] = mapped_column(String(12))
    description: Mapped[str] = mapped_column(String(120))

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )

    posted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
    )
