import string

import pytest
from devdb.callers import TEST_KEYS
from pydantic import ValidationError

from app.shared.settings import UssdSettings
from ussd_gateway.start import NotSafeToStartError, refuse_unsafe

LETTERS = string.ascii_letters
GATEWAYS = ["203.0.113.0/28", "203.0.113.7", "10.1.0.0/16,2001:db8::/48"]


def settings(environment="production", secret: str | None = LETTERS, come_from="203.0.113.0/28"):
    return UssdSettings.model_validate(
        {
            **TEST_KEYS,
            "environment": environment,
            "database_url": "postgresql+psycopg://app@localhost/app",
            "redis_url": "redis://localhost",
            "ussd_secret": secret,
            "ussd_from": come_from,
        }
    )


@pytest.mark.parametrize("environment", ["staging", "production"])
@pytest.mark.parametrize("come_from", GATEWAYS)
def test_with_a_secret_and_the_addresses_of_the_gateway_it_starts(environment, come_from) -> None:
    refuse_unsafe(settings(environment, come_from=come_from))


@pytest.mark.parametrize(
    "missing",
    [
        {"secret": None},
        {"secret": "s" * 40},
        {"secret": "abcabcabc" * 5},
        {"come_from": ""},
        {"come_from": "0.0.0.0/0"},
        {"come_from": "203.0.113.0/28,10.0.0.0/8"},
        {"come_from": "::/0"},
    ],
)
def test_without_them_it_does_not(missing) -> None:
    with pytest.raises(NotSafeToStartError) as refusal:
        refuse_unsafe(settings(**missing))
    assert "sss" not in str(refusal.value)
    refuse_unsafe(settings("local", **missing))


def test_a_short_secret_is_no_secret() -> None:
    with pytest.raises(ValidationError):
        settings(secret=LETTERS[:31])
