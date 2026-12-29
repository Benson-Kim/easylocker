import logging
from collections import Counter
from collections.abc import Callable, Collection, Mapping
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import psycopg
from sqlalchemy import ColumnElement, and_, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.holds.queries import standing_of
from app.features.parcels.domain.address import Address, Pin
from app.features.parcels.domain.collection_address import CollectionAddress
from app.features.parcels.domain.events import ParcelEvent
from app.features.parcels.domain.facts import DualApproval, HoldStanding
from app.features.parcels.domain.legs import OPEN_LEG_STATUSES, Carrier, ParcelLeg, Route
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.quote import Licensee, Price, PriceLine, RuleVersion
from app.features.parcels.domain.record import (
    Acceptance,
    Cancellation,
    DeliveryRecord,
    Dispute,
    DisputedArrival,
    DoorRefusal,
    ParcelRecord,
    UnconfirmedHandoff,
)
from app.features.parcels.domain.saved_recipient import SavedRecipient
from app.features.parcels.domain.seller_limits import RAISE_AFTER_DELIVERED, SellerRecord
from app.features.parcels.domain.values import (
    ConfirmedPhone,
    DeclaredContents,
    Destination,
    Place,
    RecipientSnapshot,
    TrackingNumber,
    parcel_size,
)
from app.features.parcels.ports import (
    PhoneAlreadySavedError,
    PlaceLost,
    PlaceNews,
    PutBackParcel,
    QuoteAlreadyBookedError,
    RefusedParcel,
    SealedParcel,
    Sellers,
    TrackingNumberTakenError,
)
from app.features.parcels.tables import (
    AddressRow,
    CollectionAddressRow,
    ParcelEventRow,
    ParcelLegRow,
    ParcelRow,
    SavedRecipientRow,
    as_held,
)
from app.shared.database import Base
from app.shared.errors import StaleVersion
from app.shared.logs import log_event
from app.shared.request_context import RequestContext
from app.shared.scope import Scope
from app.shared.sensitive import refuse_sensitive
from app.shared.tenancy import within
from app.shared.versioning import update_versioned
from easylocker_rules import Holder
from easylocker_rules.custody import TERMINAL_STATES, ParcelState

logger = logging.getLogger(__name__)

PHONE_TAKEN: Mapping[str, type[Exception]] = {
    "uq_saved_recipient_organisation_id_phone": PhoneAlreadySavedError
}


NOT_HANDED_OVER: tuple[ParcelState, ...] = ("BOOKED", "READY", "CANCELLED")


def _optional(value: str | None) -> UUID | None:
    return UUID(value) if value is not None else None


def _text(value: UUID | None) -> str | None:
    return str(value) if value is not None else None


def _refusal(row: ParcelRow) -> DoorRefusal | None:
    """The previous release clears the time and leaves the reason."""
    if row.door_refused_at is None:
        return None
    return DoorRefusal(row.door_refused_at, row.refusal_reason)  # type: ignore[arg-type]


def _constraint(error: IntegrityError) -> str | None:
    original = error.orig
    return original.diag.constraint_name if isinstance(original, psycopg.Error) else None


def _insert(session: Session, row: Base, taken: Mapping[str, type[Exception]]) -> None:
    """Raises what `taken` names for the unique constraint that refused the row. A savepoint keeps
    the caller's transaction usable."""
    try:
        with session.begin_nested():
            session.add(row)
    except IntegrityError as error:
        refusal = taken.get(_constraint(error) or "")
        if refusal is None:
            raise
        raise refusal from None


def _holder(holder: Holder) -> dict[str, str]:
    return {"kind": holder.kind, "id": holder.id}


def _approval(approval: DualApproval | None) -> dict[str, Any] | None:
    return asdict(approval) if approval else None


