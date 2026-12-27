from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.features.messages.domain.failure import Failure, Unsent
from app.features.messages.domain.kinds import CAN_BE_STOPPED, CODES, Kind, Language
from app.features.messages.domain.message import AttemptStatus, MessageStatus
from app.shared.database import Base, Created, Identified, Updated, one_of
from app.shared.tenancy import Guarded
from app.shared.versioning import Versioned

_WITH_A_CODE = ", ".join(f"'{kind.value}'" for kind in Kind if kind in CODES)
_OPTIONAL = ", ".join(f"'{kind.value}'" for kind in Kind if kind in CAN_BE_STOPPED)


class MessageRow(Identified, Versioned, Guarded, Updated, Base):
    """One message to one person. It never holds their number, and never a code."""

    __tablename__ = "message"
    __table_args__ = (
        UniqueConstraint("key"),
        one_of("kind", *(kind.value for kind in Kind), name="kind"),
        one_of("language", *(language.value for language in Language), name="language"),
        one_of("status", *(status.value for status in MessageStatus), name="status"),
        one_of("unsent", *(reason.value for reason in Unsent), name="unsent"),
        CheckConstraint(f"kind NOT IN ({_WITH_A_CODE}) OR text IS NULL", name="no_code_is_kept"),
        CheckConstraint("(status = 'delivered') = (delivered_at IS NOT NULL)", name="delivered"),
        Index(None, "parcel_id", "created_at", "id"),
        Index("ix_message_also_about", "also_about", postgresql_using="gin"),
        Index(None, "status", "created_at", "id"),
        Index(None, "created_at", "id"),
        Index(None, "grant_id", postgresql_where=text("grant_id IS NOT NULL")),
        Index(None, "stuck_since", postgresql_where=text("stuck_since IS NOT NULL")),
    )

    key: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    parcel_id: Mapped[UUID | None] = mapped_column(ForeignKey("parcel.id"))
    also_about: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    seller_id: Mapped[UUID | None] = mapped_column(ForeignKey("organisation.id"))
    person_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    grant_id: Mapped[UUID | None]
    language: Mapped[str] = mapped_column(Text)
    template_version: Mapped[int | None]
    fields: Mapped[dict[str, Any]] = mapped_column(JSONB)
    text: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    unsent: Mapped[str | None] = mapped_column(Text)
    not_before: Mapped[datetime]
    stuck_since: Mapped[datetime | None]
    delivered_at: Mapped[datetime | None]


class MessageAttemptRow(Identified, Guarded, Base):
    """One try with one provider. `reference` is the provider's own name for it, or the one we
    gave."""

    __tablename__ = "message_attempt"
    __table_args__ = (
        UniqueConstraint("message_id", "number"),
        UniqueConstraint("provider", "reference"),
        one_of("status", *(status.value for status in AttemptStatus), name="status"),
        one_of("because", *(failure.value for failure in Failure), name="because"),
        CheckConstraint("number_ends_in ~ '^[0-9]{2}$'", name="number_ends_in"),
        Index(None, "provider", "started_at"),
    )

    message_id: Mapped[UUID] = mapped_column(ForeignKey("message.id"))
    number: Mapped[int]
    provider: Mapped[str] = mapped_column(Text)
    reference: Mapped[str | None] = mapped_column(Text)
    number_ends_in: Mapped[str | None] = mapped_column(Text)
    parts: Mapped[int | None]
    status: Mapped[str] = mapped_column(Text)
    because: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime]
    answered_at: Mapped[datetime | None]
    reported_at: Mapped[datetime | None]


class EarlyReportRow(Identified, Created, Base):
    """A report about a message that we do not know yet. It waits for the provider's answer, which
    it overtook, and is removed after some days."""

    __tablename__ = "message_early_report"
    __table_args__ = (
        UniqueConstraint("provider", "reference"),
        one_of("because", *(failure.value for failure in Failure), name="because"),
        Index(None, "created_at"),
    )

    provider: Mapped[str] = mapped_column(Text)
    reference: Mapped[str] = mapped_column(Text)
    because: Mapped[str | None] = mapped_column(Text)


class MessageRouteRow(Identified, Updated, Base):
    __tablename__ = "message_route"
    __table_args__ = (
        UniqueConstraint("provider"),
        one_of("because", *(failure.value for failure in Failure), name="because"),
    )

    provider: Mapped[str] = mapped_column(Text)
    faults: Mapped[int]
    rests_until: Mapped[datetime | None]
    distrusted_until: Mapped[datetime | None]
    because: Mapped[str | None] = mapped_column(Text)


class MessageOutageRow(Identified, Created, Base):
    """Nothing got out between the two times. At most one goes on."""

    __tablename__ = "message_outage"
    __table_args__ = (
        Index(
            "uq_message_outage_going_on",
            text("(ended_at IS NULL)"),
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
        Index(None, "created_at"),
    )

    began_at: Mapped[datetime]
    ended_at: Mapped[datetime | None]


class MessagePreferenceRow(Identified, Guarded, Updated, Base):
    """What somebody without an account chose for their number."""

    __tablename__ = "message_preference"
    __table_args__ = (
        UniqueConstraint("phone"),
        one_of("language", *(language.value for language in Language), name="language"),
        CheckConstraint(f"stopped <@ ARRAY[{_OPTIONAL}]", name="stopped"),
    )

    phone: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(Text)
    stopped: Mapped[list[str]] = mapped_column(ARRAY(Text))
