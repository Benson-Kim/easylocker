"""Where a parcel is, for how long it waits and what is not certain. Never what is in it and never
an address: others can read this screen."""

from collections.abc import Callable, Mapping
from datetime import datetime

from app.features.buyers.domain.waiting import Place
from app.features.buyers.queries import ParcelPage
from app.features.buyers.wiring import buyer_queries
from app.features.messages.wiring import safe_name
from ussd_gateway.flows.my_parcels import Mine, ask_which, mine, picked
from ussd_gateway.turn import ZONE, NotAChoiceError, Shown, Turn
from ussd_gateway.words import Extra, Line

WHICH, READ = "where.which", "where.read"
LONGEST_AREA = 12
WAITS = ("AT_POINT", "IN_LOCKER")
SAID_IN_ONE_SENTENCE = {
    "BOOKED": "where.unsent",
    "READY": "where.unsent",
    "RETURNING": "where.goes_back",
    "EXPIRED": "where.goes_back",
    "RETURNED": "where.returned",
    "DISPUTED": "where.held",
    "IN_CUSTODY": "where.held",
    "LOST": "where.lost",
    "DAMAGED": "where.damaged",
    "DISPOSED": "where.gone",
}


def show(turn: Turn) -> Shown:
    """What has ended is only of interest when nothing else is there."""
    everything = mine(turn, lambda parcel: True)
    if not everything:
        return Shown((turn.say("where.none"), *turn.help()))
    going_on = [parcel for parcel in everything if not parcel.about.has_ended]
    return ask_which(turn, going_on or everything[:1], WHICH, _open)


def _open(turn: Turn, parcel: Mine) -> Shown:
    now = turn.uow.context.now()
    page = buyer_queries(turn.uow.session, turn.partners.buyers, now).parcel(parcel.id)
    name = turn.say("where.parcel", number=parcel.number)
    lines = (name, *lines_of(turn, page, now), turn.say("back"), *turn.help())
    return Shown(lines, READ)


def lines_of(turn: Turn, page: ParcelPage, now: datetime) -> tuple[Line, ...]:
    status, parcel = page.parcel.status, page.parcel
    if page.refusal:
        return (turn.say("refused.refused"),)
    if parcel.goes_back and status != "RETURNED":
        return (turn.say("where.goes_back"),)
    if status in SAID_IN_ONE_SENTENCE:
        return (turn.say(SAID_IN_ONE_SENTENCE[status]),)
    if status == "CANCELLED":
        return (turn.say("where.not_sent" if page.refused_early_at else "where.cancelled"),)
    if status == "DELIVERED":
        return (turn.say("where.handed_over", day=turn.when(_last_news(page, now))),)
    if status in WAITS and parcel.place:
        return _waiting(turn, page, parcel.place, now)
    return _on_the_way(turn, page, now)


def _waiting(turn: Turn, page: ParcelPage, place: Place, now: datetime) -> tuple[Line, ...]:
    if page.parcel.is_in_doubt:
        return (turn.say("refused.in_doubt"),)
    names = (safe_name(place.name), safe_name(place.area, LONGEST_AREA))
    where = ", ".join(filter(None, names)) or turn.say("where.a_shop")
    lines: list[Line] = [turn.say("where.at", place=where), _hours(turn, place, now)]
    if page.wait and page.wait.until:
        lines.append(turn.say("where.last_day", day=turn.when(page.wait.until)))
    elif page.wait:
        lines.append(turn.say("where.time_stands_still"))
    if page.parcel.payment in ("to_pay", "said_paid"):
        lines.append(turn.say(f"where.{page.parcel.payment}"))
    if page.parcel.is_code_locked:
        lines.append(Extra(turn.say("where.locked")))
    if page.steps and page.steps[0].kind == "AT_POINT" and not page.steps[0].is_confirmed:
        lines.append(Extra(turn.say("where.not_confirmed")))
    elif place.is_silent and place.last_heard_at:
        lines.append(Extra(turn.say("where.silent", day=turn.when(place.last_heard_at))))
    return tuple(lines)


def _hours(turn: Turn, place: Place, now: datetime) -> str:
    """Today's while it opens or is open yet, else when it opens next."""
    if not place.gives_out or place.out_since:
        return turn.say("where.out_of_use")
    local = now.astimezone(ZONE)
    for day in place.days:
        if day.on != local.date() and day.hours:
            opens = datetime.combine(day.on, day.hours[0][0], ZONE)
            return turn.say("where.closed_until", day=turn.when(opens))
        if any(local.time() < closes for _, closes in day.hours):
            spans = ", ".join(f"{opens:%H:%M}-{closes:%H:%M}" for opens, closes in day.hours[-2:])
            return turn.say("where.today", hours=spans)
    return turn.say("where.closed")


def _on_the_way(turn: Turn, page: ParcelPage, now: datetime) -> tuple[Line, ...]:
    parcel = page.parcel
    is_out = parcel.status == "OUT_FOR_DELIVERY"
    lines: list[Line] = [turn.say("where.with_rider" if is_out else "where.on_the_way")]
    if page.missed:
        lines.append(turn.say("where.missed", day=turn.when(page.missed.at)))
    if parcel.expected_on:
        name = "where.late" if parcel.is_late else "where.expected"
        lines.append(turn.say(name, day=turn.when(parcel.expected_on)))
    lines.append(Extra(turn.say("where.last_news", day=turn.when(_last_news(page, now)))))
    return tuple(lines)


def _last_news(page: ParcelPage, now: datetime) -> datetime:
    return page.steps[0].at if page.steps else now


def _nothing_to_choose(turn: Turn, typed: str) -> Shown:
    raise NotAChoiceError


STEPS: Mapping[str, Callable[[Turn, str], Shown]] = {
    WHICH: lambda turn, typed: _open(turn, picked(turn, typed)),
    READ: _nothing_to_choose,
}
