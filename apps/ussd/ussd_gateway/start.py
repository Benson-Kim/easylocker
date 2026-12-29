"""Outside development the menu runs only when nobody but the gateway can reach it."""

from app.shared.settings import UssdSettings

WIDEST = {4: 16, 6: 32}
"""The shortest prefix, for each version of the protocol."""
LEAST_LETTERS = 12


class NotSafeToStartError(Exception):
    """Whoever could call the menu could call it in the name of any phone."""


def refuse_unsafe(settings: UssdSettings) -> None:
    if settings.in_development:
        return
    secret = settings.ussd_secret
    if secret is None:
        raise NotSafeToStartError("Set USSD_SECRET.")
    if len(set(secret.get_secret_value())) < LEAST_LETTERS:
        raise NotSafeToStartError("USSD_SECRET is easy to guess. Make a random one.")
    if not settings.ussd_from:
        raise NotSafeToStartError("Set USSD_FROM to the networks that the gateway calls from.")
    if any(network.prefixlen < WIDEST[network.version] for network in settings.ussd_from):
        raise NotSafeToStartError("USSD_FROM names more addresses than a gateway has.")
