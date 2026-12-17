from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from services.mock_banking.config import NovaSettings
from services.mock_banking.database import (
    create_nova_engine,
    verify_connection,
)
from services.mock_banking.fixtures import stable_id
from services.mock_banking.queries import gross_spending


def main() -> None:
    settings = NovaSettings()
    engine = create_nova_engine(settings)

    local_zone = ZoneInfo("America/Fortaleza")

    start = datetime(
        2026,
        11,
        1,
        tzinfo=local_zone,
    )

    end = datetime(
        2026,
        12,
        1,
        tzinfo=local_zone,
    )

    try:
        with Session(engine) as session:
            verify_connection(
                session.connection(),
                settings,
            )

            result = gross_spending(
                session,
                customer_id=stable_id("customer:mariana"),
                category="GROCERIES",
                start=start,
                end=end,
            )

            print(f"November gross groceries: BRL {result}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
