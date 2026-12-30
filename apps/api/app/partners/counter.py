"""What a shop sees and says, joined from the parcels, their chain, their payments and staff's
tasks."""

from collections.abc import Collection, Mapping
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.counter.domain import CounterPlace, Said
from app.features.counter.queries import Collects, GoesTo, KnownParcel, LeavesWith, Owed, Whoever
from app.features.custody.queries import last_moves, searches_open, was_at
from app.features.custody.wiring import CustodyPartners, alerts
from app.features.identity.queries import organisation_names, person_card
from app.features.locations.queries import directory, is_within
from app.features.parcels.queries import ShopParcel, is_held_at, shop_parcels
from app.features.parcels.wiring import hold_parcel
from app.features.pay_on_delivery.queries import payments_of
from app.features.settings.queries import PICKUP_MINIMUM_NOTICE_HOURS, SqlSettingValues
from app.partners.buyers import collectors_for_the_counter
from app.shared.pagination import Page, PageRequest
from app.shared.scope import Scope
from app.shared.uow import UnitOfWork

RECEIVED = ("CONFIRMED", "WAIVED")
LONGEST_NAME = 40


class PlacesOfShops:
    def __init__(self, session: Session) -> None:
        self._session = session

    def is_within(self, scope: Scope, location_id: UUID) -> bool:
        return is_within(self._session, scope, location_id)


class ParcelsOnTheList:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def page(
        self, location_id: UUID, place: CounterPlace, request: PageRequest
    ) -> Page[KnownParcel]:
        is_expected = place is CounterPlace.EXPECTED
        found = shop_parcels(self._session, location_id, request, expected=is_expected)
        parcels = found.items
        ids = [parcel.id for parcel in parcels]
        stays = {} if is_expected else last_moves(self._session, ids)
        paid = payments_of(self._session, [item.id for item in parcels if item.cod_expected])
        names = self._names(parcels)
        riders = self._riders(parcels)
        collectors = {} if is_expected else self._collectors(location_id, parcels)
        places = {
            entry.id: entry.name
            for entry in directory(
                self._session,
                {item.destination_location_id for item in parcels if item.destination_location_id},
                self._now,
            )
        }

        def known(item: ShopParcel) -> KnownParcel:
            payment = paid.get(item.id)
            is_paid = payment is not None and payment.status.value in RECEIVED
            is_owed = item.cod_expected > 0 and not is_paid
            said_at = payment.said_paid_at if payment else None
            owed = Owed(item.cod_expected, item.currency, said_at)
            looks_inside = is_expected and item.contents_check_required
            return KnownParcel(
                id=item.id,
                created_at=item.created_at,
                tracking_number=item.tracking_number,
                first_name=_first(item.recipient_name),
                buyer_key=item.buyer_key,
                contents=item.contents if looks_inside else None,
                last_day=item.last_day if item.destination_location_id == location_id else None,
                is_evidence=item.status == "DISPUTED",
                is_sealed=item.is_sealed,
                pay_on_delivery=owed if is_owed else None,
                goes_to=_goes_to(item, location_id, names, places),
                leaves_with=None if is_expected else _leaves_with(item, names, riders),
                collector=collectors.get(item.id),
                stay_id=stays.get(item.id),
            )

        return Page([known(item) for item in parcels], found.next_cursor)

    def _names(self, parcels: Collection[ShopParcel]) -> Mapping[UUID, str]:
        wanted = {item.seller_id for item in parcels if item.is_going_back}
        wanted |= {item.next_leg[1] for item in parcels if item.next_leg and item.next_leg[1]}
        return organisation_names(self._session, wanted) if wanted else {}

    def _collectors(self, here: UUID, parcels: Collection[ShopParcel]) -> Mapping[UUID, Collects]:
        """Only where it is collected: a hub or a shop on the way has no use for the name."""
        ends_here = [item.id for item in parcels if item.destination_location_id == here]
        named = collectors_for_the_counter(self._session, ends_here)
        return {parcel_id: Collects(who.name, who.since) for parcel_id, who in named.items()}

    def _riders(self, parcels: Collection[ShopParcel]) -> Mapping[UUID, Whoever]:
        ids = {item.next_leg[0] for item in parcels if item.next_leg and item.next_leg[0]}
        cards = [(rider_id, person_card(self._session, rider_id)) for rider_id in ids]
        return {rider_id: Whoever(rider_id, _first(card.name)) for rider_id, card in cards if card}


def _first(name: str) -> str:
    return (name.split() or [""])[0][:LONGEST_NAME]


def _goes_to(
    item: ShopParcel, here: UUID, names: Mapping[UUID, str], places: Mapping[UUID, str]
) -> GoesTo | None:
    if item.is_going_back:
        return GoesTo("SELLER", names.get(item.seller_id))
    if item.destination_kind == "DOOR":
        return GoesTo("DOOR", item.destination_area)
    if item.destination_location_id == here or item.destination_location_id is None:
        return None
    name = places.get(item.destination_location_id)
    return GoesTo("LOCKER" if item.destination_kind == "LOCKER" else "POINT", name)


def _leaves_with(
    item: ShopParcel, names: Mapping[UUID, str], riders: Mapping[UUID, Whoever]
) -> LeavesWith | None:
    if item.next_leg is None or item.next_leg == (None, None):
        return None
    rider_id, carrier_id = item.next_leg
    return LeavesWith(
        riders.get(rider_id) if rider_id else None, names.get(carrier_id) if carrier_id else None
    )


class ParcelsOnTheShelf:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow
        self._session = uow.session

    def stay_of(self, location_id: UUID, parcel_id: UUID) -> UUID | None:
        if hold_parcel(self._uow, parcel_id) is None:
            return None
        if not is_held_at(self._session, parcel_id, location_id):
            return None
        return last_moves(self._session, [parcel_id]).get(parcel_id)

    def was_at(self, location_id: UUID, parcel_id: UUID) -> bool:
        held = hold_parcel(self._uow, parcel_id)
        return held is not None and was_at(self._session, parcel_id, location_id)

    def leave_time_to_collect(self, parcel_id: UUID) -> None:
        held, now = hold_parcel(self._uow, parcel_id), self._uow.context.now()
        hours = SqlSettingValues(self._session).value(PICKUP_MINIMUM_NOTICE_HOURS, now)
        if held is not None:
            held.leave_time_to_collect(timedelta(hours=hours))


class CasesOfStaff:
    def __init__(self, uow: UnitOfWork, partners: CustodyPartners) -> None:
        self._alerts = alerts(uow, partners)

    def give_to_staff(self, parcel_id: UUID, what: Said) -> UUID:
        return self._alerts.said_at_shop(parcel_id, what.value, is_missing=what is Said.NOT_FOUND)

    def end_search(self, parcel_id: UUID) -> None:
        self._alerts.found_at_shop(parcel_id)


class SearchesOfStaff:
    def __init__(self, session: Session) -> None:
        self._session = session

    def of(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, UUID]:
        return searches_open(self._session, parcel_ids)
