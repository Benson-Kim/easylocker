from collections.abc import Mapping
from enum import Enum
from types import MappingProxyType

from app.shared.errors import Forbidden
from app.shared.request_context import Actor, ActorKind
from app.shared.scope import Scope


class ParcelPermission(str, Enum):
    PARCELS_READ = "parcels.read"
    PARCELS_BOOK = "parcels.book"
    PARCELS_CANCEL = "parcels.cancel"
    PARCELS_RETURN = "parcels.return"
    RECIPIENTS_READ = "recipients.read"
    RECIPIENTS_MANAGE = "recipients.manage"


_SELLER = frozenset(ParcelPermission)

HELD_BY: Mapping[str, frozenset[ParcelPermission]] = MappingProxyType(
    {"seller_admin": _SELLER, "seller_staff": _SELLER}
)
"""Stands in for the permission registry that identity brings."""


class ParcelPolicy:
    """Who may do what to parcels and saved recipients. Records outside the returned scope are
    reported as missing, never as forbidden."""

    def read_parcels(self, actor: Actor) -> Scope:
        return self._scope(actor, ParcelPermission.PARCELS_READ)

    def book(self, actor: Actor) -> Scope:
        return self._own_organisation(actor, ParcelPermission.PARCELS_BOOK)

    def cancel(self, actor: Actor) -> Scope:
        return self._scope(actor, ParcelPermission.PARCELS_CANCEL)

    def request_return(self, actor: Actor) -> Scope:
        return self._scope(actor, ParcelPermission.PARCELS_RETURN)

    def read_recipients(self, actor: Actor) -> Scope:
        return self._scope(actor, ParcelPermission.RECIPIENTS_READ)

    def manage_recipients(self, actor: Actor) -> Scope:
        return self._own_organisation(actor, ParcelPermission.RECIPIENTS_MANAGE)

    def _own_organisation(self, actor: Actor, permission: ParcelPermission) -> Scope:
        """For making new records, which must belong to one seller."""
        scope = self._scope(actor, permission)
        if scope.organisation_id is None:
            raise Forbidden("Choose the seller you are working for first.")
        return scope

    def _scope(self, actor: Actor, permission: ParcelPermission) -> Scope:
        """The only place that decides whether a permission is held. The registry replaces it."""
        held = HELD_BY.get(actor.role or "", frozenset())
        if (
            actor.kind is not ActorKind.PERSON
            or actor.organisation_id is None
            or permission not in held
        ):
            raise Forbidden
        return Scope.organisation(actor.organisation_id)
