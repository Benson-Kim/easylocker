from app.features.note.domain import Note
from app.shared.errors import NotFound
from app.shared.request_context import Actor


class NotePolicy:
    """A note belongs to one organisation. Outsiders are told it does not exist."""

    def ensure_may_access(self, actor: Actor, note: Note | None) -> Note:
        if note is None or note.organisation_id != actor.organisation_id:
            raise NotFound("Note not found.")
        return note
