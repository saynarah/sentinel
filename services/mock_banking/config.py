from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class NovaSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="NOVA_",
        extra="ignore",
    )

    environment: Literal["development", "test"]

    db_host: str = "127.0.0.1"
    db_port: int = 5433

    db_password: SecretStr | None = None
    seed_password: SecretStr | None = None

    allow_seed: bool = False

    @property
    def database_name(self) -> str:
        if self.environment == "test":
            return "nova_banking_test"

        return "nova_banking"

    def database_url(self, *, migration: bool = False) -> URL:
        if self.db_host not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Nova development tooling requires a loopback host")

        username = "nova_owner" if migration else "nova_seed"

        secret = self.db_password if migration else self.seed_password

        if secret is None or not secret.get_secret_value():
            raise ValueError(f"Missing database password for {username}")

        return URL.create(
            drivername="postgresql+psycopg",
            username=username,
            password=secret.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.database_name,
        )
