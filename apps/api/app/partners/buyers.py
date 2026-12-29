"""What the pages for people without an account show, put together from what other features know."""

from collections.abc import Callable
from datetime import datetime
from typing import cast
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.queries import locked_since, recipient_code
from app.features.access_grants.wiring import AccessGrantTools, asking_again
from app.features.buyers.domain.code_state import Code, LastMessage
from app.features.buyers.domain.story import Happening, Spot
from app.features.buyers.domain.waiting import DAYS_SHOWN, NEWS_IS_OLD_AFTER, Place, PlaceDay
from app.features.buyers.ports import Door, Payment, SeenParcel
from app.features.custody.queries import is_arrival_in_doubt
from app.features.devices.queries import place_last_heard_of
from app.features.identity.queries import organisation_names
from app.features.locations.queries import (
    DirectoryEntry,
    directory,
    opening_days,
    out_since,
    was_open_for,
)
from app.features.messages.queries import last_code_message, nothing_gets_out_since, refusal_notice
from app.features.messages.wiring import ExpectedDay, expected_day
from app.features.parcels.queries import (
    AddressCard,
    ParcelNews,
    RecipientParcel,
    parcel_for_its_recipient,
    parcels_to_tell_about,
    phones_corrected_at,
    refusal_of,
)
from app.features.pay_on_delivery.domain.record import CodStatus
from app.features.pay_on_delivery.queries import payments_of
from app.shared.errors import NotFound
from app.shared.uow import UnitOfWork
from easylocker_rules.custody import ParcelState

ON_ITS_WAY = ("IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY")
THERE = ("AT_POINT", "IN_LOCKER")
ARRIVED = ("ParcelAtPoint", "ParcelInLocker")
NOTHING_LEAVES = "FAULT"
PAYMENTS: dict[CodStatus, Payment] = {
    CodStatus.CLAIMED_PAID: "said_paid",
    CodStatus.CONFIRMED: "settled",
    CodStatus.WAIVED: "settled",
}


class ParcelsOfBuyers:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def parcel(self, parcel_id: UUID) -> SeenParcel:
        session = self._session
        found = parcel_for_its_recipient(session, parcel_id)
        if found is None:
            raise NotFound("Parcel not found.")
        places = self._places(found)
        paid = payments_of(session, [parcel_id]).get(parcel_id)
        payment: Payment = "nothing"
        if found.pay_on_delivery:
            payment = PAYMENTS.get(paid.status, "to_pay") if paid else "to_pay"
        here = places.get(found.location_id) if found.location_id else None
        expected = self._expected(parcel_id, found)
        refusal = refusal_of(session, parcel_id)
        notice = refusal_notice(session, parcel_id, refusal.refused_at) if refusal else None
        return SeenParcel(
            number=found.tracking_number,
            seller=organisation_names(session, [found.seller_id]).get(found.seller_id, ""),
            contents=found.contents,
            status=cast(ParcelState, found.status),
            goes_back=found.goes_back,
            is_in_doubt=found.status in THERE and is_arrival_in_doubt(session, parcel_id),
            is_code_locked=locked_since(session, parcel_id) is not None,
            place=self._place(here, found) if here else None,
            door=_door(found.address) if found.address else None,
            amount=found.pay_on_delivery,
            currency=found.currency,
            payment=payment,
            sealed_goods=found.sealed_goods,
            deadline=found.pickup_deadline if found.status in THERE else None,
            time_stands_still_since=found.time_stands_still_since,
            expected_on=expected.day if expected else None,
            is_late=expected.is_late if expected else False,
            refusal_reason=found.refusal_reason,
            refusal_in_doubt=refusal is not None and refusal.in_doubt,
            object_until=notice.object_until if notice else None,
            news=[_happening(item, places) for item in found.news],
            has_earlier_news=found.has_earlier_news,
        )

    def phone_corrected_at(self, parcel_id: UUID) -> datetime | None:
        return phones_corrected_at(self._session, [parcel_id]).get(parcel_id)

    def code(self, parcel_id: UUID) -> Code:
        found = recipient_code(self._session, parcel_id, self._now)
        parcel = parcels_to_tell_about(self._session, [parcel_id])[parcel_id]
        is_coming = parcel.is_with_the_seller or parcel.is_on_its_way
        return Code(
            status="to_come" if found.status == "none" and is_coming else found.status,
            was_told=found.was_told,
            is_another=found.is_another,
            is_for_a_place=parcel.destination_location_id is not None,
        )

    def last_code_message(self, parcel_id: UUID, since: datetime) -> LastMessage | None:
        found = last_code_message(self._session, parcel_id, since)
        if found is None:
            return None
        return LastMessage(found.sent_at, found.outcome)

    def no_message_leaves_since(self) -> datetime | None:
        return nothing_gets_out_since(self._session)

    def _places(self, found: RecipientParcel) -> dict[UUID, DirectoryEntry]:
        wanted = {item.place for item in found.news} | {found.location_id}
        ids = [place for place in wanted if place is not None]
        return {entry.id: entry for entry in directory(self._session, ids, self._now)}

    def _place(self, entry: DirectoryEntry, found: RecipientParcel) -> Place:
        now, heard = self._now, place_last_heard_of(self._session, entry.id)
        since = out_since(self._session, entry.id)
        arrived = max((item.at for item in found.news if item.type in ARRIVED), default=None)
        return Place(
            name=entry.name,
            area=entry.area,
            landmark=entry.landmark,
            days=[
                PlaceDay(day.on, day.hours, day.is_unusual)
                for day in opening_days(entry, now, DAYS_SHOWN)
            ],
            gives_out=entry.status.upper() != NOTHING_LEAVES,
            out_since=max(since, arrived) if since and arrived else since,
            last_heard_at=heard,
            is_silent=heard is not None and was_open_for(entry, heard, NEWS_IS_OLD_AFTER, now),
        )

    def _expected(self, parcel_id: UUID, found: RecipientParcel) -> ExpectedDay | None:
        left_at = min(
            (item.at for item in found.news if item.type == "ParcelCollected"), default=None
        )
        if left_at is None or found.goes_back or found.status not in ON_ITS_WAY:
            return None
        is_out = found.status == "OUT_FOR_DELIVERY"
        return expected_day(self._session, parcel_id, left_at, self._now, is_out=is_out)


def _door(address: AddressCard) -> Door:
    return Door(address.area, ", ".join(filter(None, (address.landmark, address.text))))


def _happening(item: ParcelNews, places: dict[UUID, DirectoryEntry]) -> Happening:
    entry = places.get(item.place) if item.place else None
    spot = Spot(entry.name, entry.area) if entry else None
    return Happening(
        item.type, item.at, item.from_status, spot, item.reason, is_confirmed=not item.unconfirmed
    )


class CodesForBuyers:
    def __init__(self, uow: UnitOfWork, tools: AccessGrantTools) -> None:
        self._asking = asking_again(uow, tools)

    def send_again(self, parcel_id: UUID, count: Callable[[], None]) -> None:
        self._asking.send_again(parcel_id, count)
