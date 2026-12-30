from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from threading import Barrier
from uuid import uuid4

import pytest

from app.features.access_grants.adapters import (
    BookedParcels,
    GrantKeys,
    SqlAccessGrants,
    UnreadableCode,
)
from app.features.access_grants.ports import ReplaceReason
from app.features.access_grants.wiring import AccessGrantTools, issuing
from app.features.parcels.domain.values import Destination
from app.shared.errors import Conflict, NotFound, StaleVersion, ValidationFailed
from app.shared.keys import KeyRing
from app.shared.scope import Scope


@pytest.fixture
def grant(parcel, codes):
    record = parcel("READY")
    codes.follow(record)
    return codes.live(record, "collect")


def at_once(*tasks):
    """Starts them together and gives each answer, or the error it raised."""
    start = Barrier(len(tasks))

    def run(task):
        start.wait(5)
        try:
            return task()
        except Exception as error:
            return error

    with ThreadPoolExecutor(len(tasks)) as pool:
        return list(pool.map(run, tasks))


def test_two_validations_one_success(grant, codes) -> None:
    code = codes.code_of(grant)
    answers = at_once(*[lambda: codes.redeem(grant, code) for _ in range(4)])

    assert sorted(answer.reason for answer in answers) == ["accepted"] + ["already_used"] * 3
    (row,) = codes.rows()
    assert (row.status, row.code_ciphertext, row.custody_event_due) == ("consumed", None, True)


def test_the_same_hand_off_may_ask_again_when_the_answer_was_lost(grant, codes) -> None:
    code, handover = codes.code_of(grant), uuid4()
    assert codes.redeem(grant, code, handover).accepted
    assert codes.redeem(grant, code, handover).accepted
    assert not codes.redeem(grant, code, uuid4()).accepted
    assert not codes.redeem(grant, "000000", handover).accepted
    assert codes.rows()[0].version == 2


def test_a_replacement_racing_a_use_ends_with_one_of_them(parcel, codes) -> None:
    for _ in range(6):
        record = parcel("READY")
        codes.follow(record)
        old = codes.live(record, "collect")
        code = codes.code_of(old)

        def replace(record=record, old=old):
            with codes.begin() as uow:
                service = issuing(uow, codes.tools)
                facts = BookedParcels(uow).lock(Scope.all_organisations(), old.parcel_id)
                stored = SqlAccessGrants(uow.session, codes.clock.now()).find(old.id)
                return service.replace(stored, facts, because=ReplaceReason.NOT_WORKING.value)

        used, replaced = at_once(lambda: codes.redeem(old, code), replace)  # noqa: B023
        statuses = [row.status for row in codes.rows(record)]
        if isinstance(replaced, Exception):
            assert used.accepted
            assert statuses == ["consumed"]
        else:
            assert (used.accepted, used.reason) == (False, "revoked")
            assert statuses == ["revoked", "issued"]


def test_wrong_codes_lock_the_grant_and_the_right_one_then_fails(grant, codes) -> None:
    code = codes.code_of(grant)
    reasons = [codes.redeem(grant, "000000").reason for _ in range(5)]
    assert reasons == ["wrong_code"] * 5
    assert codes.redeem(grant, code).reason == "locked"
    (row,) = codes.rows()
    assert (row.status, row.attempts, row.code_ciphertext) == ("locked", 5, None)


def test_lockout_persists_across_restart(grant, codes) -> None:
    """Counted in the row, so a new process with new objects goes on counting."""
    code = codes.code_of(grant)
    for _ in range(4):
        codes.redeem(grant, "000000")
    codes.tools = AccessGrantTools(GrantKeys(KeyRing.parse(f"1:{'g' * 32}")))
    codes.redeem(grant, "000000")

    assert codes.redeem(grant, code).reason == "locked"


def test_parallel_guesses_do_not_get_more_tries(grant, codes) -> None:
    code = codes.code_of(grant)
    answers = at_once(*[lambda: codes.redeem(grant, "000000") for _ in range(8)])

    assert [answer.reason for answer in answers].count("wrong_code") == 5
    assert not codes.redeem(grant, code).accepted


def test_a_locked_code_is_not_replaced_by_itself(grant, codes, parcel) -> None:
    for _ in range(5):
        codes.redeem(grant, "000000")
    with codes.begin() as uow:
        issuing(uow, codes.tools).follow(grant.parcel_id)

    assert [row.status for row in codes.rows()] == ["locked"]


