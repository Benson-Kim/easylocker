from datetime import datetime

from app.features.custody.wiring import CustodyPartners, alerts
from app.features.devices.events import DEVICE_KEY_LOST, DEVICE_REVOKED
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
        Consumer("custody.device_revoked", (DEVICE_REVOKED,), revoke_grants),
    ]
