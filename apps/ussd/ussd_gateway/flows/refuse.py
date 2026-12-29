from collections.abc import Callable, Mapping
from uuid import UUID

from app.features.buyers.ports import RefusalReason
from app.features.buyers.wiring import deciding
from app.features.settings.queries import PHONE_MENU_TAKES_REFUSALS
from ussd_gateway.flows.my_parcels import Mine, ask_which, mine, picked, still_mine
from ussd_gateway.turn import Shown, Turn, chosen
from ussd_gateway.words import Extra, Line

WHICH, WHY = "refuse.which", "refuse.why"
REASONS: tuple[RefusalReason, ...] = ("NOT_ORDERED", "CHANGED_MIND")


def show(turn: Turn) -> Shown:
    if not turn.is_on(PHONE_MENU_TAKES_REFUSALS):
        return _elsewhere(turn)
    awaited = mine(turn, lambda parcel: parcel.is_awaited and not parcel.was_refused)
    if not awaited:
        return Shown((turn.say("refuse.none"), *turn.help()))
    return ask_which(turn, awaited, WHICH, _ask_why)


def _elsewhere(turn: Turn) -> Shown:
    return Shown((turn.say("refuse.elsewhere"), *turn.help()))


def _ask_why(turn: Turn, parcel: Mine) -> Shown:
    """The reason is also the yes, after the screen that says what it does."""
    name = turn.say("parcel", number=parcel.number, seller=parcel.seller)
    if parcel.about.is_on_its_way:
        to_a_door = parcel.about.destination_kind == "DOOR"
        words = turn.say("refuse.at_the_door" if to_a_door else "refuse.at_the_shop")
        return Shown((name, words, *turn.help()))
    does = "refuse.not_sent" if parcel.about.is_with_the_seller else "refuse.goes_back"
    lines: tuple[Line, ...] = (
        name,
        turn.say(does),
        turn.say("refuse.for_good"),
        Extra(turn.say("refuse.money")),
        *(f"{n} {turn.say(f'refuse.{reason}')}" for n, reason in enumerate(REASONS, 1)),
        turn.say("back"),
    )
    return Shown(lines, WHY, {"parcel": str(parcel.id), "does": does})


def _refuse(turn: Turn, typed: str) -> Shown:
    reason = REASONS[chosen(typed, len(REASONS))]
    if not turn.is_on(PHONE_MENU_TAKES_REFUSALS):
        return _elsewhere(turn)
    parcel = still_mine(turn, UUID(turn.facts["parcel"]))
    turn.once()
    deciding(turn.uow, turn.partners.buyers).refuse(parcel.id, reason, "own_phone")
    turn.count_answer()
    done = f"{turn.facts['does']}.done"
    return Shown((turn.say(done, number=parcel.number), turn.say("refuse.sms")))


STEPS: Mapping[str, Callable[[Turn, str], Shown]] = {
    WHICH: lambda turn, typed: _ask_why(turn, picked(turn, typed)),
    WHY: _refuse,
}
