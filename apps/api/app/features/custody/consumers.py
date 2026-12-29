from datetime import datetime
from uuid import UUID

from app.features.custody.wiring import CustodyPartners, alerts, reviewers_who_left
from app.features.devices.events import (
    DEVICE_KEY_LOST,
    DEVICE_REACTIVATED,
    DEVICE_REVOKED,
    DEVICE_SUSPENDED,
)
from app.shared.access import Permission
from app.shared.consumers import Consumer, Message, PermanentFailure, Work
from app.shared.ports import Topic
from app.shared.standing import StillHold, nobody_known


def custody_consumers(
    partners: CustodyPartners,
    *,
    code_locked: Topic | None = None,
    not_told: Topic | None = None,
    number_asked: Topic | None = None,
    number_objected: Topic | None = None,
    given_to_earlier_number: Topic | None = None,
    role_ended: Topic | None = None,
    still_hold: StillHold = nobody_known,
) -> list[Consumer]:
    """The topics say so. Codes, messages and people belong to features that custody does not
    know."""

    def put_tasks_back(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a role that ended names its person")
        person_id = message.subject.id
        with work.unit_of_work() as uow:
            if not still_hold(uow.session, [person_id], Permission.CUSTODY_EXCEPTIONS_RESOLVE):
                reviewers_who_left(uow).put_down(person_id)

    def retire_grants(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a lost key names its device")
        payload = message.payload
        with work.unit_of_work() as uow:
            alerts(uow, partners).key_lost(
                message.subject.id,
                lost=payload["events_lost"],
                first=payload["first_lost"],
                last=payload["last_lost"],
            )

    def revoke_grants(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a revoked device is named")
        with work.unit_of_work() as uow:
            alerts(uow, partners).device_revoked(message.subject.id)

    def give_to_support(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a locked code names its parcel")
        with work.unit_of_work() as uow:
            alerts(uow, partners).code_locked(message.subject.id)

    def call_them(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a message that did not arrive names its parcel")
        kind, due_at = message.payload["kind"], datetime.fromisoformat(message.payload["due_at"])
        with work.unit_of_work() as uow:
            alerts(uow, partners).message_not_delivered(message.subject.id, kind, due_at)

    def look_at_number(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a change of a number names its parcel")
        with work.unit_of_work() as uow:
            alerts(uow, partners).number_change(
                message.subject.id,
                is_objected=number_objected is not None and message.topic == number_objected.name,
            )

    def find_out_who_has_it(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a parcel that was given out is named")
        with work.unit_of_work() as uow:
            alerts(uow, partners).given_to_earlier_number(message.subject.id)

    def hold(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a phone on hold is named")
        payload = message.payload
        with work.unit_of_work() as uow:
            alerts(uow, partners).phone_on_hold(
                message.subject.id,
                UUID(payload["person_id"]),
                UUID(payload["organisation_id"]),
                payload["reason"],
                codes_stop=payload["in_wrong_hands"],
                has_left=payload["reason"] == "LEFT",
            )

    def give_back(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a phone that works again is named")
        with work.unit_of_work() as uow:
            alerts(uow, partners).phone_back(message.subject.id)

    about_codes = (
        [Consumer("custody.code_locked", (code_locked,), give_to_support)] if code_locked else []
    )
    about_messages = (
        [Consumer("custody.message_not_delivered", (not_told,), call_them)] if not_told else []
    )
    numbers = tuple(topic for topic in (number_asked, number_objected) if topic)
    about_numbers = [Consumer("custody.number_change", numbers, look_at_number)] if numbers else []
    if given_to_earlier_number:
        name = "custody.given_to_earlier_number"
        about_numbers.append(Consumer(name, (given_to_earlier_number,), find_out_who_has_it))
    about_people = (
        [Consumer("custody.role_ended", (role_ended,), put_tasks_back)] if role_ended else []
    )
    return [
        *about_codes,
        *about_messages,
        *about_numbers,
        *about_people,
        Consumer("custody.key_lost", (DEVICE_KEY_LOST,), retire_grants),
        Consumer("custody.phone_on_hold", (DEVICE_SUSPENDED,), hold),
        Consumer("custody.phone_back", (DEVICE_REACTIVATED,), give_back),
        Consumer("custody.device_revoked", (DEVICE_REVOKED,), revoke_grants),
    ]
