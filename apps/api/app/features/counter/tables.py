from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.features.counter.domain import CounterReport, Said, Shelf, spoken
from app.shared.database import APPEND_ONLY, Base, Created, Identified, one_of
from app.shared.tenancy import Guarded


class ShelfRow(Guarded, Base):
    __tablename__ = "shelf"
    __table_args__ = (
        CheckConstraint("name <> '' AND length(name) <= 24", name="name"),
        Index(None, "location_id"),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"), primary_key=True)
    location_id: Mapped[UUID] = mapped_column(ForeignKey("location.id"))
    stay_id: Mapped[UUID] = mapped_column(ForeignKey("custody_event.id"))
    name: Mapped[str | None] = mapped_column(Text)
    put_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    put_at: Mapped[datetime]


class CounterReportRow(Identified, Created, Guarded, Base):
    """words is what a person typed, so it stays here and out of the audit trail."""

    __tablename__ = "counter_report"
    __table_args__ = (
        one_of("what", *(said.value for said in Said), name="what"),
        CheckConstraint("words <> ''", name="words"),
        Index(None, "number"),
        Index(None, "exception_id"),
        Index(None, "parcel_id"),
        Index(None, "created_at", "id"),
        {"info": {APPEND_ONLY: True}},
    )

    number: Mapped[str] = mapped_column(Text)
    exception_id: Mapped[UUID] = mapped_column(ForeignKey("custody_exception.id"))
    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    location_id: Mapped[UUID] = mapped_column(ForeignKey("location.id"))
    what: Mapped[str] = mapped_column(Text)
    words: Mapped[str | None] = mapped_column(Text)
    said_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))


def to_shelf(row: ShelfRow) -> Shelf | None:
    if row.name is None:
        return None
    return Shelf(row.parcel_id, row.location_id, row.stay_id, row.name, row.put_by, row.put_at)


def to_report(row: CounterReportRow) -> CounterReport:
    return CounterReport(
        id=row.id,
        number=spoken(row.number),
        exception_id=row.exception_id,
        parcel_id=row.parcel_id,
        location_id=row.location_id,
        what=Said(row.what),
        words=row.words,
        said_by=row.said_by,
        created_at=row.created_at,
    )