def test_guessing_across_the_codes_of_one_parcel_stops(parcel, codes, clock) -> None:
    record = parcel("AT_POINT")
    codes.follow(record)
    for _ in range(3):
        row = [row for row in codes.rows(record)][-1]
        for _ in range(5):
            assert codes.redeem(row, "000000").reason == "wrong_code"
        with codes.begin() as uow:
            facts = BookedParcels(uow).lock(Scope.all_organisations(), row.parcel_id)
            stored = SqlAccessGrants(uow.session, clock.now()).find(row.id)
            issuing(uow, codes.tools).replace(stored, facts, because="locked_out")
    row = codes.live(record, "handover")
    code = codes.code_of(row)

    assert codes.redeem(row, code).reason == "too_many_tries"
    clock.advance(timedelta(minutes=61))
    assert codes.redeem(row, code).accepted


@pytest.mark.parametrize(("option", "limit"), [("source_id", 20), ("location_id", 60)])
def test_guessing_across_parcels_stops_for_a_source_and_a_location(
    parcel, codes, option, limit
) -> None:
    who, wrong = uuid4(), 0
    while wrong < limit:
        record = parcel("AT_POINT")
        codes.follow(record)
        row = codes.live(record, "handover")
        for _ in range(4):
            wrong += codes.redeem(row, "000000", **{option: who}).reason == "wrong_code"
    record = parcel("AT_POINT")
    codes.follow(record)
    row = codes.live(record, "handover")

    assert codes.redeem(row, codes.code_of(row), **{option: who}).reason == "too_many_tries"
    assert codes.redeem(row, codes.code_of(row), **{option: uuid4()}).accepted


def test_guesses_after_a_use_are_counted_too(grant, codes) -> None:
    handover, source = uuid4(), uuid4()
    codes.redeem(grant, codes.code_of(grant), handover)
    reasons = [codes.redeem(grant, "000000", handover, source_id=source).reason for _ in range(16)]
    assert reasons == ["already_used"] * 15 + ["too_many_tries"]


def test_an_expired_code_refuses(grant, codes, clock) -> None:
    code = codes.code_of(grant)
    clock.advance(timedelta(hours=72))

    assert codes.redeem(grant, code).reason == "expired"
    assert codes.rows()[0].code_ciphertext is None


def test_a_deposit_code_works_for_its_rider_only(parcel, codes) -> None:
    locker = Destination("LOCKER", location_id="locker-1")
    record = parcel("OUT_FOR_DELIVERY", route="assigned", destination=locker)
    codes.follow(record)
    row = codes.live(record, "deposit")
    code = codes.code_of(row)

    assert codes.redeem(row, code, rider_id=uuid4()).reason == "wrong_rider"
    assert codes.redeem(row, code).reason == "wrong_rider"
    assert codes.redeem(row, code, rider_id=row.bound_rider_id).accepted


def test_a_hand_over_needs_the_phone_digits(parcel, codes) -> None:
    record = parcel("AT_POINT")
    codes.follow(record)
    row = codes.live(record, "handover")
    code = codes.code_of(row)

    assert codes.redeem(row, code, suffix="1111").reason == "wrong_code"
    with pytest.raises(ValidationFailed):
        codes.redeem(row, code, suffix="56")
    assert codes.redeem(row, code).accepted


def test_a_code_opens_only_its_own_grant(parcel, codes) -> None:
    first, second = parcel("READY"), parcel("READY")
    codes.follow(first)
    codes.follow(second)

    mine, other = codes.live(first, "collect"), codes.live(second, "collect")
    assert codes.redeem(other, codes.code_of(mine)).reason == "wrong_code"
    other.id = uuid4()
    with pytest.raises(NotFound):
        codes.redeem(other, codes.code_of(mine))


def test_a_rotated_key_reads_codes_made_before(grant, codes, parcel) -> None:
    code = codes.code_of(grant)
    codes.tools = AccessGrantTools(GrantKeys(KeyRing.parse(f"2:{'n' * 32},1:{'g' * 32}")))
    record = parcel("READY")
    codes.follow(record)
    new = codes.live(record, "collect")

    assert (grant.server_key_id, new.server_key_id) == ("1", "2")
    assert codes.redeem(grant, code).accepted
    assert codes.redeem(new, codes.code_of(new)).accepted
    with pytest.raises(UnreadableCode):
        codes.tools.keys.open(uuid4(), grant.code_ciphertext)


def test_a_stale_save_is_refused(grant, codes) -> None:
    with codes.begin() as uow:
        grants = SqlAccessGrants(uow.session, codes.clock.now())
        stored = grants.find(grant.id)
        stored.grant.revoke(codes.clock.now())
        with pytest.raises((StaleVersion, Conflict)):
            grants.save(replace(stored, version=stored.version + 3))
