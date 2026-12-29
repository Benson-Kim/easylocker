from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class PaymentPolicy:
    """The seller's own people pay our fee. Our staff read it and never pay for anybody. Nobody at
    all can say that something was paid: only the provider's own answer does that."""

    def read(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.FEES_READ)

    def pay(self, actor: Actor) -> Scope:
        scope = actor.scope_for(Permission.FEES_PAY)
        if scope.organisation_id is None:
            raise Forbidden("Only the seller's own people can pay this.")
        return scope
