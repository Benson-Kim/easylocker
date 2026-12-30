from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor


class SettingsPolicy:
    """Settings steer the whole platform, so only an actor whose permission reaches every
    organisation may see or change them."""

    def read(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.SETTINGS_READ)

    def manage(self, actor: Actor) -> None:
        self._require_everywhere(actor, Permission.SETTINGS_MANAGE)

    def _require_everywhere(self, actor: Actor, permission: Permission) -> None:
        if not actor.scope_for(permission).everything:
            raise Forbidden