def parcel_values(record: ParcelRecord) -> dict[str, Any]:
    """Every column that can change or is written once, except the id, version and times."""
    size, contents, price = record.size, record.contents, record.price
    delivery, dispute, cancellation = record.delivery, record.dispute, record.cancellation
    arrival = dispute.arrival if dispute else None
    declared = contents.declared_value
    return {
        "organisation_id": UUID(record.seller_organisation_id),
        "tracking_number": record.tracking_number.value,
        "booked_via": record.booked_via,
        "recipient_name": record.recipient.name,
        "recipient_phone": record.recipient.phone.e164,
        "recipient_email": record.recipient.email,
        "length_mm": size.length_mm,
        "width_mm": size.width_mm,
        "height_mm": size.height_mm,
        "weight_g": size.weight_g,
        "contents": contents.description,
        "declared_value": declared.amount if declared else None,
        "prohibited_ack_at": contents.prohibited_items_accepted_at,
        "refused_goods_version": contents.refused_goods_version,
        "sealed_goods": contents.sealed_goods,
        "pickup_area": record.acceptance.pickup_area,
        "drop_off_location_id": _optional(record.acceptance.drop_off_location_id),
        "contents_check_required": record.acceptance.contents_check_required,
        "service": record.service,
        "destination_kind": record.destination.kind,
        "destination_location_id": _optional(record.destination.location_id),
        "destination_address_id": _optional(record.destination.address_id),
        "quote_id": UUID(price.quote_id),
        "price_total": price.total.amount,
        "liability_cap": price.liability_cap.amount if price.liability_cap else None,
        "platform_fee": price.platform_fee.amount,
        "currency": price.total.currency,
        "price_breakdown": [_line_values(line) for line in price.lines],
        "cod_expected": record.expected_on_delivery.amount,
        "status": record.status,
        "holder_kind": record.holder.kind,
        "holder_id": UUID(record.holder.id),
        "unconfirmed_handoffs": [_handoff_values(item) for item in record.unconfirmed],
        "failed_attempts": record.failed_attempts,
        "uncounted_visits": record.uncounted_visits,
        "last_visit_at": record.last_visit_at,
        "door_refused_at": record.door_refusal.refused_at if record.door_refusal else None,
        "refusal_reason": record.door_refusal.reason if record.door_refusal else None,
        "redirect_consent_at": record.redirect_consent_at,
        "cancel_reason": cancellation.reason if cancellation else None,
        "cancel_note": cancellation.note if cancellation else None,
        "pickup_deadline": record.pickup_deadline,
        "deadline_paused": record.deadline_paused,
        "deadline_paused_since": record.deadline_paused_since,
        "deadline_extensions": record.deadline_extensions,
        "delivered_at": delivery.delivered_at if delivery else None,
        "delivered_by_device_id": _optional(delivery.device_id) if delivery else None,
        "delivered_from_kind": delivery.from_holder.kind if delivery else None,
        "delivered_from_id": _optional(delivery.from_holder.id) if delivery else None,
        "delivered_from_status": delivery.status_before if delivery else None,
        "dispute_reason": dispute.reason if dispute else None,
        "dispute_case_id": _optional(dispute.case_id) if dispute else None,
        "dispute_opened_at": dispute.opened_at if dispute else None,
        "dispute_resume_status": dispute.resume_status if dispute else None,
        "dispute_arrived_at": arrival.arrived_at if arrival else None,
        "dispute_over_capacity": arrival.over_capacity if arrival else None,
        "in_custody_since": record.in_custody_since,
        "custody_approval": _approval(record.custody_approval),
        "disposal_approval": _approval(record.disposal_approval),
        "returned_at": record.returned_at,
    }


def _line_values(line: PriceLine) -> dict[str, Any]:
    return {
        "label": line.label,
        "amount": str(line.amount.amount),
        "payee_organisation_id": line.payee_organisation_id,
        "rule_id": line.rule.rule_id,
        "rule_version": line.rule.version,
    }


def _handoff_values(handoff: UnconfirmedHandoff) -> dict[str, Any]:
    return {
        "handover_id": handoff.handover_id,
        "from_holder": _holder(handoff.from_holder),
        "to_holder": _holder(handoff.to_holder),
        "recorded_at": handoff.recorded_at.isoformat(),
    }


