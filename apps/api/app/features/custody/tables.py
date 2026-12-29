from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Index,
    LargeBinary,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.features.custody.domain.correction import Correction
from app.features.custody.domain.exception import (
    CustodyException,
    ExceptionKind,
    ExceptionStatus,
    Ruling,
)
from app.features.custody.domain.log import Entry, StoredEvent
from app.features.custody.domain.note import NoteKind
from app.features.custody.domain.objection import Answer
from app.features.custody.domain.our_word import DeliveredByOurWord, Said
from app.features.custody.domain.outcome import AppliedState, EventOutcome
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.tenancy import Guarded
from app.shared.versioning import Versioned
from easylocker_rules import Holder

HOLDERS = ("SELLER", "RIDER", "LOCATION", "COMPARTMENT", "RECIPIENT", "OPERATOR")
CHAIN_KINDS = (
    "COLLECT",
    "TRANSFER",
    "DEPOSIT",
    "HANDOVER",
    "PUT_BACK",
    "RETURN",
    "RETURN_HANDOVER",
    "TAKE_CUSTODY",
    "MANUAL",
    "CORRECTIVE",
)
STANDINGS = ("REGISTERED", "ACTIVE", "SUSPENDED", "REVOKED")
READ_FIELDS = "kind, prev_hash, signature"


class DeviceEventRow(Identified, Guarded, Base):
    """raw is the entry as it was sent, and what everything is judged from. The columns beside it
    are for reading. They are empty when the entry is not an event, or holds what they cannot."""

    __tablename__ = "device_event"
    __table_args__ = (
        UniqueConstraint("device_id", "sequence"),
        UniqueConstraint("receipt_order"),
        CheckConstraint("sequence >= 1", name="sequence"),
        CheckConstraint(f"num_nonnulls({READ_FIELDS}) IN (0, 3)", name="read"),
        CheckConstraint("octet_length(event_hash) = 32", name="event_hash"),
        one_of("status_at_receipt", *STANDINGS, name="status_at_receipt"),
        Index(None, "device_id", "event_hash"),
        Index(None, "received_at"),
        {"info": {APPEND_ONLY: True}},
    )

    device_id: Mapped[UUID] = mapped_column(ForeignKey("device.id"))
    sequence: Mapped[int] = mapped_column(BigInteger)
    receipt_order: Mapped[int] = mapped_column(BigInteger, Identity(always=True))
    kind: Mapped[str | None] = mapped_column(Text)
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    prev_hash: Mapped[bytes | None] = mapped_column(LargeBinary)
    signature: Mapped[bytes | None] = mapped_column(LargeBinary)
    occurred_at: Mapped[datetime | None]
    raw: Mapped[bytes] = mapped_column(LargeBinary)
    event_hash: Mapped[bytes] = mapped_column(LargeBinary)
    status_at_receipt: Mapped[str] = mapped_column(Text)
    revoked_at_sequence: Mapped[int | None] = mapped_column(BigInteger)
    received_at: Mapped[datetime]


class DeviceEventOutcomeRow(Guarded, Base):
    __tablename__ = "device_event_outcome"
    __table_args__ = (
        one_of("applied_state", *(state.value for state in AppliedState), name="applied_state"),
        CheckConstraint("applied_at IS NULL OR applied_state = 'applied'", name="applied"),
        CheckConstraint(
            "NOT awaiting_confirmation OR (applied_state = 'applied' AND confirmed_at IS NULL)",
            name="awaiting",
        ),
        CheckConstraint(
            "parcel_id IS NOT NULL OR (handover_id IS NULL AND applied_state <> 'pending')",
            name="names_parcel",
        ),
        Index(
            "ix_device_event_outcome_pending",
            "parcel_id",
            postgresql_where=text("applied_state = 'pending'"),
        ),
        Index(
            "ix_device_event_outcome_pending_since",
            "received_at",
            postgresql_where=text("applied_state = 'pending'"),
        ),
        Index(
            "ix_device_event_outcome_unconfirmed",
            "applied_at",
            postgresql_where=text("awaiting_confirmation"),
        ),
    )

    device_event_id: Mapped[UUID] = mapped_column(ForeignKey("device_event.id"), primary_key=True)
    applied_state: Mapped[str] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    flags: Mapped[list[str]] = mapped_column(ARRAY(Text))
    own_flags: Mapped[list[str]] = mapped_column(ARRAY(Text))
    movement: Mapped[str | None] = mapped_column(Text)
    reported_by: Mapped[str | None] = mapped_column(Text)
    parcel_id: Mapped[UUID | None]
    handover_id: Mapped[UUID | None]
    previous_effective_at: Mapped[datetime | None]
    effective_at: Mapped[datetime | None]
    received_at: Mapped[datetime]
    judged_at: Mapped[datetime | None]
    applied_at: Mapped[datetime | None]
    awaiting_confirmation: Mapped[bool]
    confirmed_at: Mapped[datetime | None]


