from app.features.claims.events import CLAIM_PAYABLE
from app.features.identity.wiring import TellAboutClaims
from app.shared.consumers import Consumer, Message, Work


def claim_consumers() -> list[Consumer]:
    def tell_who_pays(message: Message, work: Work) -> None:
        with work.unit_of_work() as uow:
            TellAboutClaims(uow).tell_who_decides()

    return [Consumer("claims.tell_who_pays", (CLAIM_PAYABLE,), tell_who_pays)]
