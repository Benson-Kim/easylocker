from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class ParcelPolicy:
    """Who may do what to parcels and saved recipients. Records outside the returned scope are
    reported as missing, never as forbidden."""

    def read_parcels(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.PARCELS_READ)

    def book(self, actor: Actor) -> Scope:
        return self._own_organisation(actor, Permission.PARCELS_BOOK)

    def cancel(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.PARCELS_CANCEL)

    def request_return(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.PARCELS_RETURN)

    def read_recipients(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.RECIPIENTS_READ)

    def manage_recipients(self, actor: Actor) -> Scope:
        return self._own_organisation(actor, Permission.RECIPIENTS_MANAGE)

    def may_cancel(self, actor: Actor) -> bool:
        return Permission.PARCELS_CANCEL in actor.access.permissions

    def may_request_return(self, actor: Actor) -> bool:
        return Permission.PARCELS_RETURN in actor.access.permissions

    def _own_organisation(self, actor: Actor, permission: Permission) -> Scope:
        """For making new records, which must belong to one seller."""
        scope = actor.scope_for(permission)
        if scope.organisation_id is None:
            raise Forbidden("Choose the seller you are working for first.")
        return scope
