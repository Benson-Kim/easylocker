from app.shared.access import Permission
from app.shared.request_context import Actor
from app.shared.scope import Scope


class AccessGrantPolicy:
    """Who may act on codes. Nobody may read one. A grant outside the returned scope is reported
    as missing, never as forbidden."""

    def manage(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.ACCESS_GRANTS_MANAGE)

    def resend_own(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.ACCESS_GRANTS_RESEND_OWN)
