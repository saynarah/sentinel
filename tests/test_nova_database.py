import os
from datetime import datetime
from decimal import Decimal
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import insert, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from services.mock_banking.config import NovaSettings
from services.mock_banking.database import (
    create_nova_engine,
    verify_connection,
)
from services.mock_banking.fixtures import (
    build_fixture,
    stable_id,
)
from services.mock_banking.models import (
    Account,
    BankTransaction,
    Customer,
)
from services.mock_banking.queries import gross_spending
from services.mock_banking.seed import (
    insert_and_verify,
    seed,
)

pytestmark = pytest.mark.skipif(
    os.getenv("NOVA_RUN_DB_TESTS") != "1",
    reason="Nova database tests require explicit opt-in",
)


@pytest.fixture
def db_session():
    settings = NovaSettings()

    if settings.environment != "test":
        pytest.fail("Nova integration tests require NOVA_ENVIRONMENT=test")

    engine = create_nova_engine(settings)

    try:
        with engine.connect() as connection:
            verify_connection(
                connection,
                settings,
            )

            connection.rollback()

            transaction = connection.begin()

            try:
                with Session(
                    bind=connection,
                    join_transaction_mode="create_savepoint",
                ) as session:
                    yield session
            finally:
                if transaction.is_active:
                    transaction.rollback()
    finally:
        engine.dispose()


def test_seed_is_idempotent(db_session):
    first = seed(db_session)
    second = seed(db_session)

    assert first == (4, 5, 69)
    assert second == (0, 0, 0)


def test_invalid_account_customer_is_rejected(db_session):
    invalid_account = {
        "id": uuid4(),
        "customer_id": uuid4(),
        "account_type": "CHECKING",
        "currency": "BRL",
    }

    with pytest.raises(IntegrityError) as error:
        with db_session.begin_nested():
            db_session.execute(
                insert(Account.__table__),
                invalid_account,
            )

    assert error.value.orig.sqlstate == "23503"


@pytest.mark.parametrize(
    "amount",
    [
        Decimal("-1.00"),
        Decimal("0.00"),
        Decimal("NaN"),
    ],
)
def test_invalid_amount_is_rejected(db_session, amount):
    seed(db_session)

    _, _, transactions = build_fixture()

    invalid = {
        **transactions[0],
        "id": uuid4(),
        "amount": amount,
    }

    with pytest.raises(IntegrityError) as error:
        with db_session.begin_nested():
            db_session.execute(
                insert(BankTransaction.__table__),
                invalid,
            )

    assert error.value.orig.sqlstate == "23514"


def test_posted_transaction_requires_timestamp(db_session):
    seed(db_session)

    _, _, transactions = build_fixture()

    invalid = {
        **transactions[0],
        "id": uuid4(),
        "status": "POSTED",
        "posted_at": None,
    }

    with pytest.raises(IntegrityError) as error:
        with db_session.begin_nested():
            db_session.execute(
                insert(BankTransaction.__table__),
                invalid,
            )

    assert error.value.orig.sqlstate == "23514"


def test_fixture_drift_is_detected(db_session):
    customers, _, _ = build_fixture()

    changed_customer = {
        **customers[0],
        "display_name": "Unexpected Name",
    }

    db_session.execute(
        insert(Customer.__table__),
        changed_customer,
    )

    with pytest.raises(
        RuntimeError,
        match="Fixture drift",
    ):
        with db_session.begin_nested():
            seed(db_session)

    result = db_session.execute(
        select(Customer.display_name).where(Customer.id == changed_customer["id"])
    ).scalar_one()

    assert result == "Unexpected Name"


def test_seed_work_rolls_back_on_failure(db_session):
    customers, _, _ = build_fixture()

    with pytest.raises(RuntimeError):
        with db_session.begin_nested():
            insert_and_verify(
                db_session,
                Customer.__table__,
                customers,
            )

            raise RuntimeError("Injected failure")

    result = db_session.execute(select(Customer.id)).scalars().all()

    assert result == []


def test_seed_role_cannot_update_transactions(db_session):
    seed(db_session)

    with pytest.raises(DBAPIError) as error:
        with db_session.begin_nested():
            db_session.execute(text("UPDATE nova.transactions SET amount = 1.00"))

    assert error.value.orig.sqlstate == "42501"


def test_gross_spending_query(db_session):
    seed(db_session)

    zone = ZoneInfo("America/Fortaleza")

    result = gross_spending(
        db_session,
        customer_id=stable_id("customer:mariana"),
        category="GROCERIES",
        start=datetime(
            2026,
            11,
            1,
            tzinfo=zone,
        ),
        end=datetime(
            2026,
            12,
            1,
            tzinfo=zone,
        ),
    )

    assert result == Decimal("335.40")
