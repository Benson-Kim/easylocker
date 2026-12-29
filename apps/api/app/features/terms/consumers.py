from app.features.terms.events import TERMS_PUBLISHED
from app.features.terms.wiring import tell_some_sellers
from app.shared.consumers import Consumer, Message, Work


def terms_consumers() -> list[Consumer]:
    def tell_sellers(message: Message, work: Work) -> None:
        last = None
        while True:
            with work.unit_of_work() as uow:
                last = tell_some_sellers(uow, last)
            if last is None:
                return

    return [Consumer("terms.tell_sellers", (TERMS_PUBLISHED,), tell_sellers)]
