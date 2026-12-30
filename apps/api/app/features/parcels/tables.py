from collections.abc import Iterable
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, get_args
from uuid import UUID

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Interval,
    Numeric,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.features.holds.queries import Held
from app.features.parcels.domain.facts import CancelReason, DisputeReason, RefusalReason
from app.features.parcels.domain.legs import OPEN_LEG_STATUSES, LegStatus
from app.features.parcels.domain.quote import Service
from app.features.parcels.domain.record import BookedVia
from app.features.parcels.domain.sealed_goods import SealedGoods
from app.features.parcels.domain.values import DestinationKind, PlaceKind
from app.shared.database import APPEND_ONLY, Base, Created, Identified, Updated, one_of
from app.shared.request_context import ActorKind
from app.shared.tenancy import Guarded, OrganisationOwned
from app.shared.versioning import Versioned
from easylocker_rules.custody import TERMINAL_STATES, HolderKind, LegKind, ParcelState

AMOUNT = Numeric(12, 2)
CURRENCY = CHAR(3)

NEEDS_ATTENTION: tuple[ParcelState, ...] = ("BOOKED", "DISPUTED", "RETURNING")
"""An unpaid fee keeps a parcel BOOKED."""

DISPUTE_REASONS = tuple(name for part in get_args(DisputeReason) for name in get_args(part))


def _status_in(statuses: Iterable[str]) -> str:
    names = ", ".join(f"'{status}'" for status in statuses)
    return f"status IN ({names})"


