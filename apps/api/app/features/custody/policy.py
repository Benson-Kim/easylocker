from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor


class CustodyPolicy:
    """Exceptions and device logs cross organisations, so only the platform's own staff handle
    them."""

    def read_exceptions(self, actor: Actor) -> None:
        self._require(actor, Permission.CUSTODY_EXCEPTIONS_READ)

    def resolve_exceptions(self, actor: Actor) -> None:
        self._require(actor, Permission.CUSTODY_EXCEPTIONS_RESOLVE)

    def review_device_events(self, actor: Actor) -> None:
        self._require(actor, Permission.DEVICE_EVENTS_REVIEW)

    @staticmethod
    def _require(actor: Actor, permission: Permission) -> None:
        if not actor.scope_for(permission).everything:
            raise Forbidden
