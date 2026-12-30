from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor


class CompliancePolicy:
    """Only the platform's own staff see or keep papers. They are about people as well."""

    def read(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.COMPLIANCE_READ)

    def keep(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.COMPLIANCE_MANAGE)

    def _require_everywhere(self, actor: Actor, permission: Permission) -> None:
        if not actor.scope_for(permission).everything:
            raise Forbidden
