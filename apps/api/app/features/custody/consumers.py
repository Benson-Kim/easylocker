from datetime import datetime
from uuid import UUID

from app.features.custody.wiring import CustodyPartners, alerts
from app.features.devices.events import (
    DEVICE_KEY_LOST,
    DEVICE_REACTIVATED,
    DEVICE_REVOKED,
    DEVICE_SUSPENDED,
)
from app.shared.consumers import Consumer, Message, PermanentFailure, Work
from app.shared.ports import Topic


def custody_consumers(
    partners: CustodyPartners,
    *,
    code_locked: Topic | None = None,
    not_told: Topic | None = None,
) -> list[Consumer]:
    """The topics that say so. Codes and messages belong to features custody does not know."""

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
    return [
        *about_codes,
        *about_messages,
        Consumer("custody.key_lost", (DEVICE_KEY_LOST,), retire_grants),
        Consumer("custody.phone_on_hold", (DEVICE_SUSPENDED,), hold),
        Consumer("custody.phone_back", (DEVICE_REACTIVATED,), give_back),
        Consumer("custody.device_revoked", (DEVICE_REVOKED,), revoke_grants),
    ]
