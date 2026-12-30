from uuid import UUID

from app.features.identity.wiring import tell_terms_change
from app.features.locations.events import TERMS_WILL_CHANGE
from app.shared.consumers import Consumer, Message, Work


def location_consumers() -> list[Consumer]:
    def tell_host(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            tell_terms_change(uow, UUID(message.payload["organisation_id"]))

    return [Consumer("locations.tell_terms_change", (TERMS_WILL_CHANGE,), tell_host)]
