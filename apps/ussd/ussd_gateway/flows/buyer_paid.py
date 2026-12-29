"""The seller says whether the money came. A click on the web does the same."""

from collections.abc import Callable, Mapping
from uuid import UUID

from app.features.identity.queries import sellers_people_at
from app.features.pay_on_delivery.commands.answering import Answer
from app.features.pay_on_delivery.domain.record import CodStatus, ConfirmedBy
from app.features.pay_on_delivery.queries import PaymentCard
from app.features.pay_on_delivery.wiring import answering, pay_on_delivery_queries
from app.features.settings.queries import PHONE_MENU_TAKES_PAYMENT_ANSWERS
from app.partners.messages import money_in_words, tell_answered_by_menu
from app.shared.access import Permission
from app.shared.errors import Conflict
from app.shared.pagination import PageRequest
from app.shared.request_context import Actor
from ussd_gateway.turn import NotAChoiceError, Shown, Turn, chosen
from ussd_gateway.words import Extra, Line

WHICH, SURE = "paid.which", "paid.sure"
LISTED = 4
DIGITS = 5
CAME, DID_NOT_COME = "1", "2"


def _people(turn: Turn) -> list[Actor]:
    """Asked again with each step: a role can end between two of them."""
    return sellers_people_at(
        turn.uow.session, turn.phone.reveal(), Permission.PAY_ON_DELIVERY_ANSWER
    )


def is_offered(turn: Turn) -> bool:
    return bool(_people(turn))


def _amount(card: PaymentCard) -> str:
    return money_in_words(card.amount, card.currency)


def _number(card: PaymentCard) -> str:
    return card.tracking_number[-DIGITS:]


def _elsewhere(turn: Turn) -> Shown:
    return Shown((turn.say("paid.elsewhere"), *turn.help()))


def ask_which(turn: Turn) -> Shown:
    if not turn.is_on(PHONE_MENU_TAKES_PAYMENT_ANSWERS):
        return _elsewhere(turn)
    queries, paging = pay_on_delivery_queries(turn.uow.session), PageRequest(LISTED + 1)
    claims = [
        card
        for person in _people(turn)
        for card in queries.page(person, [CodStatus.CLAIMED_PAID], paging, to_settle=False).items
    ]
    claims.sort(key=lambda card: (card.claimed_at or card.created_at, card.parcel_id))
    if not claims:
        return Shown((turn.say("paid.none"), *turn.help()))
    if len(claims) == 1:
        return _ask(turn, claims[0])
    listed = claims[:LISTED]
    lines: list[Line] = [turn.say("paid.which")]
    lines += [f"{n} {_number(card)} {_amount(card)}" for n, card in enumerate(listed, 1)]
    if len(claims) > LISTED:
        lines.append(Extra(turn.say("paid.more")))
    lines.append(turn.say("back"))
    parcels = [[str(card.parcel_id), str(card.seller_id)] for card in listed]
    return Shown(tuple(lines), WHICH, {"parcels": parcels})


def _pick(turn: Turn, typed: str) -> Shown:
    parcels = turn.facts["parcels"]
    parcel_id, seller_id = parcels[chosen(typed, len(parcels))]
    return _ask(turn, _card(turn, UUID(parcel_id), UUID(seller_id))[1])


def _card(turn: Turn, parcel_id: UUID, seller_id: UUID) -> tuple[Actor, PaymentCard]:
    person = next((one for one in _people(turn) if one.organisation_id == seller_id), None)
    if person is None:
        raise Conflict
    card = pay_on_delivery_queries(turn.uow.session).one(person, parcel_id)
    if card.status != CodStatus.CLAIMED_PAID.value:
        raise Conflict
    return person, card


def _ask(turn: Turn, card: PaymentCard) -> Shown:
    said = {"parcel": _number(card), "amount": _amount(card)}
    question = (
        turn.say("paid.sure", payee=card.payee.ends_in, **said)
        if card.payee
        else turn.say("paid.sure_no_payee", **said)
    )
    facts = {
        "parcel": str(card.parcel_id),
        "seller": str(card.seller_id),
        "version": card.version,
    }
    lines = (question, turn.say("paid.yes"), turn.say("paid.no"), turn.say("back"))
    return Shown(lines, SURE, facts)


def _answer(turn: Turn, typed: str) -> Shown:
    """The version is the one that was on the screen, so nobody answers what they did not see."""
    if typed.strip() not in {CAME, DID_NOT_COME}:
        raise NotAChoiceError
    if not turn.is_on(PHONE_MENU_TAKES_PAYMENT_ANSWERS):
        return _elsewhere(turn)
    came = typed.strip() == CAME
    person, card = _card(turn, UUID(turn.facts["parcel"]), UUID(turn.facts["seller"]))
    turn.once()
    own = turn.uow.acting_as(person)
    answer = Answer(card.parcel_id, turn.facts["version"])
    if came:
        answering(own).confirm(answer, ConfirmedBy.SELLER_USSD)
    else:
        answering(own).dispute(answer)
    tell_answered_by_menu(own, card.seller_id, card.parcel_id, _amount(card), came=came)
    turn.count_answer()
    done = "paid.came" if came else "paid.did_not_come"
    return Shown((turn.say(done, amount=_amount(card), parcel=_number(card)),))


STEPS: Mapping[str, Callable[[Turn, str], Shown]] = {WHICH: _pick, SURE: _answer}
