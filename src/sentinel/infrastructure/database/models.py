from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Index,
    String,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
)


class Base(DeclarativeBase):
    pass


class Investigation(Base):
    __tablename__ = "investigations"

    __table_args__ = (
        CheckConstraint(
            "status IN ('RECEIVED', 'QUEUED', 'RUNNING', 'VALIDATING', "
            "'AWAITING_REVIEW', 'REVISION', 'APPROVED', 'COMPLETED', "
            "'FAILED', 'REJECTED', 'CANCELLED', 'MANUAL_REVIEW_REQUIRED')",
            name="ck_investigation_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_investigation_version",
        ),
        Index(
            "uq_active_investigation_transaction",
            "transaction_id",
            unique=True,
            postgresql_where=text(
                "status NOT IN ('COMPLETED', 'REJECTED', 'CANCELLED')"
            ),
        ),
        {"schema": "sentinel"},
    )

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid4,
    )

    customer_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
    )

    transaction_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default="RECEIVED",
    )

    version: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        server_default="1",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