def leg_values(leg: ParcelLeg) -> dict[str, Any]:
    carrier = leg.carrier or Carrier()
    return {
        "seq": leg.seq,
        "stage": leg.stage,
        "kind": leg.kind,
        "from_kind": leg.from_place.kind,
        "from_id": UUID(leg.from_place.id),
        "to_kind": leg.to_place.kind,
        "to_id": UUID(leg.to_place.id),
        "carrier_organisation_id": _optional(carrier.organisation_id),
        "rider_id": _optional(carrier.rider_id),
        "status": leg.status,
        "price": leg.price.amount,
        "payee_organisation_id": _optional(leg.payee_organisation_id),
        "started_at": leg.started_at,
        "closed_because": leg.closed_because,
        "failure_note": leg.failure_note,
        "assigned_by": _optional(leg.assigned_by),
        "carrier_name": leg.licensee.name if leg.licensee else None,
        "carrier_licence": leg.licensee.licence_number if leg.licensee else None,
    }


def standing_in_hold(session: Session, row: ParcelRow) -> HoldStanding:
    found = standing_of(session, as_held(row))
    return HoldStanding(on_hold=found.since is not None, owes_time=found.owes_time)


def to_record(row: ParcelRow, legs: Collection[ParcelLegRow]) -> ParcelRecord:
    """The stored text is checked by the columns' constraints, and by `Parcel` when it is built."""
    stored: Any = row

    def money(amount: Decimal) -> Money:
        return Money(amount, row.currency)

    return ParcelRecord(
        id=str(row.id),
        version=row.version,
        tracking_number=TrackingNumber(row.tracking_number),
        seller_organisation_id=str(row.organisation_id),
        booked_via=stored.booked_via,
        booked_at=row.created_at,
        recipient=RecipientSnapshot(
            row.recipient_name, ConfirmedPhone(row.recipient_phone), row.recipient_email
        ),
        size=parcel_size(row.length_mm, row.width_mm, row.height_mm, row.weight_g),
        contents=DeclaredContents(
            row.contents,
            money(row.declared_value) if row.declared_value is not None else None,
            row.prohibited_ack_at,
            row.refused_goods_version,
            row.sealed_goods,  # type: ignore[arg-type]
        ),
        acceptance=Acceptance(
            row.pickup_area, _text(row.drop_off_location_id), row.contents_check_required
        ),
        service=stored.service,
        price=Price(
            str(row.quote_id),
            money(row.price_total),
            money(row.platform_fee),
            tuple(
                PriceLine(
                    line["label"],
                    money(Decimal(line["amount"])),
                    line["payee_organisation_id"],
                    RuleVersion(line["rule_id"], line["rule_version"]),
                )
                for line in row.price_breakdown
            ),
            money(row.liability_cap) if row.liability_cap is not None else None,
        ),
        destination=Destination(
            stored.destination_kind,
            _text(row.destination_location_id),
            _text(row.destination_address_id),
        ),
        expected_on_delivery=money(row.cod_expected),
        status=stored.status,
        holder=Holder(stored.holder_kind, str(row.holder_id)),
        route=Route(tuple(_to_leg(leg, row.currency) for leg in legs)),
        unconfirmed=tuple(
            UnconfirmedHandoff(
                item["handover_id"],
                Holder(**item["from_holder"]),
                Holder(**item["to_holder"]),
                datetime.fromisoformat(item["recorded_at"]),
            )
            for item in row.unconfirmed_handoffs
        ),
        failed_attempts=row.failed_attempts,
        uncounted_visits=row.uncounted_visits,
        last_visit_at=row.last_visit_at,
        door_refusal=_refusal(row),
        cancellation=Cancellation(stored.cancel_reason, row.cancel_note or "")
        if row.cancel_reason
        else None,
        pickup_deadline=row.pickup_deadline,
        deadline_paused=row.deadline_paused,
        deadline_paused_since=row.deadline_paused_since,
        deadline_extensions=row.deadline_extensions,
        delivery=_to_delivery(stored),
        dispute=_to_dispute(stored),
        redirect_consent_at=row.redirect_consent_at,
        in_custody_since=row.in_custody_since,
        custody_approval=DualApproval(**row.custody_approval) if row.custody_approval else None,
        disposal_approval=DualApproval(**row.disposal_approval) if row.disposal_approval else None,
        returned_at=row.returned_at,
    )


