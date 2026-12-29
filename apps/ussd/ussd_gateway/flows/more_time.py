from collections.abc import Callable, Mapping
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from app.features.messages.wiring import in_words
from app.features.parcels.commands.more_time import AskForMoreTime
from app.features.parcels.wiring import more_time
from app.partners import PARCEL_PARTNERS
from ussd_gateway.flows.my_parcels import Mine, ask_which, mine, picked, still_mine
from ussd_gateway.turn import NotAChoiceError, Shown, Turn
from ussd_gateway.words import Extra

WHICH, SURE = "time.which", "time.sure"
YES = "1"
ZONE = ZoneInfo("Africa/Nairobi")


def show(turn: Turn) -> Shown:
    waiting = mine(turn, lambda parcel: parcel.is_there)
    if not waiting:
        return Shown((turn.say("time.none"), *turn.help()))
    return ask_which(turn, waiting, WHICH, _offer)


def _offer(turn: Turn, parcel: Mine) -> Shown:
    offer = more_time(turn.uow, PARCEL_PARTNERS).offer(parcel.id)
    return Shown(
        (
            turn.say("parcel", number=parcel.number, seller=parcel.seller),
            Extra(turn.say("time.now", day=_day(turn, offer.last_day))),
            turn.say("time.new", day=_day(turn, offer.new_last_day)),
            turn.say("time.free"),
            turn.say("time.yes"),
            turn.say("back"),
        ),
        SURE,
        {"parcel": str(parcel.id), "last_day": offer.last_day.isoformat()},
    )


def _give(turn: Turn, typed: str) -> Shown:
    """Names the day that was on the screen, so that the web and a second call add nothing."""
    if typed.strip() != YES:
        raise NotAChoiceError
    parcel = still_mine(turn, UUID(turn.facts["parcel"]))
    turn.once()
    seen = datetime.fromisoformat(turn.facts["last_day"])
    asked = AskForMoreTime(parcel.id, seen, "recipient_by_phone_menu")
    given = more_time(turn.uow, PARCEL_PARTNERS).give(asked)
    day = _day(turn, given.last_day)
    return Shown((turn.say("time.given", number=parcel.number, day=day),))


def _day(turn: Turn, moment: datetime) -> str:
    words: str | None = in_words(moment, turn.language, ZONE)
    return words or ""


STEPS: Mapping[str, Callable[[Turn, str], Shown]] = {
    WHICH: lambda turn, typed: _offer(turn, picked(turn, typed)),
    SURE: _give,
}
