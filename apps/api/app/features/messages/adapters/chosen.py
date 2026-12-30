"""The providers that the environment names."""

from collections.abc import Sequence

import httpx2
from pydantic import SecretStr

from app.features.messages.adapters.africas_talking import AfricasTalking
from app.features.messages.adapters.calls import new_client
from app.features.messages.adapters.console import NAME as CONSOLE
from app.features.messages.adapters.console import Console
from app.features.messages.adapters.infobip import NAME as INFOBIP
from app.features.messages.adapters.infobip import Infobip
from app.features.messages.ports import SmsProvider
from app.shared.secret import Secret
from app.shared.settings import MessageSettings


class NothingCanBeSentError(Exception):
    """A deployment error: people would wait for messages, and none would arrive."""


def providers_from(
    settings: MessageSettings, client: httpx2.Client | None = None
) -> Sequence[SmsProvider]:
    """In the order of preference. Raises NothingCanBeSentError with the names of what is missing,
    and never with a value."""
    names, where = settings.sms_providers, settings.environment
    if not names and settings.in_development:
        return [Console()]
    if not names:
        raise NothingCanBeSentError(f"no message can be sent in {where}: set SMS_PROVIDERS")
    if len(set(names)) != len(names):
        raise NothingCanBeSentError("SMS_PROVIDERS names a provider twice")
    if CONSOLE in names and not settings.in_development:
        raise NothingCanBeSentError(f"the console sends nothing, so it is refused in {where}")
    if not settings.in_development:
        _require(settings, "sms_report_secret")
    client = client or new_client()
    return [_provider(name, settings, client) for name in names]


def _provider(name: str, settings: MessageSettings, client: httpx2.Client) -> SmsProvider:
    if name == CONSOLE:
        return Console()
    if name == INFOBIP:
        _require(settings, "infobip_base_url", "infobip_api_key", "infobip_sender")
        if settings.infobip_base_url and settings.infobip_base_url.scheme != "https":
            raise NothingCanBeSentError("INFOBIP_BASE_URL has to start with https")
        return Infobip(
            client,
            base_url=str(settings.infobip_base_url),
            api_key=_secret(settings.infobip_api_key),
            sender=settings.infobip_sender or "",
            report_url=report_url(settings, name),
            signing_secret=_secret(settings.infobip_signing_secret)
            if settings.infobip_signing_secret
            else None,
        )
    _require(settings, "africastalking_username", "africastalking_api_key")
    if settings.africastalking_username != "sandbox":
        _require(settings, "africastalking_sender")
    return AfricasTalking(
        client,
        username=settings.africastalking_username or "",
        api_key=_secret(settings.africastalking_api_key),
        sender=settings.africastalking_sender,
    )


def report_url(settings: MessageSettings, provider: str) -> Secret | None:
    """Where a provider sends its reports. None while the server has no public address."""
    if settings.public_api_url is None or settings.sms_report_secret is None:
        return None
    base = str(settings.public_api_url).rstrip("/")
    return Secret(
        f"{base}/message-reports/{provider}/{settings.sms_report_secret.get_secret_value()}"
    )


def _require(settings: MessageSettings, *names: str) -> None:
    missing = [name.upper() for name in names if getattr(settings, name) is None]
    if missing:
        raise NothingCanBeSentError(f"no message can be sent: set {', '.join(missing)}")


def _secret(value: SecretStr | None) -> Secret:
    return Secret(value.get_secret_value() if value else "")
