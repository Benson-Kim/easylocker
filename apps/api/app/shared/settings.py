from functools import lru_cache
from pathlib import Path

from pydantic import PostgresDsn, RedisDsn, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
ENV_FILES = (REPOSITORY_ROOT / ".env", REPOSITORY_ROOT / ".local" / "db.env")
DEVELOPMENT_ENVIRONMENTS = frozenset({"local", "test"})


class EnvironmentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILES, extra="ignore", hide_input_in_errors=True)


class DatabaseSettings(EnvironmentSettings):
    database_url: PostgresDsn
    environment: str = "local"


class Settings(DatabaseSettings):
    redis_url: RedisDsn
    stub_actor_enabled: bool = False

    @model_validator(mode="after")
    def refuse_stub_actor_outside_development(self) -> "Settings":
        if self.stub_actor_enabled and self.environment not in DEVELOPMENT_ENVIRONMENTS:
            raise ValueError("STUB_ACTOR_ENABLED is only allowed when ENVIRONMENT is local or test")
        return self


class MigrationSettings(EnvironmentSettings):
    migration_database_url: PostgresDsn


@lru_cache
def get_settings() -> Settings:
    return Settings()
