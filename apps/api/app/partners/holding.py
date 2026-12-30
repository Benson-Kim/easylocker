"""What a hold can cover, by the names staff know it by, and how a parcel leaves through one."""

from collections.abc import Collection, Mapping
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.capacity.wiring import capacity_commands
from app.features.holds.queries import Held
from app.features.holds.wiring import HoldPartners, HoldScope, SubjectCard
from app.features.identity.queries import (
    organisation_names,
    seller_standing,
    sellers_and_numbers_of,
)
from app.features.locations.queries import directory
from app.features.parcels.commands.refusals import telling_the_person
from app.features.parcels.queries import held_since, parcel_as_held, parcel_labels
from app.features.parcels.wiring import journal, parcels
from app.partners.own_parcels import is_own_parcel
from app.shared.errors import NotFound
from app.shared.ports import Subject
from app.shared.scope import Scope
from app.shared.uow import UnitOfWork
from easylocker_rules import Holder
from easylocker_rules.custody import TERMINAL_STATES

EVERYWHERE = Scope.all_organisations()


class HoldsNow:
    def __init__(self, session: Session) -> None:
        self._session = session

    def since(self, parcel_id: UUID, giver: Holder) -> datetime | None:
        return held_since(self._session, parcel_id, giver)


class SubjectsOfHolds:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def hold(self, scope: HoldScope, subject_id: UUID) -> SubjectCard | None:
        if scope is HoldScope.PARCEL:
            return self._parcel(subject_id)
        labels = LabelsOfSubjects(self._uow.session, self._uow.context.now())
        name = labels.of([(scope, subject_id)]).get(subject_id)
        return SubjectCard(subject_id, name) if name else None

    def is_own(self, scope: HoldScope, subject_id: UUID, person_id: UUID) -> bool:
        if scope is HoldScope.SELLER:
            sellers, _ = sellers_and_numbers_of(self._uow.session, [person_id])
            return subject_id in sellers
        about = Subject("parcel", subject_id)
        is_parcel = scope is HoldScope.PARCEL
        return is_parcel and is_own_parcel(self._uow.session, about, [person_id])

    def _parcel(self, parcel_id: UUID) -> SubjectCard | None:
        parcel = parcels(self._uow).get_for_custody(parcel_id)
        if parcel is None:
            return None
        holder = parcel.holder
        return SubjectCard(
            parcel_id,
            parcel.record.tracking_number.value,
            has_ended=parcel.status in TERMINAL_STATES,
            is_with_us=not parcel.awaits_handover,
            with_person=UUID(holder.id) if holder.kind == "RIDER" else None,
        )

    def end_with_authority(self, parcel_id: UUID, hold_id: UUID) -> None:
        saved = parcels(self._uow)
        parcel = saved.get_for_custody(parcel_id)
        if parcel is None:
            raise NotFound("Parcel not found.")
        with telling_the_person():
            parcel.seize(str(hold_id), self._uow.context.now())
        saved.save(parcel)
        capacity_commands(self._uow).release(parcel_id)
        journal(self._uow).record("parcel.seized", parcel, cause_id=hold_id)


class LabelsOfSubjects:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def of(self, subjects: Collection[tuple[HoldScope, UUID]]) -> Mapping[UUID, str]:
        session = self._session
        by_scope: dict[HoldScope, list[UUID]] = {scope: [] for scope in HoldScope}
        for scope, subject_id in subjects:
            by_scope[scope].append(subject_id)
        sellers = [
            seller_id
            for seller_id in by_scope[HoldScope.SELLER]
            if seller_standing(session, seller_id) is not None
        ]
        places = directory(session, by_scope[HoldScope.PLACE], self._now)
        numbers = parcel_labels(session, EVERYWHERE, by_scope[HoldScope.PARCEL])
        return {
            **{parcel_id: label.tracking_number for parcel_id, label in numbers.items()},
            **organisation_names(session, sellers),
            **{place.id: place.name for place in places},
        }

    def parcel(self, parcel_id: UUID) -> Held | None:
        return parcel_as_held(self._session, parcel_id)


HOLD_PARTNERS = HoldPartners(subjects=SubjectsOfHolds, labels=LabelsOfSubjects)
