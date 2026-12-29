from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor


class HoldPolicy:
    """Only the platform's own staff know of a hold. What sellers and recipients see is that a
    parcel does not move for now."""

    def manage(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.HOLDS_MANAGE)

    def decide(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.HOLDS_DECIDE)

    def _require_everywhere(self, actor: Actor, permission: Permission) -> None:
        if not actor.scope_for(permission).everything:
            raise Forbidden
