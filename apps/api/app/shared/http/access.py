"""Every route declares who may call it, with exactly one of these. A test walks the routes."""

from collections.abc import Callable
from typing import Any

from fastapi import Depends

from app.shared.access import Permission
from app.shared.http.actor import CurrentPerson

ACCESS_RULE = "access_rule"
PUBLIC = "public"
SIGNED_IN = "signed_in"
DEVICE = "device"
PROVIDER = "provider"


def _declared(check: Callable[..., None], rule: str) -> Any:
    check.__dict__[ACCESS_RULE] = rule
    return Depends(check)


def requires(permission: Permission) -> Any:
    """Refuses the request before its body is read. The feature's policy still decides which
    records the permission reaches, because other channels call the same commands."""

    def check(actor: CurrentPerson) -> None:
        actor.scope_for(permission)

    return _declared(check, permission.value)


def for_anyone_signed_in() -> Any:
    """For what a person does to their own account."""

    def check(actor: CurrentPerson) -> None:
        return None

    return _declared(check, SIGNED_IN)


def open_to_everyone() -> Any:
    def check() -> None:
        return None

    return _declared(check, PUBLIC)


def signed_by_a_device() -> Any:
    """The event intake of the route proves the sender. This only declares it."""

    def check() -> None:
        return None

    return _declared(check, DEVICE)


def called_by_a_provider() -> Any:
    """As above, for a company that sends us reports."""

    def check() -> None:
        return None

    return _declared(check, PROVIDER)


def access_rule(dependency: object) -> str | None:
    rule: str | None = getattr(dependency, ACCESS_RULE, None)
    return rule