class AddressRow(Identified, OrganisationOwned, Updated, Base):
    __tablename__ = "address"
    __table_args__ = (
        UniqueConstraint("organisation_id", "id"),
        one_of("pin_confirmed_by", "recipient", "seller", name="pin_confirmed_by"),
        CheckConstraint(
            "(pin_latitude IS NULL) = (pin_longitude IS NULL)"
            " AND pin_latitude BETWEEN -90 AND 90 AND pin_longitude BETWEEN -180 AND 180",
            name="pin",
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    free_text: Mapped[str] = mapped_column(Text)
    landmark: Mapped[str | None] = mapped_column(Text)
    pin_latitude: Mapped[float | None]
    pin_longitude: Mapped[float | None]
    pin_confirmed_by: Mapped[str | None] = mapped_column(Text)
    plus_code: Mapped[str | None] = mapped_column(Text)
    area: Mapped[str | None] = mapped_column(Text)


class CollectionAddressRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """Where a seller's parcels are picked up. One for each seller."""

    __tablename__ = "seller_collection_address"
    __table_args__ = (
        UniqueConstraint("organisation_id"),
        ForeignKeyConstraint(
            ["organisation_id", "address_id"], ["address.organisation_id", "address.id"]
        ),
    )

    organisation_id: Mapped[UUID]
    address_id: Mapped[UUID]


class SavedRecipientRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    __tablename__ = "saved_recipient"
    __table_args__ = (
        UniqueConstraint("organisation_id", "phone"),
        ForeignKeyConstraint(
            ["organisation_id", "address_id"], ["address.organisation_id", "address.id"]
        ),
        Index(None, "organisation_id", "created_at", "id"),
        Index(
            "ix_saved_recipient_name_words",
            func.to_tsvector(text("'simple'::regconfig"), text("name")),
            postgresql_using="gin",
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(ForeignKey("organisation.id"))
    name: Mapped[str] = mapped_column(Text)
    phone: Mapped[str] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    address_id: Mapped[UUID | None]


class ParcelRow(Identified, Versioned, OrganisationOwned, Updated, Base):
    """created_at is when it was booked."""

    __tablename__ = "parcel"
    __table_args__ = (
        UniqueConstraint("tracking_number"),
        UniqueConstraint("quote_id"),
        ForeignKeyConstraint(
            ["seller_organisation_id", "destination_address_id"],
            ["address.organisation_id", "address.id"],
        ),
        one_of("booked_via", *get_args(BookedVia), name="booked_via"),
        one_of("service", *get_args(Service), name="service"),
        one_of("destination_kind", *get_args(DestinationKind), name="destination_kind"),
        one_of("status", *get_args(ParcelState), name="status"),
        one_of("holder_kind", *get_args(HolderKind), name="holder_kind"),
        one_of("cancel_reason", *get_args(CancelReason), name="cancel_reason"),
        one_of("dispute_reason", *DISPUTE_REASONS, name="dispute_reason"),
        CheckConstraint(
            "length_mm > 0 AND width_mm > 0 AND height_mm > 0 AND weight_g > 0", name="size"
        ),
        CheckConstraint(
            "num_nonnulls(destination_location_id, destination_address_id) = 1"
            " AND (destination_kind = 'DOOR') = (destination_address_id IS NOT NULL)",
            name="destination",
        ),
        CheckConstraint(
            "cod_expected = 0 OR destination_kind <> 'LOCKER'", name="no_cod_at_locker"
        ),
        CheckConstraint(
            "cod_expected >= 0 AND declared_value >= 0 AND platform_fee >= 0"
            " AND platform_fee <= price_total",
            name="amounts",
        ),
        CheckConstraint(
            "(holder_kind <> 'SELLER' OR holder_id = seller_organisation_id)"
            " AND (holder_kind <> 'RECIPIENT' OR holder_id = id)",
            name="own_holder",
        ),
        CheckConstraint(
            "(status = 'DELIVERED') = (holder_kind = 'RECIPIENT')"
            " AND (status = 'DELIVERED') = (delivered_at IS NOT NULL)"
            " AND num_nulls(delivered_at, delivered_by_device_id, delivered_from_kind,"
            " delivered_from_id, delivered_from_status) IN (0, 5)",
            name="delivery",
        ),
        CheckConstraint(
            "(status = 'DISPUTED') = (dispute_reason IS NOT NULL)"
            " AND num_nulls(dispute_reason, dispute_opened_at, dispute_resume_status) IN (0, 3)",
            name="dispute",
        ),
        CheckConstraint(
            "status NOT IN ('AT_POINT', 'IN_LOCKER') OR pickup_deadline IS NOT NULL",
            name="waiting_has_deadline",
        ),
        CheckConstraint(
            "status <> 'IN_CUSTODY' OR in_custody_since IS NOT NULL", name="custody_has_start"
        ),
        CheckConstraint("liability_cap >= 0", name="liability_cap"),
        one_of("sealed_goods", *get_args(SealedGoods), name="sealed_goods"),
        one_of("refusal_reason", *get_args(RefusalReason), name="refusal_reason"),
        CheckConstraint("jsonb_typeof(unconfirmed_handoffs) = 'array'", name="unconfirmed"),
        CheckConstraint(
            "NOT contents_check_required OR destination_kind = 'POINT'"
            " OR drop_off_location_id IS NOT NULL OR status NOT IN ('BOOKED', 'READY')",
            name="contents_seen",
        ),
        Index(None, "seller_organisation_id", "created_at", "id"),
        Index(None, "seller_organisation_id", "status", "created_at", "id"),
        Index(None, "seller_organisation_id", "destination_kind", "created_at", "id"),
        Index(None, "created_at", "id"),
        Index(None, "status", "created_at", "id"),
        Index(None, "recipient_phone", "seller_organisation_id"),
        Index(
            "ix_parcel_phone_suffix_seller_organisation_id",
            text('"right"(recipient_phone, 4)'),
            "seller_organisation_id",
        ),
        Index(
            "ix_parcel_recipient_name_words",
            func.to_tsvector(text("'simple'::regconfig"), text("recipient_name")),
            postgresql_using="gin",
        ),
        Index(
            "ix_parcel_needs_attention",
            "seller_organisation_id",
            "created_at",
            "id",
            postgresql_where=text(_status_in(NEEDS_ATTENTION)),
        ),
        Index(
            None,
            "pickup_deadline",
            postgresql_where=text("status IN ('AT_POINT', 'IN_LOCKER')"),
        ),
        Index(
            None,
            "destination_location_id",
            postgresql_where=text(f"NOT ({_status_in(sorted(TERMINAL_STATES))})"),
        ),
        Index(
            None,
            "drop_off_location_id",
            postgresql_where=text("status IN ('BOOKED', 'READY')"),
        ),
        Index(
            None,
            "holder_kind",
            "holder_id",
            postgresql_where=text(f"NOT ({_status_in(sorted(TERMINAL_STATES))})"),
        ),
    )

    organisation_id: Mapped[UUID] = mapped_column(
        "seller_organisation_id", ForeignKey("organisation.id")
    )
    tracking_number: Mapped[str] = mapped_column(Text)
    booked_via: Mapped[str] = mapped_column(Text)
    recipient_name: Mapped[str] = mapped_column(Text)
    recipient_phone: Mapped[str] = mapped_column(Text)
    recipient_email: Mapped[str | None] = mapped_column(Text)
    length_mm: Mapped[int]
    width_mm: Mapped[int]
    height_mm: Mapped[int]
    weight_g: Mapped[int]
    contents: Mapped[str] = mapped_column(Text)
    declared_value: Mapped[Decimal | None] = mapped_column(AMOUNT)
    prohibited_ack_at: Mapped[datetime]
    refused_goods_version: Mapped[int | None]
    sealed_goods: Mapped[str | None] = mapped_column(Text)
    is_discreet: Mapped[bool] = mapped_column(server_default=text("false"))
    pickup_area: Mapped[str | None] = mapped_column(Text)
    drop_off_location_id: Mapped[UUID | None]
    contents_check_required: Mapped[bool] = mapped_column(server_default=text("false"))
    service: Mapped[str] = mapped_column(Text)
    destination_kind: Mapped[str] = mapped_column(Text)
    destination_location_id: Mapped[UUID | None]
    destination_address_id: Mapped[UUID | None]
    quote_id: Mapped[UUID]
    price_total: Mapped[Decimal] = mapped_column(AMOUNT)
    liability_cap: Mapped[Decimal | None] = mapped_column(AMOUNT)
    platform_fee: Mapped[Decimal] = mapped_column(AMOUNT)
    currency: Mapped[str] = mapped_column(CURRENCY)
    price_breakdown: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    cod_expected: Mapped[Decimal] = mapped_column(AMOUNT)
    status: Mapped[str] = mapped_column(Text)
    holder_kind: Mapped[str] = mapped_column(Text)
    holder_id: Mapped[UUID]
    unconfirmed_handoffs: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    failed_attempts: Mapped[int]
    uncounted_visits: Mapped[int] = mapped_column(server_default=text("0"))
    last_visit_at: Mapped[datetime | None]
    door_refused_at: Mapped[datetime | None]
    refusal_reason: Mapped[str | None] = mapped_column(Text)
    refusal_in_doubt: Mapped[bool] = mapped_column(server_default=false())
    refused_by_recipient: Mapped[bool] = mapped_column(server_default=false())
    redirect_consent_at: Mapped[datetime | None]
    cancel_reason: Mapped[str | None] = mapped_column(Text)
    cancel_note: Mapped[str | None] = mapped_column(Text)
    pickup_deadline: Mapped[datetime | None]
    deadline_paused: Mapped[timedelta] = mapped_column(Interval)
    deadline_paused_since: Mapped[datetime | None]
    deadline_extensions: Mapped[int]
    delivered_at: Mapped[datetime | None]
    delivered_by_device_id: Mapped[UUID | None]
    delivered_from_kind: Mapped[str | None] = mapped_column(Text)
    delivered_from_id: Mapped[UUID | None]
    delivered_from_status: Mapped[str | None] = mapped_column(Text)
    dispute_reason: Mapped[str | None] = mapped_column(Text)
    dispute_case_id: Mapped[UUID | None]
    dispute_opened_at: Mapped[datetime | None]
    dispute_resume_status: Mapped[str | None] = mapped_column(Text)
    dispute_arrived_at: Mapped[datetime | None]
    dispute_over_capacity: Mapped[bool | None]
    in_custody_since: Mapped[datetime | None]
    custody_approval: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    disposal_approval: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    returned_at: Mapped[datetime | None]


def as_held(row: ParcelRow) -> Held:
    """A locker's compartments lie at the parcel's destination."""
    place = {"LOCATION": row.holder_id, "COMPARTMENT": row.destination_location_id}
    return Held(row.id, row.organisation_id, place.get(row.holder_kind))


class ParcelLegRow(Identified, Guarded, Updated, Base):
    """`stage` is the place in the route, which a replacement inherits. Priced in the parcel's
    currency."""

    __tablename__ = "parcel_leg"
    __table_args__ = (
        UniqueConstraint("parcel_id", "seq"),
        one_of("kind", *get_args(LegKind), name="kind"),
        one_of("status", *get_args(LegStatus), name="status"),
        one_of("from_kind", *get_args(PlaceKind), name="from_kind"),
        one_of("to_kind", *get_args(PlaceKind), name="to_kind"),
        CheckConstraint("price >= 0 AND seq > 0 AND stage > 0", name="numbers"),
        CheckConstraint("(carrier_name IS NULL) = (carrier_licence IS NULL)", name="licence"),
        Index(
            None,
            "rider_id",
            postgresql_where=text(_status_in(sorted(OPEN_LEG_STATUSES))),
        ),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    seq: Mapped[int]
    stage: Mapped[int]
    kind: Mapped[str] = mapped_column(Text)
    from_kind: Mapped[str] = mapped_column(Text)
    from_id: Mapped[UUID]
    to_kind: Mapped[str] = mapped_column(Text)
    to_id: Mapped[UUID]
    carrier_organisation_id: Mapped[UUID | None]
    rider_id: Mapped[UUID | None]
    status: Mapped[str] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(AMOUNT)
    payee_organisation_id: Mapped[UUID | None]
    started_at: Mapped[datetime | None]
    closed_because: Mapped[str | None] = mapped_column(Text)
    failure_note: Mapped[str] = mapped_column(Text)
    assigned_by: Mapped[UUID | None]
    carrier_name: Mapped[str | None] = mapped_column(Text)
    carrier_licence: Mapped[str | None] = mapped_column(Text)


class ParcelEventRow(Identified, Guarded, Created, Base):
    """The parcel's history. `parcel_version` and `ordinal` give the order it happened in."""

    __tablename__ = "parcel_event"
    __table_args__ = (
        UniqueConstraint("parcel_id", "parcel_version", "ordinal"),
        one_of("actor_kind", *(kind.value for kind in ActorKind), name="actor_kind"),
        {"info": {APPEND_ONLY: True}},
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    parcel_version: Mapped[int]
    ordinal: Mapped[int]
    type: Mapped[str] = mapped_column(Text)
    schema_version: Mapped[int]
    from_status: Mapped[str | None] = mapped_column(Text)
    to_status: Mapped[str] = mapped_column(Text)
    actor_kind: Mapped[str] = mapped_column(Text)
    actor_id: Mapped[UUID | None]
    cause_id: Mapped[UUID | None]
    occurred_at: Mapped[datetime]
    data: Mapped[dict[str, Any]] = mapped_column(JSONB)
