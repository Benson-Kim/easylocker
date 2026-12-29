"""Keeps what a rider's phone tells of a stop, beside what the parcel makes of it."""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.custody.domain.log import from_ms
from app.features.custody.domain.positions import KeptPosition
from app.features.custody.ports import ToldVisit
from app.features.locations.queries import map_place_of
from app.features.parcels.domain.errors import RefusedError
from app.features.parcels.domain.record import ParcelRecord
from app.features.parcels.queries import pin_of, where_it_goes
from app.features.parcels.wiring import journal, parcels
from app.features.visits.commands import MadeVisit, Place, Stop, Tries, Whose, metres_between
from app.features.visits.wiring import recording
from app.shared.uow import UnitOfWork
from easylocker_rules import VisitFacts

DEGREE = 10_000_000


class KeptVisits:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow
        self._recording = recording(uow, DoorsOfParcels(uow))

    def is_with_another(self, parcel_id: UUID, visit: ToldVisit, between: timedelta) -> bool:
        return self._recording.is_with_another(parcel_id, visit.ended_at, between)

    def keep(
        self, visit: ToldVisit, before: ParcelRecord, after: ParcelRecord | None, *, said_paid: bool
    ) -> bool:
        if visit.rider_id is None:
            return False
        whose = Whose(
            UUID(before.id),
            UUID(before.seller_organisation_id),
            visit.rider_id,
            visit.organisation_id,
        )
        door = self._meant_for(before)
        kept = self._recording.record(
            MadeVisit(
                visit.event_id,
                whose,
                _stop(visit),
                _tries(before, after),
                said_paid,
                seen_at=_seen_at(visit.position),
                meant_for=door,
                after_hand_on=visit.after_hand_on,
            )
        )
        nobody_could_measure = door is None
        return kept.shows_who_was_there and (nobody_could_measure or visit.position is not None)

    def _meant_for(self, record: ParcelRecord) -> Place | None:
        place = record.destination.place
        return _on_the_map(self._uow.session, place.kind == "ADDRESS", UUID(place.id))


class DoorsOfParcels:
    def __init__(self, uow: UnitOfWork) -> None:
        self._session = uow.session

    def metres_between(self, parcel_id: UUID, other_id: UUID) -> int | None:
        goes_to = where_it_goes(self._session, (parcel_id, other_id))
        one, other = goes_to.get(parcel_id), goes_to.get(other_id)
        if one is None or other is None:
            return None
        if one == other:
            return 0
        here, there = _on_the_map(self._session, *one), _on_the_map(self._session, *other)
        return metres_between(here, there) if here and there else None


class TriesOfParcels:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def hold(self, parcel_id: UUID) -> None:
        parcels(self._uow).get_for_custody(parcel_id)

    def give_a_try_back(self, parcel_id: UUID, visit_id: UUID) -> None:
        saved = parcels(self._uow)
        parcel = saved.get_for_custody(parcel_id)
        if parcel is None:
            return
        try:
            parcel.give_a_try_back(self._uow.context.now())
        except RefusedError:
            return
        saved.save(parcel)
        journal(self._uow).record("parcel.try_given_back", parcel, cause_id=visit_id)


def _on_the_map(session: Session, is_address: bool, place_id: UUID) -> Place | None:
    found = (pin_of if is_address else map_place_of)(session, place_id)
    return Place(*found) if found else None


def _tries(before: ParcelRecord, after: ParcelRecord | None) -> Tries:
    if after is None:
        return Tries.NOT_COUNTED
    if after.failed_attempts > before.failed_attempts:
        return Tries.USED
    return Tries.KEPT if after.uncounted_visits > before.uncounted_visits else Tries.SAME_VISIT


def _stop(visit: ToldVisit) -> Stop:
    told = visit.told
    if told is None:
        return Stop(visit.reason, visit.ended_at)
    position = visit.position
    return Stop(
        reason=visit.reason,
        ended_at=visit.ended_at,
        visit_id=UUID(told["id"]),
        arrived_at=_moment(told["arrived_at_ms"]),
        left_because=told["left_because"],
        facts=VisitFacts(
            waited_ms=told["waited_ms"],
            calls=len(told["calls"]),
            has_number=told["has_number"],
            distance_m=told["distance_to_place_m"],
            accuracy_m=position.accuracy_m if position else None,
            met=told.get("met", False),
        ),
        calls=tuple(told["calls"]),
        evidence=tuple(told["evidence_refs"]),
    )


def _moment(at_ms: int) -> datetime | None:
    try:
        return from_ms(at_ms)
    except OverflowError:
        return None


def _seen_at(position: KeptPosition | None) -> Place | None:
    if position is None:
        return None
    return Place(position.lat_e7 / DEGREE, position.lon_e7 / DEGREE)
