"""Every route declares who may call it, with exactly one of these. A test walks the routes."""

from collections.abc import Callable
from typing import Any
from uuid import UUID

from fastapi import Depends, Request

from app.shared.access import Permission
from app.shared.errors import Conflict
from app.shared.http.actor import CurrentPerson
from app.shared.request_context import Actor

ACCESS_RULE = "access_rule"
PUBLIC = "public"
SIGNED_IN = "signed_in"
DEVICE = "device"
BUYER = "buyer"
PROVIDER = "provider"
EXPECTED_ORGANISATION = "X-Expected-Organisation"


def _declared(check: Callable[..., None], rule: str) -> Any:
    check.__dict__[ACCESS_RULE] = rule
    return Depends(check)


def requires(permission: Permission) -> Any:
    """Refuses the request before its body is read. The feature's policy still decides which
    records the permission reaches, because other channels call the same commands."""

    def check(request: Request, actor: CurrentPerson) -> None:
        refuse_another_organisation(request, actor)
        actor.scope_for(permission)

    return _declared(check, permission.value)


def refuse_another_organisation(request: Request, actor: Actor) -> None:
    """A page that still shows one organisation must not write to another, which the same person
    chose in a second window, nor show its rows. Everything that a permission guards passes here
    before anything is read or recorded, so the same idempotency key works once the person switched
    back. What people do to their own account, such as switching, is not guarded by a permission
    and never refused. The header's form is checked where it is declared, with the read or the
    write."""
    expected = request.headers.get(EXPECTED_ORGANISATION)
    if expected is None:
        return
    try:
        same = UUID(expected) == actor.organisation_id
    except ValueError:
        return
    if not same:
        raise Conflict(
            "You are working for another organisation now, maybe because of another window. Switch"
            " back, or load the page again.",
            code="organisation_changed",
        )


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


def by_an_opened_parcel(check: Callable[..., Any]) -> Any:
    """For whoever opened one parcel without an account. check finds their visit, or refuses the
    request before its body is read. The feature says what each visit may see."""
    return _declared(check, BUYER)


def called_by_a_provider() -> Any:
    """As above, for a company that sends us reports."""

    def check() -> None:
        return None

    return _declared(check, PROVIDER)


def access_rule(dependency: object) -> str | None:
    rule: str | None = getattr(dependency, ACCESS_RULE, None)
    return rule