def _to_delivery(row: Any) -> DeliveryRecord | None:
    if row.delivered_at is None:
        return None
    return DeliveryRecord(
        str(row.delivered_by_device_id),
        Holder(row.delivered_from_kind, str(row.delivered_from_id)),
        row.delivered_at,
        row.delivered_from_status,
    )


def _to_dispute(row: Any) -> Dispute | None:
    if row.dispute_reason is None:
        return None
    arrival = (
        DisputedArrival(row.dispute_arrived_at, row.dispute_over_capacity)
        if row.dispute_arrived_at
        else None
    )
    return Dispute(
        row.dispute_reason,
        _text(row.dispute_case_id),
        row.dispute_opened_at,
        row.dispute_resume_status,
        arrival,
    )


def _to_leg(row: ParcelLegRow, currency: str) -> ParcelLeg:
    stored: Any = row
    carrier = Carrier(_text(row.carrier_organisation_id), _text(row.rider_id))
    was_assigned = carrier != Carrier() or row.started_at is not None
    return ParcelLeg(
        id=str(row.id),
        seq=row.seq,
        stage=row.stage,
        kind=stored.kind,
        from_place=Place(stored.from_kind, str(row.from_id)),
        to_place=Place(stored.to_kind, str(row.to_id)),
        price=Money(row.price, currency),
        payee_organisation_id=_text(row.payee_organisation_id),
        status=stored.status,
        carrier=carrier if was_assigned else None,
        started_at=row.started_at,
        closed_because=stored.closed_because,
        failure_note=row.failure_note,
        assigned_by=_text(row.assigned_by),
        licensee=Licensee(row.carrier_name, row.carrier_licence)
        if row.carrier_name and row.carrier_licence
        else None,
    )


@dataclass(frozen=True)
class _Loaded:
    scope: Scope
    version: int
    legs: Mapping[str, ParcelLeg]


def _loaded(scope: Scope, record: ParcelRecord) -> _Loaded:
    return _Loaded(scope, record.version, {leg.id: leg for leg in record.route.legs})


def _count(
    session: Session, seller_id: UUID, *wanted: ColumnElement[bool], up_to: int | None = None
) -> int:
    mine = within(
        select(ParcelRow.id).where(*wanted), ParcelRow, Scope.organisation(seller_id)
    ).limit(up_to)
    return session.scalar(select(func.count()).select_from(mine.subquery())) or 0


