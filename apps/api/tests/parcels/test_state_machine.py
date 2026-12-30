from typing import get_args

import pytest

from app.features.parcels.domain.errors import DecisionMismatchError, IllegalParcelTransitionError
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.record import HOLDERS_BY_STATE, Dispute, DoorRefusal
from app.features.parcels.domain.transitions import ALLOWED_STATES
from easylocker_rules import CustodyEvent
from easylocker_rules.custody import HolderKind, ParcelState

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
    "reassign_leg": same(*LEGS_CHANGE),
    "fail_leg": same(*LEGS_CHANGE),
    "start_final_leg": {"IN_TRANSIT": "OUT_FOR_DELIVERY"},
    "record_failed_attempt": {"OUT_FOR_DELIVERY": "IN_TRANSIT", "IN_TRANSIT": "IN_TRANSIT"},
    "record_late_visit": {
        "OUT_FOR_DELIVERY": "OUT_FOR_DELIVERY",
        "IN_TRANSIT": "IN_TRANSIT",
        "AT_HUB": "AT_HUB",
    },
    "give_a_try_back": {
        "OUT_FOR_DELIVERY": "OUT_FOR_DELIVERY",
        "IN_TRANSIT": "IN_TRANSIT",
        "AT_HUB": "AT_HUB",
    },
    "accept_redelivery": {**same("IN_TRANSIT", "AT_HUB"), "EXPIRED": "AT_POINT"},
    "answer_refusal": same("IN_TRANSIT", "AT_HUB", "EXPIRED"),
    "refuse": {
        "AT_POINT": "EXPIRED",
        "IN_LOCKER": "EXPIRED",
        "OUT_FOR_DELIVERY": "IN_TRANSIT",
        "IN_TRANSIT": "IN_TRANSIT",
        "AT_HUB": "AT_HUB",
        "EXPIRED": "EXPIRED",
    },
    "redirect": same("IN_TRANSIT"),
    "open_dispute": dict.fromkeys(("AT_POINT", "IN_LOCKER", "OUT_FOR_DELIVERY"), "DISPUTED"),
    "attach_case": same("DISPUTED"),
    "resolve_dispute": {"DISPUTED": "AT_POINT"},
    "resolve_dispute_with_return": {"DISPUTED": "RETURNING"},
    "expire": {"AT_POINT": "EXPIRED", "IN_LOCKER": "EXPIRED"},
    "extend_deadline": same("AT_POINT", "IN_LOCKER"),
    "pause_deadline": same("AT_POINT", "IN_LOCKER", "DISPUTED"),
    "plan_return": same("IN_TRANSIT", "AT_HUB", "EXPIRED", "RETURNING", "IN_CUSTODY"),
    "dispose": {"IN_CUSTODY": "DISPOSED"},
    "decide_claim_lost": dict.fromkeys(ACTIVE, "LOST"),
    "decide_claim_damaged": dict.fromkeys(ACTIVE, "DAMAGED"),
}
FROM_A_HOLD = {"seize": set(ACTIVE[2:])}
MOVEMENTS = {
    "COLLECT": {"BOOKED": "IN_TRANSIT", "READY": "IN_TRANSIT"},
    "TRANSFER": {
        **dict.fromkeys(("IN_TRANSIT", "OUT_FOR_DELIVERY", "AT_POINT"), "AT_HUB"),
        "AT_HUB": "IN_TRANSIT",
        **same("EXPIRED", "DISPUTED", "RETURNING"),
    },
    "DEPOSIT": {"IN_TRANSIT": "IN_LOCKER"},
    "HANDOVER": dict.fromkeys(
        ("IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY", "AT_POINT", "IN_LOCKER", "EXPIRED"),
        "DELIVERED",
    ),
    "PUT_BACK": {"DELIVERED": "DISPUTED"},
    "RETURN": dict.fromkeys(ACTIVE[2:], "RETURNING"),
    "RETURN_HANDOVER": dict.fromkeys(
        ("IN_TRANSIT", "AT_HUB", "AT_POINT", "EXPIRED", "RETURNING"), "RETURNED"
    ),
    "TAKE_CUSTODY": {"EXPIRED": "IN_CUSTODY", "RETURNING": "IN_CUSTODY"},
}
ROUTES = {
    "reassign_leg": "assigned",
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


def test_the_code_allows_exactly_the_documented_pairs():
    documented = {}
    for command, moves in {**COMMANDS, **MOVEMENTS}.items():
        documented.setdefault(ERROR_NAMES.get(command, command), set()).update(moves)
    assert documented | FROM_A_HOLD == ALLOWED_STATES
    assert set().union(*HOLDERS_BY_STATE.values()) == set(get_args(HolderKind))
    assert set(HOLDERS_BY_STATE) == set(STATES)


def runs_between(command, from_holder, to_holder):
    if command in COMMANDS:
        return True
    event = CustodyEvent(command, "p", None, from_holder, to_holder, "h", None, 0)
    return event.movement(None) == command


@pytest.mark.parametrize(("state", "command"), PAIRS)
def test_every_state_and_command(world, attempts, state, command):
    destination = None
    if state != "AT_POINT":
        destination = {
            "start_final_leg": world.door_destination,
            "record_failed_attempt": world.door_destination,
            "record_late_visit": world.door_destination,
            "refuse": world.door_destination
            if state in ("OUT_FOR_DELIVERY", "IN_TRANSIT", "AT_HUB")
            else None,
            "DEPOSIT": world.locker_destination,
        }.get(command)
    special = {
        "attach_case": {"dispute": Dispute("PUT_BACK", None, world.now, "AT_POINT")},
        "accept_redelivery": {"door_refusal": DoorRefusal(world.now)},
        "answer_refusal": {"door_refusal": DoorRefusal(world.now, "NOT_SAID", in_doubt=True)},
    }.get(command, {})
    if state != "DISPUTED":
        special.pop("dispute", None)
    route = ROUTES.get(command, "outbound")
    if command in ("record_failed_attempt", "refuse") and state == "IN_TRANSIT":
        route = "assigned"
    parcel = Parcel(world.record(state, destination, route, failed_attempts=1, **special))
    before = parcel.record

    receiver = {
        "COLLECT": world.other_rider,
        "TRANSFER": world.hub if parcel.holder != world.hub else world.other_rider,
        "DEPOSIT": world.compartment,
        "HANDOVER": world.recipient,
        "PUT_BACK": world.point,
        "RETURN": world.other_rider,
        "RETURN_HANDOVER": world.seller,
        "TAKE_CUSTODY": world.operator,
    }.get(command)

    def attempt():
        if command in COMMANDS:
            attempts[command](world, parcel)
            return
        leg_id = "leg-return" if command.startswith("RETURN") else None
        world.move(parcel, command, receiver, leg_id=leg_id)

    expected = {**COMMANDS, **MOVEMENTS}[command].get(state)
    if expected is None:
        possible = command in COMMANDS or runs_between(command, parcel.holder, receiver)
        if not possible:
            with pytest.raises(DecisionMismatchError):
                attempt()
            assert parcel.record is before
            return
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
    for name in ("tracking_number", "price", "status", "holder"):
        with pytest.raises(AttributeError):
            setattr(parcel.record, name, "changed")
