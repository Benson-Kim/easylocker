from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class NumberChangePolicy:
    """A seller reaches the parcels they booked, and our own staff every one."""

    def ask(self, actor: Actor) -> Scope:
        if self.is_staff(actor):
            return Scope.all_organisations()
        return self.answer_for_seller(actor)

    def read(self, actor: Actor) -> Scope:
        return self.ask(actor)

    def answer_for_seller(self, actor: Actor) -> Scope:
        scope = actor.scope_for(Permission.PARCELS_BOOK)
        if scope.organisation_id is None:
            raise Forbidden("Only the seller can answer this.")
        return scope

    def decide(self, actor: Actor) -> None:
        if not actor.scope_for(Permission.RECIPIENT_PHONES_CHANGE).everything:
            raise Forbidden

    def is_staff(self, actor: Actor) -> bool:
        return Permission.RECIPIENT_PHONES_CHANGE in actor.access.everywhere
