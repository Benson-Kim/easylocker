from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class PayOnDeliveryPolicy:
    """Whoever may read a parcel may read what is owed for it. Only the seller's own people
    answer for the money and choose the till: the platform never touches it, so its staff cannot
    either. Once a parcel ended without a delivery, support writes down how it was settled.
    Records outside the returned scope are reported as missing."""

    def read(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.PARCELS_READ)

    def settle(self, actor: Actor) -> None:
        """Neither side may write down for itself how their money was settled."""
        if not actor.scope_for(Permission.PAY_ON_DELIVERY_SETTLE).everything:
            raise Forbidden("Only support can close this, after asking both sides.")

    def answer(self, actor: Actor) -> Scope:
        return self._own_seller(actor, Permission.PAY_ON_DELIVERY_ANSWER)

    def read_till(self, actor: Actor) -> Scope:
        return self._own_seller(actor, Permission.PARCELS_BOOK)

    def change_till(self, actor: Actor) -> Scope:
        return self._own_seller(actor, Permission.ORGANISATIONS_UPDATE)

    def _own_seller(self, actor: Actor, permission: Permission) -> Scope:
        scope = actor.scope_for(permission)
        if scope.organisation_id is None:
            raise Forbidden("Only the seller's own people can do this.")
        return scope
