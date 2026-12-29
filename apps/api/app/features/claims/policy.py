from uuid import UUID

from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class ClaimPolicy:
    def read(self, actor: Actor) -> Scope:
        """Our own staff read all, a seller its own."""
        if Permission.CLAIMS_READ in actor.access.permissions:
            return actor.scope_for(Permission.CLAIMS_READ)
        return actor.scope_for(Permission.CLAIMS_FILE)

    def read_all(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.CLAIMS_READ)

    def file(self, actor: Actor) -> UUID:
        seller_id = actor.scope_for(Permission.CLAIMS_FILE).organisation_id
        if seller_id is None:
            raise Forbidden("Choose the seller you are working for first.")
        return seller_id

    def prepare(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.CLAIMS_PREPARE)

    def decide(self, actor: Actor, *, is_owners_matter: bool) -> None:
        """Finance decides. What the owner has to know of can be decided by operations as well."""
        permissions = [Permission.CLAIMS_DECIDE]
        if is_owners_matter:
            permissions.append(Permission.CLAIMS_DECIDE_GRAVE)
        if not any(one in actor.access.permissions for one in permissions):
            raise Forbidden

    def pay(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.CLAIMS_PAY)

    def _require_everywhere(self, actor: Actor, permission: Permission) -> None:
        if not actor.scope_for(permission).everything:
            raise Forbidden
