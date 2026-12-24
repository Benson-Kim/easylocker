from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, LargeBinary, MetaData, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.shared.database import NAMING_CONVENTION, Created, Identified, Updated, one_of
from app.shared.versioning import VersionedRecord
from devdb.sample.domain import STATUSES


class SampleBase(DeclarativeBase):
    """Separate from the application's metadata, so migrations never see these tables."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map = {datetime: DateTime(timezone=True)}  # noqa: RUF012


class NoteRow(Identified, VersionedRecord, Updated, SampleBase):
    __tablename__ = "note"
    __table_args__ = (
        one_of("status", *STATUSES, name="status"),
        Index(None, "organisation_id", "created_at", "id"),
    )

    organisation_id: Mapped[UUID]
    title: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    seal: Mapped[bytes | None] = mapped_column(LargeBinary)
    wrong_guesses: Mapped[int]


class NoteReadingRow(Identified, Created, SampleBase):
    __tablename__ = "note_reading"
    __table_args__ = (UniqueConstraint("device_id", "sequence"),)

    device_id: Mapped[UUID]
    sequence: Mapped[int]
    text: Mapped[str] = mapped_column(Text)


class NoteSuggestionRow(Identified, Created, SampleBase):
    __tablename__ = "note_suggestion"

    text: Mapped[str] = mapped_column(Text)


class NoteFeedRow(Identified, Created, SampleBase):
    """What a consumer has handled. The message id makes a repeated delivery harmless."""

    __tablename__ = "note_feed"
    __table_args__ = (UniqueConstraint("message_id"),)

    message_id: Mapped[UUID]
    note_id: Mapped[UUID]
    topic: Mapped[str] = mapped_column(Text)
    version: Mapped[int]
