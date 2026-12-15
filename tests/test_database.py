import os
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from sentinel.core.config import Settings
from sentinel.infrastructure.database.models import Investigation
from sentinel.infrastructure.database.session import (
    build_engine,
    build_session_factory,
)

pytestmark = pytest.mark.skipif(
    os.getenv("SENTINEL_RUN_DB_TESTS") != "1",
    reason="Requires local migrated PostgreSQL",
)


@pytest.fixture
def factory():
    settings = Settings()

    assert settings.environment == "development"
    assert settings.db_host in {
        "127.0.0.1",
        "localhost",
    }
    assert settings.db_name == "sentinel"

    engine = build_engine(settings)

    try:
        yield build_session_factory(engine)

    finally:
        engine.dispose()


def test_rollback(factory) -> None:
    case_id = uuid4()

    with pytest.raises(
        RuntimeError,
        match="simulated failure",
    ):
        with factory.begin() as session:
            session.add(
                Investigation(
                    id=case_id,
                    customer_id=uuid4(),
                    transaction_id=uuid4(),
                )
            )

            session.flush()

            raise RuntimeError("simulated failure")

    with factory() as session:
        assert (
            session.get(
                Investigation,
                case_id,
            )
            is None
        )


def test_duplicate_active_case(factory) -> None:
    customer_id = uuid4()
    transaction_id = uuid4()
    first_id = uuid4()

    with pytest.raises(IntegrityError) as failure:
        with factory.begin() as session:
            session.add(
                Investigation(
                    id=first_id,
                    customer_id=customer_id,
                    transaction_id=transaction_id,
                )
            )

            session.flush()

            session.add(
                Investigation(
                    customer_id=customer_id,
                    transaction_id=transaction_id,
                )
            )

            session.flush()

    assert failure.value.orig.diag.constraint_name == (
        "uq_active_investigation_transaction"
    )

    with factory() as session:
        assert (
            session.get(
                Investigation,
                first_id,
            )
            is None
        )
