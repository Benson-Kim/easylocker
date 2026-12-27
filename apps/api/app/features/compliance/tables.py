from datetime import date, datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.features.compliance.domain.kinds import (
    CheckedHow,
    LicenceClass,
    PaperKind,
    SubjectKind,
    VehicleKind,
)
from app.features.compliance.domain.paper import PaperStatus
from app.shared.database import Base, Identified, Updated, one_of
from app.shared.tenancy import Guarded
from app.shared.versioning import Versioned


class PaperRow(Identified, Versioned, Guarded, Updated, Base):
    """The platform's own staff keep these. holder_name and number are personal for a rider, so
    they stay here: out of lists in full, out of logs and out of the audit trail."""

    __tablename__ = "compliance_paper"
    __table_args__ = (
        one_of("subject_kind", *(kind.value for kind in SubjectKind), name="subject_kind"),
        one_of("kind", *(kind.value for kind in PaperKind), name="kind"),
        one_of("status", *(status.value for status in PaperStatus), name="status"),
        one_of("checked_how", *(how.value for how in CheckedHow), name="checked_how"),
        one_of("vehicle_kind", *(kind.value for kind in VehicleKind), name="vehicle_kind"),
        CheckConstraint("valid_to >= valid_from", name="dates"),
        CheckConstraint(
            "num_nonnulls(checked_by, checked_at, checked_how, last_confirmed_at) IN (0, 4)"
            " AND (status NOT IN ('checked', 'withdrawn') OR checked_by IS NOT NULL)",
            name="checked",
        ),
        CheckConstraint(
            "checked_by <> added_by AND checked_by <> subject_id AND added_by <> subject_id",
            name="somebody_else",
        ),
        CheckConstraint(
            "num_nonnulls(ended_by, ended_at, end_reason)"
            " = CASE WHEN status IN ('refused', 'withdrawn') THEN 3 ELSE 0 END",
            name="ended",
        ),
        CheckConstraint(
            "(kind = 'riding_licence') = (cardinality(licence_classes) > 0)"
            f" AND licence_classes <@ ARRAY[{', '.join(repr(one.value) for one in LicenceClass)}]",
            name="classes",
        ),
        CheckConstraint(
            "(kind = 'motor_insurance') = (vehicle_kind IS NOT NULL)"
            " AND (vehicle_kind IS NULL) = (vehicle_registration IS NULL)"
            " AND (vehicle_kind IS NULL) = (covers_delivery IS NULL)",
            name="vehicle",
        ),
        Index(
            "ix_compliance_paper_in_force",
            "kind",
            "subject_id",
            "valid_to",
            postgresql_where=text("status = 'checked'"),
        ),
        Index("ix_compliance_paper_number", "kind", "number_key"),
        Index(None, "status", "valid_to", "id"),
        Index(None, "subject_id"),
    )

    subject_kind: Mapped[str] = mapped_column(Text)
    subject_id: Mapped[UUID]
    kind: Mapped[str] = mapped_column(Text)
    number: Mapped[str] = mapped_column(Text)
    number_key: Mapped[str] = mapped_column(Text)
    issuer: Mapped[str] = mapped_column(Text)
    holder_name: Mapped[str] = mapped_column(Text)
    valid_from: Mapped[date]
    valid_to: Mapped[date]
    file_reference: Mapped[str] = mapped_column(Text)
    licence_classes: Mapped[list[str]] = mapped_column(ARRAY(Text))
    vehicle_kind: Mapped[str | None] = mapped_column(Text)
    vehicle_registration: Mapped[str | None] = mapped_column(Text)
    covers_delivery: Mapped[bool | None]
    status: Mapped[str] = mapped_column(Text)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    added_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    checked_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    checked_at: Mapped[datetime | None]
    checked_how: Mapped[str | None] = mapped_column(Text)
    last_confirmed_at: Mapped[datetime | None]
    ended_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    ended_at: Mapped[datetime | None]
    end_reason: Mapped[str | None] = mapped_column(Text)
