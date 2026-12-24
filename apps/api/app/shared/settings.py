from functools import lru_cache
from pathlib import Path

from pydantic import PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings, SettingsConfigDict

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
ENV_FILES = (REPOSITORY_ROOT / ".env", REPOSITORY_ROOT / ".local" / "db.env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILES, extra="ignore", hide_input_in_errors=True)

    database_url: PostgresDsn
    redis_url: RedisDsn
    environment: str = "local"


class MigrationSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILES, extra="ignore", hide_input_in_errors=True)

    migration_database_url: PostgresDsn


@lru_cache
def get_settings() -> Settings:
    return Settings()
