from sqlalchemy import text

from services.mock_banking.config import NovaSettings
from services.mock_banking.database import (
    create_nova_engine,
    verify_connection,
)


def main() -> None:
    settings = NovaSettings()
    engine = create_nova_engine(settings)

    try:
        with engine.connect() as connection:
            verify_connection(connection, settings)

            result = connection.execute(text("SELECT 1")).scalar_one()

            print(f"Nova connection successful: {result}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
