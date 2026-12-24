from typing import get_args

import pytest

from app.features.parcels.domain.errors import IllegalParcelTransitionError
from app.features.parcels.domain.parcel import Parcel
from easylocker_rules.custody import ParcelState

STATES = get_args(ParcelState)
ACTIVE = STATES[: STATES.index("DELIVERED")]

LEGS_CHANGE = ("READY", "IN_TRANSIT", "AT_HUB", "EXPIRED", "RETURNING", "IN_CUSTODY")


def same(*states):
    return {state: state for state in states}


# Written out by hand from the documents, not read from the code under test.
COMMANDS = {
    "confirm_fee": {"BOOKED": "READY"},
    "cancel": {"BOOKED": "CANCELLED", "READY": "CANCELLED"},
    "recipient_refuse": {"BOOKED": "CANCELLED", "READY": "CANCELLED"},
    "correct_recipient_phone": same("BOOKED", "READY", "IN_TRANSIT", "AT_HUB"),
    "assign_leg": same(*LEGS_CHANGE),
    "fail_leg": same(*LEGS_CHANGE),
    "start_final_leg": {"IN_TRANSIT": "OUT_FOR_DELIVERY"},
    "record_failed_attempt": {"OUT_FOR_DELIVERY": "IN_TRANSIT"},
    "redirect": same("IN_TRANSIT"),
    "open_dispute": dict.fromkeys(("AT_POINT", "IN_LOCKER", "OUT_FOR_DELIVERY"), "DISPUTED"),
    "resolve_dispute": {"DISPUTED": "AT_POINT"},
    "resolve_dispute_with_return": {"DISPUTED": "RETURNING"},
    "expire": {"AT_POINT": "EXPIRED", "IN_LOCKER": "EXPIRED"},
    "extend_deadline": same("AT_POINT", "IN_LOCKER"),
    "plan_return": same("IN_TRANSIT", "AT_HUB", "EXPIRED", "RETURNING", "IN_CUSTODY"),
    "dispose": {"IN_CUSTODY": "DISPOSED"},
    "decide_claim_lost": dict.fromkeys(ACTIVE, "LOST"),
    "decide_claim_damaged": dict.fromkeys(ACTIVE, "DAMAGED"),
}
MOVEMENTS = {
    "COLLECT": {"BOOKED": "IN_TRANSIT", "READY": "IN_TRANSIT"},
    "TRANSFER": {
        **dict.fromkeys(("IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY", "AT_POINT"), "AT_HUB"),
        **same("EXPIRED", "DISPUTED", "RETURNING"),
    },
    "DEPOSIT": {
        "IN_TRANSIT": "IN_LOCKER",
        "OUT_FOR_DELIVERY": "IN_LOCKER",
        "EXPIRED": "EXPIRED",
    },
    "HANDOVER": dict.fromkeys(
        ("IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY", "AT_POINT", "IN_LOCKER", "EXPIRED"),
        "DELIVERED",
    ),
    "PUT_BACK": {"DELIVERED": "DISPUTED"},
    "RETURN": dict.fromkeys(ACTIVE[2:], "RETURNING"),
    "RETURN_HANDOVER": dict.fromkeys(("IN_TRANSIT", "AT_HUB", "EXPIRED", "RETURNING"), "RETURNED"),
    "TAKE_CUSTODY": {"EXPIRED": "IN_CUSTODY", "RETURNING": "IN_CUSTODY"},
}
ROUTES = {
    "start_final_leg": "assigned",
    "RETURN": "return",
    "RETURN_HANDOVER": "return",
}
ERROR_NAMES = {
    "resolve_dispute_with_return": "resolve_dispute",
    "decide_claim_lost": "decide_claim",
    "decide_claim_damaged": "decide_claim",
}
PAIRS = [(state, command) for state in STATES for command in (*COMMANDS, *MOVEMENTS)]


def test_the_walk_covers_every_state():
    assert len(STATES) == 17
    assert len(PAIRS) == 17 * (len(COMMANDS) + len(MOVEMENTS))


@pytest.mark.parametrize(("state", "command"), PAIRS)
def test_every_state_and_command(world, attempts, state, command):
    destination = {
        "start_final_leg": world.door_destination,
        "DEPOSIT": world.locker_destination,
    }.get(command)
    parcel = Parcel(
        world.record(state, destination, ROUTES.get(command, "outbound"), failed_attempts=1)
    )
    before = parcel.record

    def attempt():
        if command in COMMANDS:
            attempts[command](world, parcel)
            return
        to = {
            "COLLECT": world.other_rider,
            "TRANSFER": world.hub,
            "DEPOSIT": world.compartment,
            "HANDOVER": world.recipient,
            "PUT_BACK": world.point,
            "RETURN": world.other_rider,
            "RETURN_HANDOVER": world.seller,
            "TAKE_CUSTODY": world.operator,
        }[command]
        leg_id = "leg-return" if command.startswith("RETURN") else None
        world.move(parcel, command, to, leg_id=leg_id)

    expected = {**COMMANDS, **MOVEMENTS}[command].get(state)
    if expected is None:
        with pytest.raises(IllegalParcelTransitionError) as refused:
            attempt()
        assert refused.value.state == state
        assert refused.value.command == ERROR_NAMES.get(command, command)
        assert state in str(refused.value)
        assert parcel.record is before
        assert parcel.pull_events() == ()
    else:
        attempt()
        assert parcel.status == expected
        assert parcel.version == before.version + 1
        made = parcel.pull_events()
        assert made
        for event in made:
            assert event.schema_version == 1
            assert event.header.parcel_version == parcel.version
            assert (event.header.from_status, event.header.to_status) == (state, expected)
        assert parcel.pull_events() == ()


def test_nothing_on_the_aggregate_can_be_set(world):
    parcel = world.booked()
    for name in ("status", "holder", "version", "record", "id"):
        with pytest.raises(AttributeError):
            setattr(parcel, name, "changed")
    for name in ("tracking_number", "option", "status", "holder"):
        with pytest.raises(AttributeError):
            setattr(parcel.record, name, "changed")
