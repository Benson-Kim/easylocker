from app.features.holds.events import HOLD_OVERDUE
from app.features.identity.wiring import tell_hold_overdue
from app.shared.consumers import Consumer, Message, Work


def hold_consumers() -> list[Consumer]:
    def tell_somebody(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            tell_hold_overdue(uow)

    return [Consumer("holds.tell_overdue", (HOLD_OVERDUE,), tell_somebody)]
