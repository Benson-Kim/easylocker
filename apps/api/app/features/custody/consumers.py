from app.features.custody.wiring import CustodyPartners, alerts
from app.features.devices.events import DEVICE_KEY_LOST, DEVICE_REVOKED
from app.shared.consumers import Consumer, Message, PermanentFailure, Work


def custody_consumers(partners: CustodyPartners) -> list[Consumer]:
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

    return [
        Consumer("custody.key_lost", (DEVICE_KEY_LOST,), retire_grants),
        Consumer("custody.device_revoked", (DEVICE_REVOKED,), revoke_grants),
    ]
