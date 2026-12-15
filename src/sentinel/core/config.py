from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    app_name: str = "Sentinel"
    app_version: str = "0.1.0"

    environment: Literal["development", "test", "production"] = "development"

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    db_host: str = "127.0.0.1"
    db_port: int = 5433
    db_name: str = "sentinel"

    db_password: SecretStr | None = None
    migration_password: SecretStr | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SENTINEL_",
        extra="ignore",
    )

    def database_url(self, *, migration: bool = False) -> URL:
        password = self.migration_password if migration else self.db_password

        if password is None or not password.get_secret_value():
            raise ValueError("Required database credential is missing")

        return URL.create(
            "postgresql+psycopg",
            username="sentinel_owner" if migration else "sentinel_app",
            password=password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )
