from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from services.mock_banking.config import NovaSettings
from services.mock_banking.database import verify_connection
from services.mock_banking.models import NovaBase

target_metadata = NovaBase.metadata


def include_name(name, type_, parent_names):
    if type_ == "schema":
        return name == "nova"

    return True


def run_migrations_offline() -> None:
    context.configure(
        dialect_name="postgresql",
        target_metadata=target_metadata,
        literal_binds=True,
        include_schemas=True,
        include_name=include_name,
        version_table_schema="public",
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    settings = NovaSettings()

    engine = create_engine(
        settings.database_url(migration=True),
        poolclass=NullPool,
        connect_args={"connect_timeout": 5},
    )

    try:
        with engine.connect() as connection:
            verify_connection(
                connection,
                settings,
                migration=True,
            )

            connection.rollback()

            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                include_schemas=True,
                include_name=include_name,
                compare_type=True,
                version_table_schema="public",
            )

            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
