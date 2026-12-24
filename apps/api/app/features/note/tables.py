from uuid import UUID

from sqlalchemy import Index, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.features.note.domain import STATUSES
from app.shared.database import Base, Identified, Updated, one_of
from app.shared.versioning import Versioned


class NoteRow(Identified, Versioned, Updated, Base):
    __tablename__ = "note"
    __table_args__ = (
        one_of("status", *STATUSES, name="status"),
        Index(None, "organisation_id", "created_at", "id"),
    )

    organisation_id: Mapped[UUID]
    title: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