class SqlParcels:
    def __init__(self, session: Session, now: Callable[[], datetime]) -> None:
        self._session = session
        self._now = now
        self._known: dict[str, _Loaded] = {}

    def get_owned(self, scope: Scope, parcel_id: UUID) -> Parcel | None:
        row = self._session.scalars(
            within(select(ParcelRow).where(ParcelRow.id == parcel_id), ParcelRow, scope)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            return None
        parcel = Parcel(to_record(row, self._legs_of(row)), standing_in_hold(self._session, row))
        self._known[parcel.id] = _loaded(scope, parcel.record)
        return parcel

    def get_for_custody(self, parcel_id: UUID) -> Parcel | None:
        return self.get_owned(Scope.all_organisations(), parcel_id)

    def is_owned(self, scope: Scope, parcel_id: UUID) -> bool:
        found = select(ParcelRow.id).where(ParcelRow.id == parcel_id)
        return self._session.scalar(within(found, ParcelRow, scope)) is not None

    def concerning(self, holder: Holder, after: UUID | None, limit: int) -> list[ParcelRecord]:
        party = UUID(holder.id)
        expects = ParcelRow.destination_location_id == party
        if holder.kind == "RIDER":
            theirs = and_(
                ParcelLegRow.rider_id == party, ParcelLegRow.status.in_(OPEN_LEG_STATUSES)
            )
            expects = ParcelRow.id.in_(within(select(ParcelLegRow.parcel_id), ParcelLegRow, theirs))
        has = and_(ParcelRow.holder_kind == holder.kind, ParcelRow.holder_id == party)
        goes_on = ParcelRow.status.not_in(TERMINAL_STATES)
        page = within(select(ParcelRow), ParcelRow, and_(goes_on, or_(has, expects)))
        if after is not None:
            page = page.where(ParcelRow.id > after)
        rows = self._session.scalars(page.order_by(ParcelRow.id).limit(limit)).all()
        mine = ParcelLegRow.parcel_id.in_([row.id for row in rows])
        legs: dict[UUID, list[ParcelLegRow]] = {row.id: [] for row in rows}
        for leg in self._session.scalars(within(select(ParcelLegRow), ParcelLegRow, mine)):
            legs[leg.parcel_id].append(leg)
        return [to_record(row, legs[row.id]) for row in rows]

    def hold_bookings_of(self, seller_id: UUID) -> None:
        key = func.hashtextextended(f"parcels.bookings:{seller_id}", 0)
        self._session.execute(select(func.pg_advisory_xact_lock(key)))

    def booked_since(self, seller_id: UUID, moment: datetime) -> int:
        return _count(
            self._session,
            seller_id,
            ParcelRow.created_at >= moment,
            ParcelRow.status != "CANCELLED",
        )

    def handed_over(self, seller_id: UUID, *, up_to: int) -> int:
        """Stops counting at up_to."""
        return _count(
            self._session, seller_id, ParcelRow.status.not_in(NOT_HANDED_OVER), up_to=up_to
        )

    def _legs_of(self, row: ParcelRow) -> Collection[ParcelLegRow]:
        return self._session.scalars(
            within(select(ParcelLegRow), ParcelLegRow, ParcelLegRow.parcel_id == row.id)
            .order_by(ParcelLegRow.seq)
            .execution_options(populate_existing=True)
        ).all()

    def add(self, parcel: Parcel) -> None:
        record, now = parcel.record, self._now()
        row = ParcelRow(
            id=UUID(record.id),
            version=record.version,
            created_at=record.booked_at,
            updated_at=now,
            **parcel_values(record),
        )
        _insert(
            self._session,
            row,
            {
                "uq_parcel_tracking_number": TrackingNumberTakenError,
                "uq_parcel_quote_id": QuoteAlreadyBookedError,
            },
        )
        self._insert_legs(record.id, record.route.legs, now)
        scope = Scope.organisation(UUID(record.seller_organisation_id))
        self._known[record.id] = _loaded(scope, record)

    def save(self, parcel: Parcel) -> None:
        record, now = parcel.record, self._now()
        known = self._known[record.id]
        update_versioned(
            self._session,
            ParcelRow,
            UUID(record.id),
            reach=known.scope,
            expected_version=known.version,
            new_version=record.version,
            values={**parcel_values(record), "updated_at": now},
        )
        new = [leg for leg in record.route.legs if leg.id not in known.legs]
        self._insert_legs(record.id, new, now)
        for leg in record.route.legs:
            if leg.id in known.legs and known.legs[leg.id] != leg:
                self._update_leg(record.id, leg, now)
        self._known[record.id] = _loaded(known.scope, record)

    def _insert_legs(self, parcel_id: str, legs: Collection[ParcelLeg], now: datetime) -> None:
        self._session.add_all(
            ParcelLegRow(
                id=UUID(leg.id),
                parcel_id=UUID(parcel_id),
                created_at=now,
                updated_at=now,
                **leg_values(leg),
            )
            for leg in legs
        )
        self._session.flush()

    def _update_leg(self, parcel_id: str, leg: ParcelLeg, now: datetime) -> None:
        changed = self._session.execute(
            within(
                update(ParcelLegRow).where(ParcelLegRow.id == UUID(leg.id)),
                ParcelLegRow,
                ParcelLegRow.parcel_id == UUID(parcel_id),
            )
            .values(**leg_values(leg), updated_at=now)
            .returning(ParcelLegRow.id)
            .execution_options(synchronize_session=False)
        )
        changed.one()


class SqlParcelHistory:
    def __init__(self, session: Session, context: RequestContext) -> None:
        self._session = session
        self._context = context

    def append(self, events: Collection[ParcelEvent], *, cause_id: UUID | None = None) -> None:
        actor = self._context.actor
        written: Counter[int] = Counter()
        for event in events:
            header, data = event.header, event_data(event)
            refuse_sensitive(data, f"the history entry {type(event).__name__}")
            written[header.parcel_version] += 1
            self._session.add(
                ParcelEventRow(
                    id=uuid4(),
                    parcel_id=UUID(header.parcel_id),
                    parcel_version=header.parcel_version,
                    ordinal=written[header.parcel_version],
                    type=type(event).__name__,
                    schema_version=event.schema_version,
                    from_status=header.from_status,
                    to_status=header.to_status,
                    actor_kind=actor.kind.value,
                    actor_id=actor.id,
                    cause_id=cause_id,
                    occurred_at=header.occurred_at,
                    created_at=header.recorded_at,
                    data=data,
                )
            )
        self._session.flush()


def event_data(event: ParcelEvent) -> dict[str, Any]:
    kept = [item.name for item in fields(event) if item.name not in ("header", "schema_version")]
    return {name: _plain(getattr(event, name)) for name in kept}


def _plain(value: Any) -> Any:
    if isinstance(value, Holder):
        return _holder(value)
    return value.isoformat() if isinstance(value, datetime) else value


class SqlAddresses:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, address: Address, now: datetime) -> None:
        pin = address.pin
        self._session.add(
            AddressRow(
                id=UUID(address.id),
                organisation_id=UUID(address.organisation_id),
                free_text=address.text,
                landmark=address.landmark,
                area=address.area,
                pin_latitude=pin.latitude if pin else None,
                pin_longitude=pin.longitude if pin else None,
                pin_confirmed_by="seller" if pin else None,
                created_at=now,
                updated_at=now,
            )
        )
        self._session.flush()

    def is_owned(self, scope: Scope, address_id: UUID) -> bool:
        found = select(AddressRow.id).where(AddressRow.id == address_id)
        return self._session.scalar(within(found, AddressRow, scope)) is not None

    def get_owned(self, scope: Scope, address_id: UUID) -> Address | None:
        found = select(AddressRow).where(AddressRow.id == address_id)
        row = self._session.scalars(within(found, AddressRow, scope)).one_or_none()
        if row is None:
            return None
        latitude, longitude = row.pin_latitude, row.pin_longitude
        return Address(
            id=str(row.id),
            organisation_id=str(row.organisation_id),
            text=row.free_text,
            landmark=row.landmark,
            area=row.area,
            pin=(
                Pin(latitude, longitude) if latitude is not None and longitude is not None else None
            ),
        )


