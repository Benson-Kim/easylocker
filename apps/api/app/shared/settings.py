from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    Field,
    HttpUrl,
    IPvAnyNetwork,
    PostgresDsn,
    RedisDsn,
    SecretStr,
    field_validator,
)
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.shared.keys import KeyRing
from app.shared.request_hash import RequestHasher

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
ENV_FILES = (REPOSITORY_ROOT / ".env", REPOSITORY_ROOT / ".local" / "db.env")
Environment = Literal["local", "test", "ci", "staging", "production"]
DEVELOPMENT_ENVIRONMENTS = frozenset({"local", "test"})


class EnvironmentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILES, extra="ignore", hide_input_in_errors=True)


class DatabaseSettings(EnvironmentSettings):
    database_url: PostgresDsn = Field(repr=False)
    environment: Environment

    @property
    def in_development(self) -> bool:
        return self.environment in DEVELOPMENT_ENVIRONMENTS


def _refuse_unusable_keys(value: SecretStr) -> SecretStr:
    KeyRing.parse(value.get_secret_value())
    return value


Keys = Annotated[SecretStr, AfterValidator(_refuse_unusable_keys)]


class CodeSettings(DatabaseSettings):
    """What the worker needs to make sign-in codes and hand-over codes."""

    login_code_keys: Keys
    grant_code_keys: Keys

    @property
    def login_code_key_ring(self) -> KeyRing:
        return KeyRing.parse(self.login_code_keys.get_secret_value())

    @property
    def grant_code_key_ring(self) -> KeyRing:
        return KeyRing.parse(self.grant_code_keys.get_secret_value())


class PaymentSettings(DatabaseSettings):
    """Who collects our fee. Nothing here has a value of its own, so a server without them knows
    that nobody can pay."""

    payment_provider: Literal["mpesa", "pretend"] | None = None
    payment_report_secret: SecretStr | None = Field(default=None, min_length=32, max_length=128)
    payment_reports_from: Annotated[tuple[IPvAnyNetwork, ...], NoDecode] = Field(
        default=(), description="Where the provider's reports come from."
    )
    public_api_url: HttpUrl | None = None
    mpesa_is_live: bool = False
    mpesa_shortcode: str | None = Field(default=None, pattern=r"^[0-9]{5,7}$")
    mpesa_consumer_key: SecretStr | None = None
    mpesa_consumer_secret: SecretStr | None = None
    mpesa_passkey: SecretStr | None = None
    mpesa_payout_shortcode: str | None = Field(default=None, pattern=r"^[0-9]{5,7}$")
    mpesa_initiator: str | None = Field(default=None, max_length=100)
    mpesa_security_credential: SecretStr | None = Field(
        default=None, description="With the initiator, for refunds. Without them people do those."
    )

    @field_validator("payment_reports_from", mode="before")
    @classmethod
    def split_the_networks(cls, value: object) -> object:
        if isinstance(value, str):
            return tuple(name.strip() for name in value.split(",") if name.strip())
        return value


class Settings(CodeSettings, PaymentSettings):
    redis_url: RedisDsn = Field(repr=False)
    request_hash_keys: Keys
    tax_id_keys: Keys
    tax_id_index_key: Keys
    device_verifier_keys: Keys
    platform_signing_key: Keys

    @property
    def request_hasher(self) -> RequestHasher:
        return RequestHasher.parse(self.request_hash_keys.get_secret_value())

    @property
    def tax_id_key_ring(self) -> KeyRing:
        return KeyRing.parse(self.tax_id_keys.get_secret_value())

    @property
    def device_verifier_key_ring(self) -> KeyRing:
        return KeyRing.parse(self.device_verifier_keys.get_secret_value())

    @field_validator("tax_id_index_key")
    @classmethod
    def refuse_a_second_index_key(cls, value: SecretStr) -> SecretStr:
        if len(KeyRing.parse(value.get_secret_value()).keys) != 1:
            raise ValueError("the index is made with exactly one key; see the identity runbook")
        return value

    @field_validator("platform_signing_key")
    @classmethod
    def refuse_a_second_signing_key(cls, value: SecretStr) -> SecretStr:
        if len(KeyRing.parse(value.get_secret_value()).keys) != 1:
            raise ValueError("devices know exactly one platform key; see the devices runbook")
        return value

    @property
    def platform_signing_secret(self) -> bytes:
        ring = KeyRing.parse(self.platform_signing_key.get_secret_value())
        return ring.keys[ring.current]

    @property
    def tax_id_index_secret(self) -> bytes:
        ring = KeyRing.parse(self.tax_id_index_key.get_secret_value())
        return ring.keys[ring.current]


class MigrationSettings(EnvironmentSettings):
    migration_database_url: PostgresDsn = Field(repr=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
