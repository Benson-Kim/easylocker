from app.shared.access import Permission
from app.shared.request_context import Actor
from app.shared.scope import Scope


class BuyerPolicy:
    def make_link(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.PARCELS_BOOK)
