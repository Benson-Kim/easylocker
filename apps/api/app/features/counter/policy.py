from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor
from app.shared.scope import Scope


class CounterPolicy:
    """Whoever runs the place. Reading the directory of places is not enough: a list has names."""

    def serve(self, actor: Actor) -> Scope:
        return actor.scope_for(Permission.LOCATIONS_OPERATE)

    def read_reports(self, actor: Actor) -> None:
        if not actor.scope_for(Permission.CUSTODY_EXCEPTIONS_READ).everything:
            raise Forbidden
