"""The questions of the menu. Each step calls the commands and queries that every other channel
calls, and decides nothing itself."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from ussd_gateway.flows import (
    buyer_paid,
    is_it_ours,
    language,
    more_time,
    refuse,
    send_code,
    where_is_it,
)
from ussd_gateway.turn import Shown, Turn, chosen
from ussd_gateway.words import Line

BACK = "0"
START = "start"

Step = Callable[[Turn, str], Shown]


def _always(turn: Turn) -> bool:
    return True


@dataclass(frozen=True)
class Item:
    name: str
    open: Callable[[Turn], Shown | None]
    is_offered: Callable[[Turn], bool] = _always


MENU: Sequence[Item] = (
    Item("where", where_is_it.show),
    Item("code", send_code.show),
    Item("time", more_time.show),
    Item("refuse", refuse.show),
    Item("is_it_ours", is_it_ours.show),
    Item("paid", buyer_paid.ask_which, buyer_paid.is_offered),
    Item("language", language.switch),
)


def start(turn: Turn) -> Shown:
    """Says nothing about anybody: whoever holds the phone reads it, and not only its owner."""
    offered = [item.name for item in MENU if item.is_offered(turn)]
    lines: list[Line] = [turn.say("start")]
    lines += [f"{n} {turn.say(f'menu.{name}')}" for n, name in enumerate(offered, 1)]
    return Shown((*lines, *turn.help()), START, {"offered": offered})


def _choose(turn: Turn, typed: str) -> Shown:
    """What was offered then, whatever would be offered by now."""
    offered = turn.facts["offered"]
    name = offered[chosen(typed, len(offered))]
    item = next(item for item in MENU if item.name == name)
    return item.open(turn) or start(turn)


STEPS: Mapping[str, Step] = {
    START: _choose,
    **where_is_it.STEPS,
    **send_code.STEPS,
    **more_time.STEPS,
    **refuse.STEPS,
    **buyer_paid.STEPS,
}


def step(turn: Turn, typed: str) -> Shown:
    if typed.strip() == BACK and turn.session.place != START:
        return start(turn)
    return STEPS[str(turn.session.place)](turn, typed)
