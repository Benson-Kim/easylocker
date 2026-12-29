"""The parcels of whoever holds this phone, and which of them they mean."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from app.features.identity.queries import organisation_names
from app.features.messages.wiring import safe_name
from app.features.parcels.queries import (
    ParcelToTellAbout,
    parcels_sent_to,
    parcels_to_tell_about,
)
from app.shared.errors import NotFound
from ussd_gateway.turn import Shown, Turn, chosen
from ussd_gateway.words import Extra, Line

BOOKED_WITHIN = timedelta(days=60)
"""A number is given to somebody else after some months. The next person must not find the parcels
of the last one."""
LISTED = 4
DIGITS = 5


@dataclass(frozen=True)
class Mine:
    id: UUID
    number: str
    seller: str
    about: ParcelToTellAbout


Open = Callable[[Turn, Mine], Shown]


def mine(turn: Turn, wanted: Callable[[ParcelToTellAbout], bool]) -> list[Mine]:
    """What waits comes first, because its days run, then what is on its way. Only
    those that go to this phone now: a number can be corrected."""
    database = turn.uow.session
    since = turn.uow.context.now() - BOOKED_WITHIN
    ids = parcels_sent_to(database, turn.phone.reveal(), since)
    found = parcels_to_tell_about(database, ids)
    kept = [found[parcel_id] for parcel_id in ids if wanted(found[parcel_id])]
    kept.sort(key=_how_far)
    names = organisation_names(database, [parcel.seller_id for parcel in kept])
    return [
        Mine(
            parcel.id,
            parcel.tracking_number[-DIGITS:],
            safe_name(names.get(parcel.seller_id, "")) or turn.say("mine.a_seller"),
            parcel,
        )
        for parcel in kept
    ]


def _how_far(parcel: ParcelToTellAbout) -> int:
    if parcel.is_there:
        return 0
    return 1 if parcel.is_on_its_way else 2


def ask_which(turn: Turn, parcels: list[Mine], place: str, open_one: Open) -> Shown:
    """`place` is the step that reads the answer. With one parcel nobody is asked."""
    if len(parcels) == 1:
        return open_one(turn, parcels[0])
    listed = parcels[:LISTED]
    lines: list[Line] = [turn.say("mine.which")]
    lines += [f"{n} {parcel.number} {parcel.seller}" for n, parcel in enumerate(listed, 1)]
    if len(parcels) > LISTED:
        lines.append(Extra(turn.say("mine.more")))
    lines.append(turn.say("back"))
    return Shown(tuple(lines), place, {"parcels": [str(parcel.id) for parcel in listed]})


def picked(turn: Turn, typed: str) -> Mine:
    ids = turn.facts["parcels"]
    return still_mine(turn, UUID(ids[chosen(typed, len(ids))]))


def still_mine(turn: Turn, parcel_id: UUID) -> Mine:
    """Looked up again with each step."""
    for parcel in mine(turn, lambda found: found.id == parcel_id):
        return parcel
    raise NotFound
