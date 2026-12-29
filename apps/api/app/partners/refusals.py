"""When a recipient has had their time to say that they did not refuse a parcel, joined from the
parcel, the message about it and the hours in which support answers."""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.custody.wiring import (
    CustodyPartners,
    ask_about_a_refusal,
    refusal_denials,
)
from app.features.messages.queries import refusal_notice
from app.features.messages.wiring import contact_now
from app.features.parcels.ports import Objection
from app.features.parcels.queries import phones_corrected_at
from app.features.settings.queries import DELIVERY_REFUSED_GOES_BACK_MINUTES, SqlSettingValues
from app.shared.uow import UnitOfWork


def time_to_object(session: Session, start: datetime, now: datetime) -> datetime:
    wait = SqlSettingValues(session).value(DELIVERY_REFUSED_GOES_BACK_MINUTES, now)
    return contact_now(session, now).hours.after(start, timedelta(minutes=wait))


class AnswersOfRecipients:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def of(self, parcel_id: UUID, refused_at: datetime) -> Objection:
        """A message that arrived later than expected starts the time again. One that nobody
        reported on did not arrive as far as anybody knows."""
        corrected_at = phones_corrected_at(self._session, [parcel_id]).get(parcel_id)
        if corrected_at is not None and corrected_at >= refused_at:
            return Objection("NOT_TOLD")
        notice = refusal_notice(self._session, parcel_id, refused_at)
        if notice is not None and notice.state == "failed":
            return Objection("NOT_TOLD")
        promised = notice.object_until if notice else None
        started_at = (notice.delivered_at or notice.due_at) if notice else refused_at
        until = max(filter(None, (promised, self._until(started_at))))
        if self._now < until or (notice is not None and notice.state == "sent"):
            return Objection("NOT_YET", max(until, self._now))
        arrived = notice is not None and notice.state == "arrived"
        return Objection("AGREED" if arrived else "NOT_TOLD", until)

    def _until(self, start: datetime) -> datetime:
        return time_to_object(self._session, start, self._now)


class DoubtsAboutRefusals:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def ask_a_person(self, parcel_id: UUID) -> None:
        ask_about_a_refusal(self._uow, parcel_id)


class DenialsOfBuyers:
    def __init__(self, uow: UnitOfWork, custody: CustodyPartners) -> None:
        self._denials = refusal_denials(uow, custody)

    def deny(self, parcel_id: UUID) -> None:
        self._denials.denied(parcel_id)
