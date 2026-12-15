from uuid import uuid4

from sentinel.core.config import Settings
from sentinel.infrastructure.database.models import Investigation
from sentinel.infrastructure.database.repositories import (
    InvestigationRepository,
)
from sentinel.infrastructure.database.session import (
    build_engine,
    build_session_factory,
)


def main() -> None:
    settings = Settings()

    if settings.environment != "development":
        raise RuntimeError("Local synthetic development only")

    if settings.db_host not in {
        "127.0.0.1",
        "localhost",
    }:
        raise RuntimeError("Use a local database")

    engine = build_engine(settings)
    factory = build_session_factory(engine)

    case_id = uuid4()

    try:
        with factory.begin() as session:
            repository = InvestigationRepository(session)

            repository.add(
                Investigation(
                    id=case_id,
                    customer_id=uuid4(),
                    transaction_id=uuid4(),
                )
            )

        with factory() as session:
            repository = InvestigationRepository(session)

            case = repository.get(case_id)

            assert case is not None

            print(f"Persisted case: {case.id}; status={case.status}")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
