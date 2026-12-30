from uuid import UUID

from app.features.pricing.domain.rates import CardKind
from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class PricingPolicy:
    """Organisations keep their own rate cards. The platform's own fee needs a permission of its
    own on top. Whoever may book may see what the published cards charge."""

    def read(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.RATE_CARDS_READ)

    def manage(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.RATE_CARDS_MANAGE)

    def manage_kind(self, actor: Actor, kind: CardKind) -> None:
        if (
            kind is CardKind.PLATFORM
            and not actor.scope_for(Permission.PLATFORM_RATES_MANAGE).everything
        ):
            raise Forbidden("Only the platform can set its fee.")

    def owner_for(self, actor: Actor, kind: CardKind, requested: UUID | None) -> UUID:
        """The organisation a new card belongs to, and so who is paid by it. Only staff whose
        permission reaches every organisation may name another one."""
        self.manage_kind(actor, kind)
        owner = requested or actor.organisation_id
        if owner is None or not self.manage(actor).covers(owner):
            raise Forbidden("You cannot keep a rate card for that organisation.")
        if kind is CardKind.PLATFORM and owner != actor.organisation_id:
            raise Forbidden("The platform's fee is paid to the platform.")
        return owner

    def quote(self, actor: Actor) -> None:
        actor.scope_for(Permission.PARCELS_BOOK)
