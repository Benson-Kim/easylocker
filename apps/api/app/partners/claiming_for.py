"""What claims need to know of parcels, and how a parcel ends with one."""

from collections.abc import Collection, Mapping, Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.capacity.wiring import capacity_commands
from app.features.claims.domain.claim import AtBooking
from app.features.claims.ports import Answering, ClaimedParcel
from app.features.claims.wiring import ClaimPartners
from app.features.custody.queries import objection_is_open, recorded_after_the_end
from app.features.parcels.commands.refusals import telling_the_person
from app.features.parcels.domain.facts import ApprovedClaim
from app.features.parcels.queries import (
    hold_on,
    last_hand_off_at,
    on_hold_among,
    parcel_labels,
    parcel_shown,
    sent_to_same_number,
    without_hand_off_since,
)
from app.features.parcels.wiring import journal, parcels
from app.features.terms.queries import terms_at
from app.partners.own_parcels import is_own_parcel
from app.shared.scope import Scope
from app.shared.uow import UnitOfWork
from easylocker_rules.custody import TERMINAL_STATES

EVERYWHERE = Scope.all_organisations()


class ParcelsOfClaims:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow
        self._session = uow.session

    def find(self, parcel_id: UUID, seller_id: UUID | None = None) -> ClaimedParcel | None:
        parcel = parcels(self._uow).get_for_custody(parcel_id)
        if parcel is None:
            return None
        record = parcel.record
        owner = UUID(record.seller_organisation_id)
        if seller_id is not None and owner != seller_id:
            return None
        price = record.price
        declared = record.contents.declared_value
        has_ended = parcel.status in TERMINAL_STATES
        delivery = record.delivery
        shown = parcel_shown(self._session, parcel_id)
        return ClaimedParcel(
            id=parcel_id,
            seller_id=owner,
            tracking_number=record.tracking_number.value,
            booked=AtBooking(
                declared.amount if declared else None,
                price.liability_cap.amount if price.liability_cap else None,
                price.total.amount,
                price.total.currency,
                terms_at(self._session, record.booked_at),
                record.contents.sealed_goods is not None,
            ),
            status=parcel.status,
            is_with_us=not has_ended and not parcel.awaits_handover,
            was_with_us=not parcel.awaits_handover and parcel.status != "CANCELLED",
            ended_at=(delivery.delivered_at if delivery else shown.changed_at)
            if has_ended
            else None,
            last_record_at=last_hand_off_at(self._session, parcel_id) or record.booked_at,
            recipient_phone=record.recipient.phone.e164,
        )

    def give_up(self, parcel_id: UUID, claim_id: UUID, *, is_lost: bool) -> None:
        saved = parcels(self._uow)
        parcel = saved.get_for_custody(parcel_id)
        if parcel is None or parcel.status in TERMINAL_STATES:
            return
        with telling_the_person():
            decided = ApprovedClaim(str(claim_id), "LOST" if is_lost else "DAMAGED")
            parcel.decide_claim(decided, self._uow.context.now())
        saved.save(parcel)
        capacity_commands(self._uow).release(parcel_id)
        journal(self._uow).record("parcel.given_up", parcel, cause_id=claim_id)

    def is_in_doubt(self, parcel_id: UUID) -> bool:
        return is_in_doubt(self._session, parcel_id)

    def seen_again(self, after: UUID | None, limit: int) -> Sequence[tuple[UUID, datetime]]:
        return recorded_after_the_end(self._session, after, limit)

    def without_record_since(
        self, moment: datetime, after: UUID | None, limit: int
    ) -> Sequence[UUID]:
        return without_hand_off_since(self._session, moment, after, limit)


class ParcelsShownWithClaims:
    def __init__(self, session: Session) -> None:
        self._session = session

    def numbers(self, parcel_ids: Collection[UUID]) -> Mapping[UUID, str]:
        found = parcel_labels(self._session, EVERYWHERE, parcel_ids)
        return {parcel_id: label.tracking_number for parcel_id, label in found.items()}

    def who_answers(self, parcel_id: UUID) -> Answering:
        if objection_is_open(self._session, parcel_id):
            return Answering(None, None, is_disputed=True)
        holder = parcel_shown(self._session, parcel_id).answers
        return Answering(holder.kind, UUID(holder.id), is_disputed=False)

    def is_in_doubt(self, parcel_id: UUID) -> bool:
        return is_in_doubt(self._session, parcel_id)

    def last_record_at(self, parcel_id: UUID) -> datetime | None:
        return last_hand_off_at(self._session, parcel_id)

    def of_same_recipient(self, parcel_id: UUID, since: datetime) -> Collection[UUID]:
        return sent_to_same_number(self._session, parcel_id, since)


def is_in_doubt(session: Session, parcel_id: UUID) -> bool:
    if hold_on(session, parcel_id) is not None or objection_is_open(session, parcel_id):
        return True
    was_lost = parcel_shown(session, parcel_id).status == "LOST"
    return was_lost and bool(recorded_after_the_end(session, parcel_id=parcel_id))


CLAIM_PARTNERS = ClaimPartners(
    parcels=ParcelsOfClaims,
    shown=ParcelsShownWithClaims,
    on_hold=on_hold_among,
    is_own=is_own_parcel,
)
