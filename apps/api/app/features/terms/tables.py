from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Select,
    Text,
    UniqueConstraint,
    and_,
    select,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.features.terms.domain.terms import Language, TermsStatus
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.tenancy import Guarded, OrganisationOwned, within
from app.shared.versioning import Versioned


class TermsRow(Identified, Versioned, Guarded, Updated, Base):
    __tablename__ = "terms"
    __table_args__ = (
        one_of("status", *(status.value for status in TermsStatus), name="status"),
        CheckConstraint("published_by <> written_by", name="two_people"),
        CheckConstraint(
            "num_nonnulls(number, starts_at, published_by, published_at) IN (0, 4)"
            " AND (status <> 'published' OR number IS NOT NULL)"
            " AND (status <> 'draft' OR number IS NULL)",
            name="published",
        ),
        CheckConstraint(
            "num_nonnulls(withdrawn_by, withdrawn_at)"
            " = CASE WHEN status = 'withdrawn' THEN 2 ELSE 0 END",
            name="withdrawn",
        ),
        UniqueConstraint("number"),
        Index("uq_terms_draft", "status", unique=True, postgresql_where=text("status = 'draft'")),
        Index("ix_terms_in_force", "starts_at", postgresql_where=text("status = 'published'")),
        Index(None, "created_at", "id"),
    )

    text_en: Mapped[str] = mapped_column(Text)
    text_sw: Mapped[str] = mapped_column(Text)
    what_changed: Mapped[str] = mapped_column(Text)
    approved_reference: Mapped[str] = mapped_column(Text)
    wanted_start: Mapped[datetime | None]
    written_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    status: Mapped[str] = mapped_column(Text)
    number: Mapped[int | None]
    starts_at: Mapped[datetime | None]
    published_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    published_at: Mapped[datetime | None]
    withdrawn_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    withdrawn_at: Mapped[datetime | None]


class TermsAcceptanceRow(Identified, OrganisationOwned, Created, Base):
    """digest is that of the text in the language that was shown."""

    __tablename__ = "terms_acceptance"
    __table_args__ = (
        one_of("language", *(language.value for language in Language), name="language"),
        CheckConstraint("digest ~ '^[0-9a-f]{64}$'", name="digest"),
        UniqueConstraint("organisation_id", "terms_id"),
        Index(None, "organisation_id", "created_at", "id"),
        {"info": {APPEND_ONLY: True}},
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    terms_id: Mapped[UUID] = mapped_column(ForeignKey("terms.id"))
    accepted_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    language: Mapped[str] = mapped_column(Text)
    digest: Mapped[str] = mapped_column(Text)


def terms_in_force(now: datetime) -> Select[tuple[TermsRow]]:
    """Those that started last. They stay in force until others start."""
    started = and_(TermsRow.status == TermsStatus.PUBLISHED.value, TermsRow.starts_at <= now)
    newest = select(TermsRow).order_by(TermsRow.starts_at.desc(), TermsRow.number.desc()).limit(1)
    return within(newest, TermsRow, started)


def terms_coming(now: datetime) -> Select[tuple[TermsRow]]:
    waits = and_(TermsRow.status == TermsStatus.PUBLISHED.value, TermsRow.starts_at > now)
    return within(select(TermsRow).order_by(TermsRow.starts_at).limit(1), TermsRow, waits)
