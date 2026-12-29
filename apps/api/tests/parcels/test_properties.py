import random
from datetime import timedelta
from typing import get_args

from app.features.parcels.domain import events
from app.features.parcels.domain.errors import ParcelError
from app.features.parcels.domain.facts import ConfirmedPair
from app.features.parcels.domain.transitions import ALLOWED_STATES
from easylocker_rules import Decision
from easylocker_rules.custody import TERMINAL_STATES, MovementKind, ParcelState

COMMAND_NAMES = {
    "resolve_dispute_with_return": "resolve_dispute",
    "decide_claim_lost": "decide_claim",
    "decide_claim_damaged": "decide_claim",
}
WALKS = 400
STEPS = 40
ENDINGS = {"cancel", "recipient_refuse", "decide_claim_lost", "decide_claim_damaged"}


def pick(rng, status, commands):
    """Mostly commands the state allows, so that walks get far, and some it does not."""
    if rng.random() < 0.1:
        return "confirm"
    if rng.random() < 0.3:
        return rng.choice(sorted(set(commands) - ENDINGS))
    allowed = [
        name
        for name in commands
        if status in ALLOWED_STATES[COMMAND_NAMES.get(name, name)]
        and (name not in ENDINGS or rng.random() < 0.05)
    ]
    return rng.choice(allowed or commands)


def receivers(world, parcel, kind):
    leg_kind = "RETURN" if kind == "RETURN" else None
    return [
        end
        for end in world.holders
        if end != parcel.holder
        and world.accepted(parcel, kind, end).event.movement(leg_kind) == kind
    ]


def test_random_walks_keep_every_promise(world, attempts):
    rng = random.Random(20300304)  # noqa: S311
    destinations = [world.door_destination, world.point_destination, world.locker_destination]
    movements = get_args(MovementKind)
    visited, refused, moves = set(), 0, 0

    for _ in range(WALKS):
        parcel = world.booked(rng.choice(destinations), direct=rng.random() < 0.5)
        chain, holder, opened = [], parcel.holder, []
        for _ in range(STEPS):
            before = parcel.record
            visited.add(before.status)
            command = pick(rng, before.status, [*attempts, *movements])
            try:
                if command == "confirm":
                    if not opened:
                        continue
                    pair = Decision("DUPLICATE", flags=("CONFIRMS_PAIR",), reported_by="RECEIVING")
                    parcel.confirm_handover(ConfirmedPair(opened.pop(0), pair), world.now)
                    assert (parcel.status, parcel.holder) == (before.status, before.holder)
                elif command in attempts:
                    attempts[command](world, parcel)
                    assert parcel.holder == before.holder
                    assert before.status not in TERMINAL_STATES
                    assert parcel.status != "DELIVERED"
                else:
                    to = rng.choice(receivers(world, parcel, command) or world.holders)
                    open_return = before.route.open_return_leg
                    flags = ("UNCONFIRMED",) if rng.random() < 0.3 else ()
                    event = world.move(
                        parcel,
                        command,
                        to,
                        flags=flags,
                        leg_id=open_return.id if open_return else None,
                    )
                    moves += 1
                    assert parcel.holder == to
                    if before.status in TERMINAL_STATES:
                        assert (before.status, command) == ("DELIVERED", "PUT_BACK")
                    assert (parcel.status == "DELIVERED") == (command == "HANDOVER")
                    if flags:
                        opened.append(event)
                assert parcel.version == before.version + 1
            except ParcelError:
                refused += 1
                assert parcel.record is before
            assert [item.handover_id for item in parcel.record.unconfirmed] == [
                event.handover_id for event in opened
            ]
            chain += [e for e in parcel.pull_events() if isinstance(e, events.CustodyChanged)]
        for link in chain:
            assert link.from_holder == holder
            holder = link.to_holder
        assert holder == parcel.holder
        visited.add(parcel.status)

    only_out_of_a_hold = {"SEIZED"}
    assert visited == set(get_args(ParcelState)) - only_out_of_a_hold
    assert moves > 500
    assert refused > 500


def test_late_confirmation_is_accepted_after_the_end(world):
    parcel = world.ready()
    world.move(parcel, "COLLECT", world.rider)
    hand_in = world.move(parcel, "TRANSFER", world.point, flags=("UNCONFIRMED",))
    world.move(parcel, "HANDOVER", world.recipient, now=world.now + timedelta(hours=1))
    assert parcel.liable_holder == world.rider

    pair = ConfirmedPair(
        hand_in, Decision("DUPLICATE", flags=("CONFIRMS_PAIR",), reported_by="RECEIVING")
    )
    parcel.confirm_handover(pair, world.now)
    assert (parcel.status, parcel.liable_holder) == ("DELIVERED", world.recipient)

    settled = parcel.record
    parcel.confirm_handover(pair, world.now)
    assert parcel.record is settled