class StrayEventRow(Identified, Guarded, Base):
    """An entry that could not take a number: its number was taken, given up or unreadable."""

    __tablename__ = "stray_event"
    __table_args__ = (
        UniqueConstraint("device_id", "raw_hash"),
        {"info": {APPEND_ONLY: True}},
    )

    device_id: Mapped[UUID] = mapped_column(ForeignKey("device.id"))
    sequence: Mapped[int | None] = mapped_column(BigInteger)
    raw: Mapped[bytes] = mapped_column(LargeBinary)
    raw_hash: Mapped[bytes] = mapped_column(LargeBinary)
    reason: Mapped[str] = mapped_column(Text)
    received_at: Mapped[datetime]


class DeviceGapRow(Identified, Created, Guarded, Base):
    __tablename__ = "device_gap"
    __table_args__ = (
        UniqueConstraint("device_id", "first_missing"),
        CheckConstraint("1 <= first_missing AND first_missing <= last_missing", name="numbers"),
        {"info": {APPEND_ONLY: True}},
    )

    device_id: Mapped[UUID] = mapped_column(ForeignKey("device.id"))
    first_missing: Mapped[int] = mapped_column(BigInteger)
    last_missing: Mapped[int] = mapped_column(BigInteger)
    reason: Mapped[str] = mapped_column(Text)
    decided_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))


class CustodyEventRow(Identified, Created, Guarded, Base):
    """chain_order says which came first on the server. Times never do."""

    __tablename__ = "custody_event"
    __table_args__ = (
        UniqueConstraint("device_event_id"),
        UniqueConstraint("chain_order"),
        one_of("kind", *CHAIN_KINDS, name="kind"),
        one_of("from_kind", *HOLDERS, name="from_kind"),
        one_of("to_kind", *HOLDERS, name="to_kind"),
        CheckConstraint(
            "(kind = 'CORRECTIVE') = (resolver_user_id IS NOT NULL)"
            " AND (kind = 'CORRECTIVE') = (device_event_id IS NULL)"
            " AND (kind = 'CORRECTIVE') = (cardinality(corrects) > 0)",
            name="corrective",
        ),
        CheckConstraint("num_nonnulls(lat_e7, lon_e7, accuracy_m) IN (0, 3)", name="position"),
        Index(None, "parcel_id", "chain_order"),
        Index(None, "handover_id"),
        {"info": {APPEND_ONLY: True}},
    )

    chain_order: Mapped[int] = mapped_column(BigInteger, Identity(always=True))
    device_event_id: Mapped[UUID | None] = mapped_column(ForeignKey("device_event.id"))
    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    leg_id: Mapped[UUID | None]
    kind: Mapped[str] = mapped_column(Text)
    from_kind: Mapped[str] = mapped_column(Text)
    from_id: Mapped[UUID]
    to_kind: Mapped[str] = mapped_column(Text)
    to_id: Mapped[UUID]
    handover_id: Mapped[UUID]
    grant_id: Mapped[UUID | None]
    occurred_at: Mapped[datetime]
    stated_at: Mapped[datetime | None]
    lat_e7: Mapped[int | None]
    lon_e7: Mapped[int | None]
    accuracy_m: Mapped[int | None] = mapped_column(BigInteger)
    distance_m: Mapped[int | None] = mapped_column(BigInteger)
    manual: Mapped[bool]
    corrects: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    resolver_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    correction_id: Mapped[UUID | None] = mapped_column(ForeignKey("custody_correction.id"))


class CustodyCorrectionRow(Identified, Versioned, Guarded, Updated, Base):
    """What one person wrote down and a second one agrees to, before the chain gets it. Evidence is
    what they typed, so it stays here and out of the audit trail."""

    __tablename__ = "custody_correction"
    __table_args__ = (
        one_of("from_kind", *HOLDERS, name="from_kind"),
        one_of("to_kind", *HOLDERS, name="to_kind"),
        CheckConstraint("evidence <> ''", name="evidence"),
        CheckConstraint("to_kind <> 'RECIPIENT' OR recipient_agrees", name="recipient_agrees"),
        CheckConstraint("(applied_at IS NULL) = (applied_by IS NULL)", name="applied"),
        Index(None, "parcel_id"),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    from_kind: Mapped[str] = mapped_column(Text)
    from_id: Mapped[UUID]
    to_kind: Mapped[str] = mapped_column(Text)
    to_id: Mapped[UUID]
    happened_at: Mapped[datetime]
    evidence: Mapped[str] = mapped_column(Text)
    recipient_agrees: Mapped[bool]
    written_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    applied_at: Mapped[datetime | None]
    applied_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))


