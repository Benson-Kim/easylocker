from collections.abc import Iterator
from functools import partial

from app.features.parcels.domain import events
from app.features.parcels.domain.legs import ParcelLeg, Route

_MOVED = ("IN_PROGRESS", "DONE")


def moved_leg_id(before: Route, after: Route) -> str | None:
    """The leg a hand-off started, carried on or completed, whatever leg the event named."""
    moved = [leg for old, leg in _changes(before, after) if leg.status in _MOVED]
    return moved[-1].id if moved else None


def leg_events(before: Route, after: Route) -> Iterator[events.EventMaker]:
    for old, leg in _changes(before, after):
        old_rider = old.carrier.rider_id if old and old.carrier else None
        rider = leg.carrier.rider_id if leg.carrier else None
        if old_rider is not None and rider != old_rider:
            yield partial(
                events.LegRiderChanged, leg_id=leg.id, from_rider_id=old_rider, to_rider_id=rider
            )
        if (old is None or old.started_at is None) and leg.started_at is not None:
            yield partial(events.LegStarted, leg_id=leg.id, rider_id=rider)
        if old is not None and old.status == leg.status:
            continue
        if leg.status == "DONE":
            yield partial(events.LegCompleted, leg_id=leg.id)
        elif leg.closed_because is not None:
            yield partial(
                events.LegClosed, leg_id=leg.id, status=leg.status, reason=leg.closed_because
            )


def _changes(before: Route, after: Route) -> list[tuple[ParcelLeg | None, ParcelLeg]]:
    known = {leg.id: leg for leg in before.legs}
    return [(known.get(leg.id), leg) for leg in after.legs if known.get(leg.id) != leg]
