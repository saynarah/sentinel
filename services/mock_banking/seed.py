from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from services.mock_banking.config import NovaSettings
from services.mock_banking.database import (
    create_nova_engine,
    verify_connection,
)
from services.mock_banking.fixtures import build_fixture
from services.mock_banking.models import (
    Account,
    BankTransaction,
    Customer,
)

SEED_LOCK_ID = 2201001


def insert_and_verify(
    session: Session,
    table,
    rows: list[dict],
) -> int:
    statement = (
        insert(table)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[table.c.id])
        .returning(table.c.id)
    )

    inserted_ids = session.execute(statement).scalars().all()

    expected = {row["id"]: row for row in rows}

    result = session.execute(
        select(table).where(table.c.id.in_(list(expected)))
    ).mappings()

    actual = {row["id"]: dict(row) for row in result}

    if actual != expected:
        raise RuntimeError(f"Fixture drift detected in {table.fullname}")

    return len(inserted_ids)


def seed(session: Session) -> tuple[int, int, int]:
    session.execute(
        text("SELECT pg_advisory_xact_lock(:lock_id)"),
        {"lock_id": SEED_LOCK_ID},
    )

    customers, accounts, transactions = build_fixture()

    customer_count = insert_and_verify(
        session,
        Customer.__table__,
        customers,
    )

    account_count = insert_and_verify(
        session,
        Account.__table__,
        accounts,
    )

    transaction_count = insert_and_verify(
        session,
        BankTransaction.__table__,
        transactions,
    )

    return (
        customer_count,
        account_count,
        transaction_count,
    )


def main() -> None:
    settings = NovaSettings()

    if not settings.allow_seed:
        raise RuntimeError("Set NOVA_ALLOW_SEED=1 to enable seeding")

    engine = create_nova_engine(settings)

    try:
        with Session(engine) as session:
            with session.begin():
                verify_connection(
                    session.connection(),
                    settings,
                )

                session.execute(text("SET LOCAL lock_timeout = '10s'"))

                session.execute(text("SET LOCAL statement_timeout = '30s'"))

                counts = seed(session)

        print(
            "Inserted customers/accounts/transactions:",
            counts,
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
