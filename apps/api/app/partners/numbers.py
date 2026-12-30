"""What a change of a recipient's number asks of parcels, codes, people and messages."""

from collections.abc import Callable, Collection
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.features.access_grants.wiring import AccessGrantTools, issuing
from app.features.approvals.commands import ApprovalKind
from app.features.approvals.wiring import approvals_in_use
from app.features.identity.queries import phones_of_people, staff_hold, works_with_parcels
from app.features.messages.domain.message import MessageStatus
from app.features.messages.queries import what_became_of
from app.features.messages.wiring import quiet_hours
from app.features.number_changes.ports import ChangingParcel, Heard
from app.features.parcels.domain.transitions import ALLOWED_STATES
from app.features.parcels.wiring import give_another_phone, held_for_its_number
from app.features.settings.queries import RECIPIENTS_NUMBER_WAIT_MINUTES, SqlSettingValues
from app.partners.messages import heard_late, number_will_change_key
from app.shared.open_hours import open_time_from
from app.shared.scope import Scope
from app.shared.uow import UnitOfWork

NO_NEWS_YET = (MessageStatus.WAITING, MessageStatus.ACCEPTED)


class NumbersOfParcels:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def hold(self, scope: Scope, parcel_id: UUID) -> ChangingParcel | None:
        parcel = held_for_its_number(self._uow, scope, parcel_id)
        if parcel is None:
            return None
        record = parcel.record
        possible = parcel.status in ALLOWED_STATES["change_recipient_phone"]
        goes_back = record.route.open_return_leg is not None
        is_with_the_seller = parcel.status in ALLOWED_STATES["correct_recipient_phone"]
        return ChangingParcel(
            id=parcel_id,
            seller_id=UUID(record.seller_organisation_id),
            phone=record.recipient.phone.e164,
            is_with_the_seller=is_with_the_seller,
            may_change=possible and not goes_back and parcel.status != "OUT_FOR_DELIVERY",
            is_over=goes_back or not (possible or is_with_the_seller),
            was_delivered=parcel.status == "DELIVERED",
        )

    def change_phone(self, parcel_id: UUID, phone: str) -> None:
        """Whoever has the new number hears of the parcel only now, so they get the shortest
        notice from now."""
        give_another_phone(self._uow, parcel_id, phone)
        heard_late(self._uow, parcel_id)


class PeopleWithPhones:
    def __init__(self, uow: UnitOfWork) -> None:
        self._session = uow.session

    def has_part_in(self, phone: str, seller_id: UUID) -> bool:
        return works_with_parcels(self._session, phone, seller_id)

    def phones_of(self, people: Collection[UUID]) -> Collection[str]:
        return phones_of_people(self._session, people)


class ApprovedNumbers:
    def __init__(self, uow: UnitOfWork) -> None:
        self._approvals = approvals_in_use(uow, staff_hold)

    def agreed(self, change_id: UUID, approval_id: UUID) -> tuple[UUID, UUID]:
        return self._approvals.use(approval_id, ApprovalKind.CHANGE_RECIPIENT_PHONE, change_id)


class CodesOfNumbers:
    def __init__(self, uow: UnitOfWork, tools: Callable[[], AccessGrantTools]) -> None:
        self._uow = uow
        self._tools = tools

    def follow(self, parcel_id: UUID) -> None:
        issuing(self._uow, self._tools()).follow(parcel_id)


class ToldPhones:
    def __init__(self, session: Session) -> None:
        self._session = session

    def heard(self, change_id: UUID) -> Heard:
        status = what_became_of(self._session, number_will_change_key(change_id))
        if status is None or status in NO_NEWS_YET:
            return "on_its_way"
        return "reached" if status is MessageStatus.DELIVERED else "not_reached"


class WaitOfNumbers:
    def __init__(self, session: Session) -> None:
        self._session = session

    def until(self, now: datetime) -> datetime:
        minutes = SqlSettingValues(self._session).value(RECIPIENTS_NUMBER_WAIT_MINUTES, now)
        quiet = quiet_hours(self._session, now)
        return open_time_from(now, minutes, opens=quiet.ends, closes=quiet.starts, zone=quiet.zone)
