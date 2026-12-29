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
SENDER_NAME = r"^[A-Za-z0-9_-]{3,11}$"
"""What Safaricom registers: at most 11 characters and no space."""
DEVELOPMENT_ENVIRONMENTS = frozenset({"local", "test"})


def split_names(value: object) -> object:
    if isinstance(value, str):
        return tuple(name.strip() for name in value.split(",") if name.strip())
    return value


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


SmsProviderName = Literal["africastalking", "infobip", "console"]


class MessageSettings(DatabaseSettings):
    """Who sends our messages, the preferred provider first. Nothing here has a value of its own,
    so a server without them knows that it can send nothing."""

    sms_providers: Annotated[tuple[SmsProviderName, ...], NoDecode] = ()
    sms_report_secret: SecretStr | None = Field(default=None, min_length=32, max_length=128)
    public_api_url: HttpUrl | None = None
    africastalking_username: str | None = None
    africastalking_api_key: SecretStr | None = None
    africastalking_sender: str | None = Field(default=None, pattern=SENDER_NAME)
    infobip_base_url: HttpUrl | None = None
    infobip_api_key: SecretStr | None = None
    infobip_sender: str | None = Field(default=None, pattern=SENDER_NAME)
    infobip_signing_secret: SecretStr | None = Field(default=None, min_length=16)

    @field_validator("sms_providers", mode="before")
    @classmethod
    def split_the_names(cls, value: object) -> object:
        return split_names(value)


class SharedCounterSettings(CodeSettings):
    """For limits that every server counts together."""

    redis_url: RedisDsn = Field(repr=False)


class UssdSettings(SharedCounterSettings):
    """The gateway that calls us when somebody dials our short code. It signs nothing, so the
    secret in the address is all that tells it from a stranger."""

    ussd_provider: Literal["africastalking"] = "africastalking"
    ussd_secret: SecretStr | None = Field(default=None, min_length=32, max_length=128)
    ussd_from: Annotated[tuple[IPvAnyNetwork, ...], NoDecode] = Field(
        default=(), description="Where its calls come from. Empty lets every address try."
    )

    @field_validator("ussd_from", mode="before")
    @classmethod
    def split_the_networks(cls, value: object) -> object:
        return split_names(value)


class Settings(SharedCounterSettings, MessageSettings):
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
