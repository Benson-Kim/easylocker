"""What a seller sees of a parcel. No collection code, no person of another organisation, and no
id of who holds it."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.features.parcels.domain.facts import (
    CancelReason,
    PayOnDeliveryStatus,
    RefusalReason,
    StaffReason,
)
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.quote import Service
from app.features.parcels.domain.record import BookedVia
from app.features.parcels.domain.sealed_goods import SealedGoods
from app.features.parcels.domain.values import DestinationKind
from app.features.parcels.queries import ParcelDetail
from app.features.parcels.router.addresses import AddressItem
from app.shared.http.views import ReadView
from easylocker_rules.custody import HolderKind, ParcelState


class _Shown(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class OpeningHoursView(_Shown):
    weekday: int
    opens: str
    closes: str


class LocationView(_Shown):
    id: UUID
    kind: Literal["POINT", "LOCKER", "DESK", "HUB"]
    name: str
    area: str
    status: str
    accepts_parcels: bool
    opening_hours: list[OpeningHoursView]


class DestinationLabel(_Shown):
    kind: DestinationKind
    name: str | None


class DestinationView(DestinationLabel):
    location: LocationView | None
    address: AddressItem | None


class ParcelItem(_Shown):
    id: UUID
    version: int
    created_at: datetime
    tracking_number: str
    status: ParcelState
    recipient_name: str
    destination: DestinationLabel
    pay_on_delivery: Decimal
    pay_on_delivery_status: PayOnDeliveryStatus | None
    currency: str


CanUse = Annotated[
    bool,
    Field(
        description="Whether your organisation can book with pay on delivery now. False until its"
        " till is on file."
    ),
]
Status = Annotated[
    PayOnDeliveryStatus | None,
    Field(description="Null when nothing is to be paid on delivery."),
]


class ParcelPage(ReadView):
    items: list[ParcelItem]
    next_cursor: str | None
    pay_on_delivery_available: CanUse


class RecipientOnParcel(BaseModel):
    """Our own staff get neither the number nor the email here. With `contact_withheld`, a read of
    /parcels/{parcel_id}/recipient-contact gives them, and leaves a record."""

    name: str
    phone: str | None = Field(description="Null only when `contact_withheld` is set.")
    email: str | None = Field(
        description="Null when the parcel has none, or when `contact_withheld` is set."
    )
    contact_withheld: bool


class SizeView(BaseModel):
    length_mm: int
    width_mm: int
    height_mm: int
    weight_g: int


class PriceLineView(BaseModel):
    label: str
    amount: Decimal


class PriceView(BaseModel):
    currency: str
    total: Decimal
    lines: list[PriceLineView]


class PartyView(_Shown):
    """`person` is set only for someone of your own organisation."""

    kind: HolderKind
    organisation: str | None
    place: str | None
    person: str | None


class HandoffView(_Shown):
    """`unconfirmed` means only one side has reported it so far."""

    movement: str
    from_party: PartyView
    to_party: PartyView
    occurred_at: datetime
    recorded_at: datetime
    unconfirmed: bool
    on_paper: bool
    correction_id: UUID | None = Field(
        description="Set when no device reported this: two people of support wrote it down later."
    )


class LiabilityCap(BaseModel):
    """The most we pay when the parcel is lost or damaged, also when a higher value was declared."""

    amount: Decimal
    currency: str


class CarrierView(_Shown):
    """Show both, on the label too."""

    name: str
    licence_number: str


class ParcelView(ReadView):
    """`handoffs` holds the newest 100, oldest first."""

    id: UUID
    version: int
    created_at: datetime
    tracking_number: str
    status: ParcelState
    booked_via: BookedVia
    service: Service
    recipient: RecipientOnParcel
    size: SizeView
    contents: str
    declared_value: Decimal | None
    destination: DestinationView
    price: PriceView
    liability_cap: LiabilityCap | None = Field(
        description="As the quote said. Null on a parcel booked before this was kept."
    )
    carriers: list[CarrierView] = Field(
        description="Who carries it, and under which courier licence. Empty on a parcel booked"
        " before this was kept."
    )
    pay_on_delivery: Decimal
    pay_on_delivery_status: Status
    pay_on_delivery_available: CanUse
    pickup_area: str | None = Field(description="None on a parcel booked before it was stored.")
    drop_off_location_id: UUID | None
    contents_check_required: bool = Field(
        description="Whoever accepts the parcel must see the contents before it is sealed."
    )
    refused_goods_version: int | None
    sealed_goods: SealedGoods | None = Field(
        description="Why the recipient may not look inside before they pay. Null: they may."
    )
    is_discreet: bool = Field(
        description="The recipient reads who sent it and what it is only with the phone in hand."
    )
    refused_at: datetime | None = Field(
        description="The recipient did not take it. With a reason and without a doubt, it goes back"
        " by itself."
    )
    refusal_reason: RefusalReason | None
    buyer_may_object_until: datetime | None = Field(
        description="Somebody else wrote the refusal down, and the buyer was told that they can"
        " object until then. Nobody can send it back before."
    )
    refusal_in_doubt: bool = Field(
        description="Nobody knows yet whether it is true: the rider's phone did not show it, or the"
        " recipient denies it. It goes nowhere until our staff have decided."
    )
    failed_attempts: int
    uncounted_visits: int = Field(
        description="Visits to the door that failed and were not the recipient's doing: it was not"
        " safe, or they had paid and the seller did not answer. They use up no try."
    )
    pickup_deadline: datetime | None
    deadline_paused_since: datetime | None = Field(
        description="Set while the time to collect stands still, because the recipient says they"
        " paid and the seller has not answered."
    )
    delivered_at: datetime | None
    returned_at: datetime | None
    cancel_reason: CancelReason | None
    cancel_note: str | None
    handoffs: list[HandoffView]
    has_earlier_handoffs: bool
    can_cancel: bool
    can_request_return: bool
    on_hold: bool = Field(
        description="It does not move for now, and we do not say why. Its recipient loses no time"
        " by it. Our own staff find the reason at `/holds?parcel_id=`."
    )
    return_asked_by: Literal["SELLER", "OUR_STAFF"] | None = Field(
        description="Who asked for the way back. Empty when nobody did, as after a refusal."
    )
    return_staff_reason: StaffReason | None = Field(
        description="Why our own staff sent it back. After `SELLER_ASKED` a seller who did not ask"
        " says so with `POST /parcels/{parcel_id}/return/not-asked`."
    )


class RecipientContact(ReadView):
    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    phone: str
    email: str | None


class ParcelStanding(ReadView):
    """What changes when a seller cancels a parcel or asks for it back. Kept whole for a repeat,
    so it has nothing personal in it. Read the parcel for the rest."""

    id: UUID
    version: int
    tracking_number: str
    status: ParcelState
    cancel_reason: CancelReason | None
    can_cancel: bool
    can_request_return: bool


class BookingReceipt(ReadView):
    """Kept whole, so a repeated booking gets exactly the first answer. It has nothing personal
    in it for that reason."""

    id: UUID
    version: int
    created_at: datetime
    tracking_number: str
    status: ParcelState
    service: Service
    destination_kind: DestinationKind
    price: PriceView
    pay_on_delivery: Decimal
    pay_on_delivery_status: Status
    pay_on_delivery_available: CanUse
    pickup_area: str | None
    drop_off_location_id: UUID | None
    contents_check_required: bool
    declared_value: Decimal | None
    liability_cap: LiabilityCap | None
    carriers: list[CarrierView]


class PlaceView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    location_id: UUID
    kept_until: datetime


def parcel_answer(detail: ParcelDetail) -> dict[str, Any]:
    row = detail.row
    same = (
        "id version created_at tracking_number status booked_via service contents declared_value"
        " failed_attempts uncounted_visits pickup_deadline deadline_paused_since delivered_at"
        " returned_at"
        " cancel_reason cancel_note pickup_area drop_off_location_id"
        " contents_check_required refused_goods_version sealed_goods"
        " is_discreet"
    )
    return {
        **{name: getattr(row, name) for name in same.split()},
        "refused_at": row.door_refused_at,
        "refusal_reason": row.refusal_reason if row.door_refused_at else None,
        "refusal_in_doubt": row.door_refused_at is not None and row.refusal_in_doubt,
        "recipient": {
            "name": row.recipient_name,
            "phone": None if detail.contact_withheld else row.recipient_phone,
            "email": None if detail.contact_withheld else row.recipient_email,
            "contact_withheld": detail.contact_withheld,
        },
        "size": {name: getattr(row, name) for name in SizeView.model_fields},
        "destination": detail.destination,
        "price": {
            "currency": row.currency,
            "total": row.price_total,
            "lines": [
                {"label": line["label"], "amount": line["amount"]} for line in row.price_breakdown
            ],
        },
        "liability_cap": {"amount": row.liability_cap, "currency": row.currency}
        if row.liability_cap is not None
        else None,
        "pay_on_delivery": row.cod_expected,
        "pay_on_delivery_status": detail.pay_on_delivery_status,
        "pay_on_delivery_available": detail.pay_on_delivery_available,
        "carriers": detail.carriers,
        "handoffs": detail.handoffs,
        "has_earlier_handoffs": detail.has_earlier_handoffs,
        "can_cancel": detail.can_cancel,
        "can_request_return": detail.can_request_return,
        "on_hold": detail.on_hold,
        "return_asked_by": detail.planned_return.asked_by if detail.planned_return else None,
        "return_staff_reason": detail.planned_return.staff_reason
        if detail.planned_return
        else None,
        "buyer_may_object_until": detail.buyer_may_object_until,
    }


def booking_receipt(parcel: Parcel, *, takes_pay_on_delivery: bool) -> dict[str, Any]:
    record = parcel.record
    expects_payment = not record.expected_on_delivery.is_zero
    price, declared = record.price, record.contents.declared_value
    cap = price.liability_cap
    return {
        "id": record.id,
        "version": record.version,
        "created_at": record.booked_at,
        "tracking_number": record.tracking_number.value,
        "status": record.status,
        "service": record.service,
        "destination_kind": record.destination.kind,
        "price": {
            "currency": price.total.currency,
            "total": price.total.amount,
            "lines": [{"label": line.label, "amount": line.amount.amount} for line in price.lines],
        },
        "pay_on_delivery": record.expected_on_delivery.amount,
        "pay_on_delivery_status": "EXPECTED" if expects_payment else None,
        "pay_on_delivery_available": takes_pay_on_delivery,
        "pickup_area": record.acceptance.pickup_area,
        "drop_off_location_id": record.acceptance.drop_off_location_id,
        "contents_check_required": record.acceptance.contents_check_required,
        "declared_value": declared.amount if declared else None,
        "liability_cap": {"amount": cap.amount, "currency": cap.currency} if cap else None,
        "carriers": [
            {"name": one.name, "licence_number": one.licence_number}
            for one in dict.fromkeys(leg.licensee for leg in record.route.legs if leg.licensee)
        ],
    }
