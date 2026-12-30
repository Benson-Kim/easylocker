"""Everything that moves a parcel asks whether people stopped it. A new way to move one fails here
until it asks, or until somebody writes down why it need not."""

import inspect

import pytest

from app.features.parcels.domain.errors import (
    GuardRefusedError,
    ParcelOnHoldError,
    TimeOwedError,
)
from app.features.parcels.domain.facts import HoldStanding
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.transitions import ALLOWED_STATES, ALSO_ON_HOLD

STOPPED = HoldStanding(on_hold=True)
ONLY_LOOKS = {"pull_events", "for_custody_rule", "leg_kind", "needs_arrival"}
NEED_NOT_ASK = {
    "apply_custody": "A device says where the parcel is. The applier tells support when it left.",
    "collect_after_cancel": "The same, for a parcel that was cancelled meanwhile.",
    "confirm_handover": "The other side of a hand-over says the same as the first.",
    "doubt_refusal": "The recipient denies a refusal, and somebody has to hear it at once.",
    "give_back_time": "The recipient loses no time by a hold.",
    "leave_time_to_collect": "The same.",
    "resume_deadline": "The same.",
    "seize": "It is the way out of a hold, and is refused without one.",
}
METHODS = {
    "answer_refusal": "uphold_refusal",
    "resolve_dispute": "resolve_dispute_and_resume",
    "decide_claim_lost": "decide_claim",
    "decide_claim_damaged": "decide_claim",
}


def test_every_change_of_a_parcel_asks_or_says_why_not(attempts) -> None:
    public = {
        name
        for name, made in inspect.getmembers(Parcel, inspect.isfunction)
        if not name.startswith("_")
    }
    tried = {METHODS.get(name, name) for name in attempts}
    assert public - ONLY_LOOKS == tried | set(NEED_NOT_ASK)
    assert not tried & set(NEED_NOT_ASK)


def test_what_goes_on_during_a_hold_is_only_what_was_seen_or_said() -> None:
    assert {
        "confirm_fee",
        "correct_recipient_phone",
        "record_failed_attempt",
        "refuse",
        "answer_refusal",
        "open_dispute",
        "attach_case",
        "pause_deadline",
        "seize",
    } == ALSO_ON_HOLD


def test_nothing_else_is_done_to_a_parcel_on_hold(world, attempts) -> None:
    for name, attempt in attempts.items():
        command = METHODS.get(name, name)
        command = {
            "resolve_dispute_and_resume": "resolve_dispute",
            "uphold_refusal": "answer_refusal",
        }.get(command, command)
        command = command.replace("resolve_dispute_with_return", "resolve_dispute")
        if command in ALSO_ON_HOLD:
            continue
        for state in sorted(ALLOWED_STATES[command]):
            route = {"reassign_leg": "assigned", "start_final_leg": "assigned"}.get(
                name, "outbound"
            )
            to = world.door_destination if name == "start_final_leg" else None
            parcel = Parcel(world.record(state, to, route, failed_attempts=1), STOPPED)
            before = parcel.record
            with pytest.raises(ParcelOnHoldError):
                attempt(world, parcel)
            assert parcel.record is before, (name, state)


def test_a_parcel_is_not_overdue_until_it_has_its_time_back(world, attempts) -> None:
    parcel = Parcel(world.record("AT_POINT"), HoldStanding(owes_time=True))
    with pytest.raises(TimeOwedError):
        attempts["expire"](world, parcel)


def test_only_what_is_on_hold_is_given_to_an_authority(world) -> None:
    with pytest.raises(GuardRefusedError):
        Parcel(world.record("AT_POINT")).seize("hold-1", world.now)
    parcel = Parcel(world.record("AT_POINT"), STOPPED)
    parcel.seize("hold-1", world.now)
    assert (parcel.status, parcel.holder) == ("SEIZED", world.point)
