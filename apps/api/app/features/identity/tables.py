from collections import defaultdict
from collections.abc import Collection, Mapping
from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    Text,
    UniqueConstraint,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import Session as Database

from app.features.identity.domain.document import DocumentKind, ReviewStatus
from app.features.identity.domain.login_code import MAX_ATTEMPTS
from app.features.identity.domain.membership import MemberStatus
from app.features.identity.domain.organisation import Decision, LegalType, OrganisationStatus
from app.features.identity.domain.roles import OrganisationKind, Role
from app.features.identity.domain.session import Method
from app.features.identity.domain.staff_notice import StaffNoticeKind
from app.features.identity.domain.staff_request import StaffRequestStatus
from app.features.identity.domain.user import UserStatus
from app.shared.database import APPEND_ONLY, REFERENCE, Base, Created, Identified, Updated, one_of
from app.shared.tenancy import Guarded, OrganisationOwned, within
from app.shared.versioning import Versioned

UNCONSUMED = text("consumed_at IS NULL")
THE_OPERATOR = text("kind = 'operator'")
TAX_ID_CHECKED = text("kyc_level > 0")


class UserRow(Identified, Versioned, Guarded, Updated, Base):
    __tablename__ = "user"
    __table_args__ = (
        UniqueConstraint("phone"),
        UniqueConstraint("email"),
        one_of("status", *(status.value for status in UserStatus), name="status"),
        CheckConstraint("phone IS NOT NULL OR email IS NOT NULL", name="reachable"),
        CheckConstraint(r"phone ~ '^\+[1-9][0-9]{7,14}$'", name="phone_e164"),
        CheckConstraint("email = lower(email)", name="email_lower_case"),
        CheckConstraint("failed_logins >= 0", name="failed_logins"),
        CheckConstraint("(status = 'locked') = (locked_until IS NOT NULL)", name="lock_ends"),
    )

    phone: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    password_hash: Mapped[str | None] = mapped_column(Text)
    full_name: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    failed_logins: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None]
    last_login_at: Mapped[datetime | None]


class EmergencyContactRow(Identified, Guarded, Updated, Base):
    """Whom to call when this person falls silent at work, and for nothing else. Both values are
    empty once the person took it back."""

    __tablename__ = "emergency_contact"
    __table_args__ = (
        UniqueConstraint("user_id"),
        CheckConstraint("(name IS NULL) = (phone IS NULL)", name="complete"),
        CheckConstraint(r"phone ~ '^\+[1-9][0-9]{7,14}$'", name="phone_e164"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    name: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(Text)


class RoleRow(Identified, Base):
    __tablename__ = "role"
    __table_args__ = (
        UniqueConstraint("key"),
        one_of("key", *(role.value for role in Role), name="key"),
        {"info": {REFERENCE: True}},
    )

    key: Mapped[str] = mapped_column(Text)


class RolePlacementRow(Base):
    """Which roles exist in which kind of organisation."""

    __tablename__ = "role_placement"
    __table_args__ = (
        one_of("organisation_kind", *(kind.value for kind in OrganisationKind), name="kind"),
        {"info": {REFERENCE: True}},
    )

    role_id: Mapped[UUID] = mapped_column(ForeignKey("role.id"), primary_key=True)
    organisation_kind: Mapped[str] = mapped_column(Text, primary_key=True)


class OrganisationRow(Identified, Versioned, Guarded, Updated, Base):
    __tablename__ = "organisation"
    __table_args__ = (
        UniqueConstraint("kind", "code"),
        UniqueConstraint("id", "kind"),
        Index(None, "tax_id_blind_index"),
        Index(
            "uq_organisation_checked_tax_id",
            "tax_id_blind_index",
            "kind",
            "legal_type",
            "country",
            unique=True,
            postgresql_where=TAX_ID_CHECKED,
        ),
        Index(None, "kind", "status", "created_at", "id"),
        Index("uq_organisation_operator", "kind", unique=True, postgresql_where=THE_OPERATOR),
        one_of("kind", *(kind.value for kind in OrganisationKind), name="kind"),
        one_of("legal_type", *(kind.value for kind in LegalType), name="legal_type"),
        one_of("status", *(status.value for status in OrganisationStatus), name="status"),
        CheckConstraint("country ~ '^[A-Z]{2}$'", name="country"),
        CheckConstraint("kyc_level >= 0", name="kyc_level"),
        CheckConstraint(
            "(tax_id_ciphertext IS NULL) = (tax_id_blind_index IS NULL)", name="tax_id_indexed"
        ),
    )

    kind: Mapped[str] = mapped_column(Text)
    code: Mapped[str] = mapped_column(Text)
    legal_type: Mapped[str] = mapped_column(Text)
    name: Mapped[str] = mapped_column(Text)
    tax_id_ciphertext: Mapped[bytes | None] = mapped_column(LargeBinary)
    tax_id_blind_index: Mapped[bytes | None] = mapped_column(LargeBinary)
    country: Mapped[str] = mapped_column(Text)
    phone: Mapped[str] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    address: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    kyc_level: Mapped[int]
    limits: Mapped[dict[str, Any]] = mapped_column(JSONB)
    registered_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))


