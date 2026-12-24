from app.shared.errors import Forbidden
from app.shared.request_context import Actor, ActorKind
from app.shared.scope import Scope


class NotePolicy:
    """People work on their own organisation's notes, and the system on any. Notes outside the
    scope are reported as missing."""

    def scope(self, actor: Actor) -> Scope:
        if actor.kind is ActorKind.SYSTEM and actor.organisation_id is None:
            return Scope.all_organisations()
        if actor.kind in {ActorKind.PERSON, ActorKind.SYSTEM} and actor.organisation_id:
            return Scope.organisation(actor.organisation_id)
        raise Forbidden
