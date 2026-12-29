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

    def pay(self, actor: Actor) -> Scope:
        scope = actor.scope_for(Permission.FEES_PAY)
        if scope.organisation_id is None:
            raise Forbidden("Only the seller's own people can pay this.")
        return scope
