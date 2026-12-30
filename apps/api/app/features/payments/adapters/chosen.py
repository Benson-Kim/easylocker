"""The provider that the environment names."""

import httpx2
from pydantic import SecretStr

from app.features.payments.adapters.calls import new_client
from app.features.payments.adapters.daraja import LIVE, SANDBOX, Daraja, DarajaAccount
from app.features.payments.adapters.pretend import PretendTill
from app.features.payments.ports import PaymentProvider
from app.shared.clock import Clock
from app.shared.secret import Secret
from app.shared.settings import PaymentSettings

NAMES_THAT_ARE_REFUSED = ("mpesa", "safaricom", "query", "sql", "exec", "cmd")
"""M-Pesa takes no callback address that holds one of these."""


class NoMoneyCanComeError(Exception):
    """A deployment error: sellers would be asked to pay, and nothing would reach us."""


def provider_from(
    settings: PaymentSettings, clock: Clock, client: httpx2.Client | None = None
) -> PaymentProvider:
    """Raises NoMoneyCanComeError with the names of what is missing, and never with a value."""
    name, where = settings.payment_provider, settings.environment
    if name is None and settings.in_development:
        return PretendTill(clock)
    if name is None:
        raise NoMoneyCanComeError(f"nobody can pay in {where}: set PAYMENT_PROVIDER")
    if name == "pretend":
        if not settings.in_development:
            raise NoMoneyCanComeError(f"the pretend till takes no money, so not in {where}")
        return PretendTill(clock)
    needed = [
        "mpesa_shortcode",
        "mpesa_consumer_key",
        "mpesa_consumer_secret",
        "mpesa_passkey",
        "payment_report_secret",
        "public_api_url",
    ]
    if not settings.in_development:
        needed.append("payment_reports_from")
    missing = [name.upper() for name in needed if not getattr(settings, name)]
    if missing:
        raise NoMoneyCanComeError(f"nobody can pay: set {', '.join(missing)}")
    return Daraja(
        client or new_client(),
        DarajaAccount(
            url=LIVE if settings.mpesa_is_live else SANDBOX,
            shortcode=settings.mpesa_shortcode or "",
            consumer_key=_secret(settings.mpesa_consumer_key),
            consumer_secret=_secret(settings.mpesa_consumer_secret),
            passkey=_secret(settings.mpesa_passkey),
            report_url=_report_url(settings),
            initiator=settings.mpesa_initiator,
            payout_shortcode=settings.mpesa_payout_shortcode,
            security_credential=(
                _secret(settings.mpesa_security_credential)
                if settings.mpesa_security_credential
                else None
            ),
        ),
        clock,
    )


def _report_url(settings: PaymentSettings) -> Secret:
    """Its last part, which is added for each kind, says what is reported."""
    base = str(settings.public_api_url).rstrip("/")
    secret = _secret(settings.payment_report_secret).reveal()
    url = f"{base}/payment-reports/{secret}"
    if any(word in url.lower() for word in NAMES_THAT_ARE_REFUSED):
        raise NoMoneyCanComeError(
            "M-Pesa refuses this callback address: choose another PAYMENT_REPORT_SECRET, or a"
            " host without its name in it"
        )
    if not settings.in_development and not base.startswith("https://"):
        raise NoMoneyCanComeError("PUBLIC_API_URL has to start with https")
    return Secret(url)


def _secret(value: SecretStr | None) -> Secret:
    return Secret(value.get_secret_value() if value else "")