ONE_AT_A_TIME = (
    "status <> 'resolved' AND kind IN ('code_locked', 'standing_still', 'message_not_delivered',"
    " 'number_change_asked', 'number_change_objected')"
)
ABOUT_PEOPLE = (
    "status <> 'resolved' AND kind IN ('phone_on_hold', 'left_with_parcels', 'rider_silent')"
)
ALERTS = "kind IN ('sequence_gap', 'missing_events')"


class TaskNoteRow(Identified, Created, Guarded, Base):
    __tablename__ = "custody_exception_note"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in NoteKind), name="kind"),
        CheckConstraint(
            "text <> '' AND (to_person IS NOT NULL) = (kind = 'handed_over')", name="filled"
        ),
        Index(None, "exception_id", "created_at", "id"),
        {"info": {APPEND_ONLY: True}},
    )

    exception_id: Mapped[UUID] = mapped_column(ForeignKey("custody_exception.id"))
    kind: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    written_by: Mapped[UUID] = mapped_column(ForeignKey("user.id"))
    to_person: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))


class DeliveredByOurWordRow(Identified, Versioned, Guarded, Updated, Base):
    """A delivery that no device recorded, and until when the recipient can deny it."""

    __tablename__ = "delivery_by_our_word"
    __table_args__ = (
        one_of("giver_kind", *HOLDERS, name="giver_kind"),
        one_of("objected", *(said.value for said in Said), name="objected"),
        CheckConstraint(
            "(objected_at IS NULL) = (objected IS NULL)"
            " AND (undone_at IS NULL OR objected_at IS NOT NULL)"
            " AND object_until >= written_at",
            name="in_order",
        ),
        Index(None, "parcel_id", "written_at"),
        Index("uq_delivery_by_our_word_cause_id", "cause_id", unique=True),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    cause_id: Mapped[UUID]
    giver_kind: Mapped[str] = mapped_column(Text)
    giver_id: Mapped[UUID]
    people: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    written_at: Mapped[datetime]
    object_until: Mapped[datetime]
    objected_at: Mapped[datetime | None]
    objected: Mapped[str | None] = mapped_column(Text)
    undone_at: Mapped[datetime | None]


class CustodyExceptionRow(Identified, Versioned, Guarded, Updated, Base):
    __tablename__ = "custody_exception"
    __table_args__ = (
        one_of("kind", *(kind.value for kind in ExceptionKind), name="kind"),
        one_of("status", *(status.value for status in ExceptionStatus), name="status"),
        one_of("ruling", *(ruling.value for ruling in Ruling), name="ruling"),
        one_of("answer", *(answer.value for answer in Answer), name="answer"),
        CheckConstraint(
            "answer IS NULL OR (status = 'resolved' AND kind = 'unconfirmed')", name="answered"
        ),
        CheckConstraint(
            "num_nonnulls(ruling, resolution, resolved_at)"
            " = CASE status WHEN 'resolved' THEN 3 ELSE 0 END"
            " AND (resolved_by IS NOT NULL) = (coalesce(ruling, 'settled') <> 'settled')",
            name="resolved",
        ),
        Index(
            "uq_custody_exception_device_alert",
            "device_id",
            "kind",
            text("coalesce(first_missing, 0)"),
            unique=True,
            postgresql_where=text(ALERTS),
        ),
        Index(
            "uq_custody_exception_unconfirmed",
            "device_event_ids",
            unique=True,
            postgresql_where=text("kind = 'unconfirmed'"),
        ),
        Index(
            "uq_custody_exception_one_task",
            "parcel_id",
            "kind",
            unique=True,
            postgresql_where=text(ONE_AT_A_TIME),
        ),
        Index(
            "uq_custody_exception_person_task",
            "person_id",
            "kind",
            text("coalesce(device_id, person_id)"),
            unique=True,
            postgresql_where=text(ABOUT_PEOPLE),
        ),
        Index(None, "created_at", "id"),
        Index(None, "status", "created_at", "id"),
        Index(None, "reviewer_id", postgresql_where=text("status <> 'resolved'")),
        Index(None, "parcel_id"),
        Index(None, "device_id"),
    )

    kind: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    parcel_id: Mapped[UUID | None]
    device_id: Mapped[UUID | None] = mapped_column(ForeignKey("device.id"))
    device_event_ids: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    stray_event_id: Mapped[UUID | None] = mapped_column(ForeignKey("stray_event.id"))
    first_missing: Mapped[int | None] = mapped_column(BigInteger)
    last_missing: Mapped[int | None] = mapped_column(BigInteger)
    detail: Mapped[str | None] = mapped_column(Text)
    case_id: Mapped[UUID | None]
    reviewer_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    ruling: Mapped[str | None] = mapped_column(Text)
    resolution: Mapped[str | None] = mapped_column(Text)
    resolved_by: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    resolved_at: Mapped[datetime | None]
    due_at: Mapped[datetime | None]
    person_id: Mapped[UUID | None] = mapped_column(ForeignKey("user.id"))
    answer: Mapped[str | None] = mapped_column(Text)


class AccessLogRow(Identified, Guarded, Base):
    __tablename__ = "access_log"
    __table_args__ = (
        one_of("actor_kind", "grant", "user", "device", "override", name="actor_kind"),
        one_of(
            "action",
            "collect",
            "deposit",
            "handover",
            "return",
            "service",
            "override",
            "code_rejected",
            "tamper",
            name="action",
        ),
        Index(None, "occurred_at"),
        Index(None, "location_id", "occurred_at"),
        Index(None, "parcel_id"),
        Index(None, "device_event_id"),
        {"info": {APPEND_ONLY: True}},
    )

    location_id: Mapped[UUID | None] = mapped_column(ForeignKey("location.id"))
    compartment_id: Mapped[UUID | None]
    parcel_id: Mapped[UUID | None]
    actor_kind: Mapped[str] = mapped_column(Text)
    actor_id: Mapped[UUID | None]
    action: Mapped[str] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(Text)
    device_event_id: Mapped[UUID | None] = mapped_column(ForeignKey("device_event.id"))
    occurred_at: Mapped[datetime]
    reason: Mapped[str | None] = mapped_column(Text)


def to_stored(row: DeviceEventRow) -> StoredEvent:
    return StoredEvent(
        row.id,
        row.device_id,
        row.sequence,
        Entry.stored(row.raw),
        row.status_at_receipt,  # type: ignore[arg-type]
        row.revoked_at_sequence,
        row.received_at,
    )


def to_outcome(row: DeviceEventOutcomeRow) -> EventOutcome:
    return EventOutcome(
        event_id=row.device_event_id,
        received_at=row.received_at,
        state=AppliedState(row.applied_state),
        reason=row.reason,
        flags=tuple(row.flags),
        own_flags=tuple(row.own_flags),  # type: ignore[arg-type]
        movement=row.movement,  # type: ignore[arg-type]
        reported_by=row.reported_by,  # type: ignore[arg-type]
        parcel_id=row.parcel_id,
        handover_id=row.handover_id,
        previous_effective_at=row.previous_effective_at,
        effective_at=row.effective_at,
        judged_at=row.judged_at,
        applied_at=row.applied_at,
        awaiting_confirmation=row.awaiting_confirmation,
        confirmed_at=row.confirmed_at,
    )


def to_exception(row: CustodyExceptionRow) -> CustodyException:
    return CustodyException(
        id=row.id,
        version=row.version,
        kind=ExceptionKind(row.kind),
        status=ExceptionStatus(row.status),
        created_at=row.created_at,
        updated_at=row.updated_at,
        parcel_id=row.parcel_id,
        device_id=row.device_id,
        device_event_ids=tuple(row.device_event_ids),
        stray_event_id=row.stray_event_id,
        first_missing=row.first_missing,
        last_missing=row.last_missing,
        detail=row.detail,
        reviewer_id=row.reviewer_id,
        ruling=Ruling(row.ruling) if row.ruling else None,
        resolution=row.resolution,
        resolved_by=row.resolved_by,
        resolved_at=row.resolved_at,
        due_at=row.due_at,
        person_id=row.person_id,
        answer=Answer(row.answer) if row.answer else None,
    )


def to_our_word(row: DeliveredByOurWordRow) -> DeliveredByOurWord:
    return DeliveredByOurWord(
        id=row.id,
        parcel_id=row.parcel_id,
        cause_id=row.cause_id,
        giver=Holder(row.giver_kind, str(row.giver_id)),  # type: ignore[arg-type]
        people=frozenset(row.people),
        written_at=row.written_at,
        object_until=row.object_until,
        updated_at=row.updated_at,
        version=row.version,
        objected_at=row.objected_at,
        objected=Said(row.objected) if row.objected else None,
        undone_at=row.undone_at,
    )


def to_correction(row: CustodyCorrectionRow) -> Correction:
    return Correction(
        id=row.id,
        parcel_id=row.parcel_id,
        from_holder=Holder(row.from_kind, str(row.from_id)),  # type: ignore[arg-type]
        to_holder=Holder(row.to_kind, str(row.to_id)),  # type: ignore[arg-type]
        happened_at=row.happened_at,
        evidence=row.evidence,
        recipient_agrees=row.recipient_agrees,
        written_by=row.written_by,
        created_at=row.created_at,
        updated_at=row.updated_at,
        version=row.version,
        applied_at=row.applied_at,
        applied_by=row.applied_by,
    )
