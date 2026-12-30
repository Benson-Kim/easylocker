from uuid import UUID

from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class LocationPolicy:
    """Hosts reach their own locations and operations reach all of them. A location outside the
    returned scope is reported as missing."""

    def read(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.LOCATIONS_READ)

    def manage(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.LOCATIONS_MANAGE)

    def operate(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.LOCATIONS_OPERATE)

    def activate(self, actor: Actor) -> Scope:
        """Apart from operate, so that a host's staff cannot reopen a location that operations
        closed."""
        return actor.scope_for(Permission.LOCATIONS_ACTIVATE)

    def maintain(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.LOCATIONS_MAINTAIN)

    def manage_terms(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.POINT_TERMS_MANAGE)

    def host_for(self, actor: Actor, requested: UUID | None) -> UUID:
        """The organisation a new location belongs to. Only staff whose permission reaches every
        organisation may name another one."""
        host = requested or actor.organisation_id
        if host is None or not self.manage(actor).covers(host):
            raise Forbidden("You cannot register a location for that organisation.")
        return host
