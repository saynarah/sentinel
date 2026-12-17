from sqlalchemy import Connection, Engine, create_engine, text

from services.mock_banking.config import NovaSettings


def create_nova_engine(
    settings: NovaSettings,
    *,
    migration: bool = False,
) -> Engine:
    return create_engine(
        settings.database_url(migration=migration),
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=0,
        connect_args={"connect_timeout": 5},
    )


def verify_connection(
    connection: Connection,
    settings: NovaSettings,
    *,
    migration: bool = False,
) -> None:
    database, username = connection.execute(
        text("SELECT current_database(), current_user")
    ).one()

    expected_user = "nova_owner" if migration else "nova_seed"

    if database != settings.database_name:
        raise RuntimeError("Unexpected Nova database")

    if username != expected_user:
        raise RuntimeError("Unexpected Nova database identity")
