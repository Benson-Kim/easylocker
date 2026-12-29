"""The code goes by SMS to the phone on the parcel, and is on no screen."""

from collections.abc import Callable, Mapping

from app.features.buyers.wiring import buyer_queries, code_throttle, following
from ussd_gateway.flows.my_parcels import Mine, ask_which, mine, picked
from ussd_gateway.turn import Shown, Turn

WHICH = "code.which"


def show(turn: Turn) -> Shown:
    """Whoever has one parcel that waits means that one, whatever else is on its way."""
    awaited = mine(turn, lambda parcel: parcel.is_awaited)
    if not awaited:
        return Shown((turn.say("code.none"), *turn.help()))
    near = [parcel for parcel in awaited if _is_near(parcel)]
    return ask_which(turn, near or awaited, WHICH, _send)


def _is_near(parcel: Mine) -> bool:
    return parcel.about.is_there or parcel.about.status == "OUT_FOR_DELIVERY"


def _send(turn: Turn, parcel: Mine) -> Shown:
    turn.once()
    buyers = turn.partners.buyers
    following(turn.uow, buyers).ask_for_the_code(parcel.id, code_throttle(turn.partners.limiter))
    now = turn.uow.context.now()
    state = buyer_queries(turn.uow.session, buyers, now).code(parcel.id, None)
    name = "code.waits" if state.kind == "cannot_send" else "code.sent"
    return Shown((turn.say(name, number=parcel.number), *turn.help()))


STEPS: Mapping[str, Callable[[Turn, str], Shown]] = {
    WHICH: lambda turn, typed: _send(turn, picked(turn, typed)),
}
