from uuid import UUID

from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class TermsPolicy:
    def read_all(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.TERMS_READ)

    def manage(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.TERMS_MANAGE)

    def accept(self, actor: Actor) -> UUID:
        """The seller that this person may bind. Our own staff never agree for a seller."""
        scope = actor.scope_for(Permission.ORGANISATIONS_UPDATE)
        if scope.organisation_id is None:
            raise Forbidden("Only an administrator of the seller can agree to the terms.")
        return scope.organisation_id

    def read_acceptances(self, actor: Actor) -> Scope:
        """A seller reads its own."""
        if Permission.TERMS_READ in actor.access.permissions:
            return actor.scope_for(Permission.TERMS_READ)
        return actor.scope_for(Permission.PARCELS_READ)

    def _require_everywhere(self, actor: Actor, permission: Permission) -> None:
        if not actor.scope_for(permission).everything:
            raise Forbidden
