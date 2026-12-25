from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.features.approvals.domain import ApprovalKind, ApprovalStatus
from app.shared.database import Base, Identified, Updated, one_of
from app.shared.tenancy import Guarded
from app.shared.versioning import Versioned


class ApprovalRow(Identified, Versioned, Guarded, Updated, Base):
    """The platform's own staff decide, so no organisation owns it. The reason is what a person
    typed, so it stays here and out of the audit trail."""

    __tablename__ = "approval"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in ApprovalKind), name="kind"),
        one_of("status", *(status.value for status in ApprovalStatus), name="status"),
        CheckConstraint("reason <> ''", name="reason"),
        CheckConstraint(
            "(status IN ('approved', 'declined', 'used')) = (decided_by IS NOT NULL)"
            " AND (decided_by IS NULL) = (decided_at IS NULL)"
            " AND (status = 'used') = (used_at IS NOT NULL)",
            name="decided",
        ),
        CheckConstraint(
            "status NOT IN ('approved', 'used') OR decided_by <> requested_by", name="two_people"
        ),
        Index(
            "uq_approval_open",
            "kind",
            "subject_id",
            unique=True,
            postgresql_where=text("status = 'open'"),
        ),
        Index(None, "kind", "created_at", "id"),
    )

    kind: Mapped[str] = mapped_column(Text)
    subject_id: Mapped[UUID]
    reason: Mapped[str] = mapped_column(Text)
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    status: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime]
    decided_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime | None]
    used_at: Mapped[datetime | None]
