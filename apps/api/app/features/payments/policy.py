from uuid import UUID

from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class PaymentPolicy:
    """The seller's own people pay our fee. Our staff read it and never pay for anybody. Nobody at
    all can say that something was paid: only the provider's own word does that. Finance decides
    what happens to money that fits nothing."""

    def read(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.FEES_READ)

    def read_all(self, actor: Actor) -> None:
        """What came in and fits nothing can be anybody's."""
        if not actor.scope_for(Permission.PAYMENTS_READ).everything:
            raise Forbidden("Only our finance can see this.")

    def settle(self, actor: Actor) -> None:
        """Puts money where it belongs. It never makes any."""
        if not actor.scope_for(Permission.PAYMENTS_SETTLE).everything:
            raise Forbidden("Only our finance can do this.")

    def set_payout_number(self, actor: Actor) -> UUID:
        """The seller's own administrators. Never our staff, who send the money."""
        seller_id = actor.scope_for(Permission.ORGANISATIONS_UPDATE).organisation_id
        if seller_id is None:
            raise Forbidden("Only the seller's own administrators can do this.")
        return seller_id

    def read_payout_number(self, actor: Actor) -> UUID:
        seller_id = actor.scope_for(Permission.SELLER_MONEY_READ).organisation_id
        if seller_id is None:
            raise Forbidden("Only the seller's own administrators can see this.")
        return seller_id

    def pay_out(self, actor: Actor) -> None:
        if not actor.scope_for(Permission.PAYOUTS_SEND).everything:
            raise Forbidden("Only our finance can do this.")

    def pay(self, actor: Actor) -> Scope:
        scope = actor.scope_for(Permission.FEES_PAY)
        if scope.organisation_id is None:
            raise Forbidden("Only the seller's own people can pay this.")
        return scope
