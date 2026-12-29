from app.shared.access import Permission
from app.shared.errors import Forbidden
from app.shared.request_context import Actor


class MessagePolicy:
    """Only the platform's own staff see what was sent. Recipients prove that a parcel is theirs
    and see times and kinds."""

    def read(self, actor: Actor) -> None:
        if not actor.scope_for(Permission.MESSAGES_READ).everything:
            raise Forbidden