class SqlSavedRecipients:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, recipient: SavedRecipient, now: datetime) -> None:
        _insert(
            self._session,
            SavedRecipientRow(
                id=UUID(recipient.id),
                organisation_id=UUID(recipient.organisation_id),
                version=recipient.version,
                created_at=now,
                updated_at=now,
                **_recipient_values(recipient),
            ),
            PHONE_TAKEN,
        )

    def get_owned(self, scope: Scope, recipient_id: UUID) -> SavedRecipient | None:
        found = select(SavedRecipientRow).where(SavedRecipientRow.id == recipient_id)
        row = self._session.scalars(
            within(found, SavedRecipientRow, scope)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            return None
        return SavedRecipient(
            id=str(row.id),
            organisation_id=str(row.organisation_id),
            contact=RecipientSnapshot(row.name, ConfirmedPhone(row.phone), row.email),
            address_id=_text(row.address_id),
            version=row.version,
        )

    def is_owned(self, scope: Scope, recipient_id: UUID) -> bool:
        found = select(SavedRecipientRow.id).where(SavedRecipientRow.id == recipient_id)
        return self._session.scalar(within(found, SavedRecipientRow, scope)) is not None

    def save(self, recipient: SavedRecipient, now: datetime) -> None:
        try:
            update_versioned(
                self._session,
                SavedRecipientRow,
                UUID(recipient.id),
                reach=Scope.organisation(UUID(recipient.organisation_id)),
                expected_version=recipient.version - 1,
                new_version=recipient.version,
                values={**_recipient_values(recipient), "updated_at": now},
            )
        except IntegrityError as error:
            if _constraint(error) in PHONE_TAKEN:
                raise PhoneAlreadySavedError from None
            raise


def _recipient_values(recipient: SavedRecipient) -> dict[str, Any]:
    return {
        "name": recipient.contact.name,
        "phone": recipient.contact.phone.e164,
        "email": recipient.contact.email,
        "address_id": _optional(recipient.address_id),
    }


class RandomTrackingNumbers:
    def __init__(self, random_below: Callable[[int], int]) -> None:
        self._random_below = random_below

    def next(self) -> TrackingNumber:
        return TrackingNumber.generate(self._random_below)


class SqlCollectionAddresses:
    def __init__(self, session: Session) -> None:
        self._session = session

    def of(self, seller_id: UUID) -> CollectionAddress | None:
        row = self._session.scalars(
            within(
                select(CollectionAddressRow), CollectionAddressRow, Scope.organisation(seller_id)
            ).execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            return None
        return CollectionAddress(
            str(row.id), str(row.organisation_id), str(row.address_id), row.version
        )

    def add(self, place: CollectionAddress, now: datetime) -> None:
        row = CollectionAddressRow(
            id=UUID(place.id),
            organisation_id=UUID(place.organisation_id),
            address_id=UUID(place.address_id),
            version=place.version,
            created_at=now,
            updated_at=now,
        )
        taken = {"uq_seller_collection_address_organisation_id": StaleVersion}
        _insert(self._session, row, taken)

    def save(self, place: CollectionAddress, expected_version: int, now: datetime) -> None:
        update_versioned(
            self._session,
            CollectionAddressRow,
            UUID(place.id),
            reach=Scope.organisation(UUID(place.organisation_id)),
            expected_version=expected_version,
            new_version=place.version,
            values={"address_id": UUID(place.address_id), "updated_at": now},
        )


class SqlSellerRecords:
    def __init__(self, session: Session, sellers: Sellers) -> None:
        self._session = session
        self._sellers = sellers

    def of(self, seller_id: UUID) -> SellerRecord | None:
        if not self._sellers.is_seller(seller_id):
            return None
        delivered = _count(
            self._session,
            seller_id,
            ParcelRow.status == "DELIVERED",
            up_to=RAISE_AFTER_DELIVERED,
        )
        return SellerRecord(self._sellers.in_good_standing_since(seller_id), delivered)


class LoggedNotices:
    """For development. The log says that a seller would have been told, and which one."""

    def place_lost(self, notice: PlaceLost, *, message_id: UUID, timeout: timedelta) -> None:
        log_event(
            logger,
            logging.INFO,
            "seller_notice.place_lost",
            message_id=str(message_id),
            seller_id=str(notice.seller_id),
            parcel_id=str(notice.parcel_id),
        )

    def place_news(self, news: PlaceNews, *, message_id: UUID, timeout: timedelta) -> None:
        log_event(
            logger,
            logging.INFO,
            "recipient_notice.place_news",
            message_id=str(message_id),
            parcel_id=str(news.parcel_id),
            is_back=news.collect_by is not None,
        )

    def refused(self, notice: RefusedParcel, *, message_id: UUID, timeout: timedelta) -> None:
        log_event(
            logger,
            logging.INFO,
            "parcel_notice.refused",
            message_id=str(message_id),
            seller_id=str(notice.seller_id),
            parcel_id=str(notice.parcel_id),
        )

    def sealed(self, notice: SealedParcel, *, message_id: UUID, timeout: timedelta) -> None:
        log_event(
            logger,
            logging.INFO,
            "recipient_notice.sealed",
            message_id=str(message_id),
            parcel_id=str(notice.parcel_id),
        )

    def put_back(self, notice: PutBackParcel, *, message_id: UUID, timeout: timedelta) -> None:
        log_event(
            logger,
            logging.INFO,
            "recipient_notice.put_back",
            message_id=str(message_id),
            parcel_id=str(notice.parcel_id),
        )
