from app.shared.access import Permission
from app.shared.request_context import Actor
from app.shared.scope import Scope


class CasePolicy:
    """What people wrote and photographed is for support alone. A seller sees that there is a case,
    and the rest once the buyer agreed."""

    def read(self, actor: Actor) -> None:
        actor.scope_for(Permission.CASES_READ)

    def answer(self, actor: Actor) -> None:
        actor.scope_for(Permission.CASES_ANSWER)

    def of_own_parcels(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.PARCELS_READ)
