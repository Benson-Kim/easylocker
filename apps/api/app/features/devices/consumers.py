from uuid import UUID

from app.features.devices.events import DEVICE_SUSPENDED
from app.features.devices.wiring import ending_work
from app.features.identity.events import ROLE_ENDED
from app.features.identity.wiring import tell_phone_on_hold
from app.shared.consumers import Consumer, Message, PermanentFailure, Work


def device_consumers() -> list[Consumer]:
    def stop_phones(message: Message, work: Work) -> None:
        if message.subject is None:
            raise PermanentFailure("a role that ended names its person")
        organisation_id = UUID(message.payload["organisation_id"])
        with work.unit_of_work() as uow:
            ending_work(uow).work_ended(message.subject.id, organisation_id)

    def tell_person(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            tell_phone_on_hold(uow, UUID(message.payload["person_id"]))

    return [
        Consumer("devices.role_ended", (ROLE_ENDED,), stop_phones),
        Consumer("devices.tell_phone_on_hold", (DEVICE_SUSPENDED,), tell_person),
    ]