class OrganisationDecisionRow(Identified, OrganisationOwned, Created, Base):
    """Why a seller was approved, rejected, suspended or reinstated. The reason is what a person
    typed, so it stays here and out of the audit trail."""

    __tablename__ = "organisation_decision"
    __table_args__ = (
        UniqueConstraint("organisation_id", "organisation_version"),
        one_of("decision", *(decision.value for decision in Decision), name="decision"),
        CheckConstraint("reason <> ''", name="reason"),
        {"info": {APPEND_ONLY: True}},
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    organisation_version: Mapped[int]
    decision: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text)
    decided_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))


class DocumentRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    __tablename__ = "document"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in DocumentKind), name="kind"),
        one_of("review_status", *(status.value for status in ReviewStatus), name="review_status"),
        CheckConstraint("(review_status = 'pending') = (reviewed_by IS NULL)", name="reviewed"),
        CheckConstraint("octet_length(content_sha256) = 32", name="content_sha256"),
        CheckConstraint("size_bytes > 0", name="size_bytes"),
        UniqueConstraint("object_key"),
        Index(None, "organisation_id", "created_at", "id"),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    kind: Mapped[str] = mapped_column(Text)
    object_key: Mapped[str] = mapped_column(Text)
    content_sha256: Mapped[bytes] = mapped_column(LargeBinary)
    mime: Mapped[str] = mapped_column(Text)
    size_bytes: Mapped[int]
    review_status: Mapped[str] = mapped_column(Text)
    reviewed_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    expires_on: Mapped[date | None]


class MemberRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """organisation_kind repeats the organisation's, so that the database itself refuses a role
    that does not belong there."""

    __tablename__ = "organisation_member"
    __table_args__ = (
        UniqueConstraint("organisation_id", "user_id", "role_id"),
        ForeignKeyConstraint(
            ["organisation_id", "organisation_kind"], ["organisation.id", "organisation.kind"]
        ),
        ForeignKeyConstraint(
            ["role_id", "organisation_kind"],
            ["role_placement.role_id", "role_placement.organisation_kind"],
        ),
        Index(None, "organisation_id", "created_at", "id"),
        Index(None, "user_id"),
        one_of("status", *(status.value for status in MemberStatus), name="status"),
        CheckConstraint(
            "(invited_name IS NULL) = (invited_phone IS NULL)"
            " AND (status <> 'invited' OR invited_name IS NOT NULL)"
            " AND (status <> 'active' OR invited_name IS NULL)",
            name="invitee_kept_until_accepted",
        ),
    )

    organisation_id: Mapped[UUID]
    organisation_kind: Mapped[str] = mapped_column(Text)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    role_id: Mapped[UUID]
    status: Mapped[str] = mapped_column(Text)
    invited_name: Mapped[str | None] = mapped_column(Text)
    invited_phone: Mapped[str | None] = mapped_column(Text)


class StaffRequestRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """How every staff role came about: who asked and who agreed, or that nobody did."""

    __tablename__ = "staff_request"
    __table_args__ = (
        one_of("status", *(status.value for status in StaffRequestStatus), name="status"),
        CheckConstraint("reason <> ''", name="reason"),
        CheckConstraint(
            "(full_name IS NULL) = (phone IS NULL)"
            " AND (phone IS NULL) = (member_version IS NOT NULL)"
            " AND (member_version IS NULL OR member_id IS NOT NULL)",
            name="about_one_person",
        ),
        CheckConstraint(
            "(status IN ('approved', 'declined')) = (decided_by IS NOT NULL)"
            " AND (decided_by IS NULL) = (decided_at IS NULL)",
            name="decided",
        ),
        CheckConstraint("status <> 'approved' OR decided_by <> requested_by", name="two_people"),
        CheckConstraint("(status = 'emergency') = (requested_by IS NULL)", name="asked"),
        CheckConstraint("status <> 'approved' OR member_id IS NOT NULL", name="given"),
        Index(
            "uq_staff_request_open",
            "organisation_id",
            text("coalesce(phone, member_id::text)"),
            unique=True,
            postgresql_where=text("status = 'open'"),
        ),
        Index(None, "organisation_id", "created_at", "id"),
        Index(None, "member_id"),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    full_name: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(Text)
    member_id: Mapped[UUID | None] = mapped_column(ForeignKey("organisation_member.id"))
    member_version: Mapped[int | None]
    role: Mapped[str] = mapped_column(ForeignKey("role.key"))
    reason: Mapped[str] = mapped_column(Text)
    requested_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    status: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime]
    decided_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    decided_at: Mapped[datetime | None]


class StaffNoticeRow(Identified, Versioned, Guarded, Updated, Base):
    __tablename__ = "staff_notice"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in StaffNoticeKind), name="kind"),
        CheckConstraint("(seen_by IS NULL) = (seen_at IS NULL)", name="seen"),
        CheckConstraint("seen_by <> person_id", name="somebody_else"),
        Index(None, "created_at", "id"),
        Index(
            "ix_staff_notice_waiting",
            "created_at",
            "id",
            postgresql_where=text("seen_at IS NULL"),
        ),
    )

    kind: Mapped[str] = mapped_column(Text)
    person_id: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    request_id: Mapped[UUID | None] = mapped_column(ForeignKey("staff_request.id"))
    seen_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    seen_at: Mapped[datetime | None]


class SessionRow(Identified, Guarded, Updated, Base):
    __tablename__ = "session"
    __table_args__ = (
        UniqueConstraint("token_hash"),
        Index(None, "user_id"),
        Index(None, "expires_at"),
        one_of("method", *(method.value for method in Method), name="method"),
        CheckConstraint("octet_length(token_hash) = 32", name="token_hash_length"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    organisation_id: Mapped[UUID | None] = mapped_column(ForeignKey("organisation.id"))
    token_hash: Mapped[bytes] = mapped_column(LargeBinary)
    method: Mapped[str] = mapped_column(Text)
    created_ip: Mapped[str | None] = mapped_column(INET)
    expires_at: Mapped[datetime]
    first_used_at: Mapped[datetime | None]
    last_used_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]


class LoginCodeRow(Identified, Guarded, Updated, Base):
    __tablename__ = "login_code"
    __table_args__ = (
        Index("uq_login_code_live", "user_id", unique=True, postgresql_where=UNCONSUMED),
        Index(None, "user_id", "created_at"),
        CheckConstraint("octet_length(code_hmac) = 32", name="code_hmac_length"),
        CheckConstraint(f"attempts BETWEEN 0 AND {MAX_ATTEMPTS}", name="attempts"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    code_hmac: Mapped[bytes] = mapped_column(LargeBinary)
    expires_at: Mapped[datetime]
    attempts: Mapped[int]
    consumed_at: Mapped[datetime | None]


def took_part(
    database: Database, requests: Collection[UUID | None]
) -> Mapping[UUID | None, frozenset[UUID]]:
    """For each request: who asked for the role, who agreed, and who got it."""
    request, member = StaffRequestRow, MemberRow
    wanted = request.id.in_([one for one in requests if one is not None])
    statement = (
        select(request.id, request.requested_by, request.decided_by, member.user_id)
        .outerjoin(member, member.id == request.member_id)
        .execution_options(populate_existing=True)
    )
    found: dict[UUID | None, frozenset[UUID]] = defaultdict(frozenset)
    for request_id, *people in database.execute(
        within(within(statement, request, wanted), member, wanted)
    ):
        found[request_id] = frozenset(one for one in people if one is not None)
    return found
