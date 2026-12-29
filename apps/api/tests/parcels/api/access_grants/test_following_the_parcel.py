from dataclasses import replace
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from psycopg.errors import CheckViolation, UniqueViolation

from app.features.access_grants.commands.issuing import GrantAsked
from app.features.access_grants.domain.grant import DeliveryMode, GrantPurpose, GrantScope
from app.features.access_grants.domain.holder import CodeHolder, HolderKind
from app.features.parcels.domain.values import ConfirmedPhone, Destination
from app.features.parcels.fakes import LOCKER
from app.shared.errors import Conflict, NotFound


def purposes(rows) -> list[tuple[str, str]]:
    return sorted((row.purpose, row.status) for row in rows if row.code_ciphertext)


def test_a_booked_parcel_whose_fee_is_not_settled_gets_no_code(seller, codes, inbox) -> None:
    seller.book()
    codes.deliver()

    assert codes.rows() == []
    assert inbox.messages == []


def test_the_seller_receives_the_collect_code(parcel, codes, inbox, seller) -> None:
    record = parcel("READY")
    codes.follow(record)
    codes.deliver()

    row = codes.live(record, "collect")
    ((_, message),) = inbox.messages
    assert (message.holder.kind.value, str(message.holder.id)) == (
        "seller",
        seller.organisation_id,
    )
    assert message.code.reveal() == codes.code_of(row)
    assert str(row.leg_id) == record.route.legs[0].id


def test_the_recipient_alone_receives_the_hand_over_code(parcel, codes, inbox) -> None:
    record = parcel("AT_POINT")
    codes.follow(record)
    codes.deliver()

    ((_, message),) = inbox.messages
    assert (message.purpose.value, message.holder.kind.value) == ("handover", "recipient")
    assert message.holder.id == UUID(record.id)
    assert message.code.reveal() == codes.code_of(codes.live(record, "handover"))


def test_the_bound_rider_receives_the_deposit_code_and_the_recipient_none_yet(
    parcel, codes, inbox
) -> None:
    record = parcel(
        "OUT_FOR_DELIVERY",
        route="assigned",
        destination=Destination("LOCKER", location_id="locker-1"),
    )
    assert record.destination.location_id == LOCKER
    codes.follow(record)
    codes.deliver()

    held = {message.purpose.value: message.holder for _, message in inbox.messages}
    rider = record.route.open_legs[0].carrier.rider_id
    assert set(held) == {"deposit"}
    assert codes.live(record, "handover")
    assert (held["deposit"].kind.value, str(held["deposit"].id)) == ("rider", rider)
    assert str(codes.live(record, "deposit").bound_rider_id) == rider


def test_the_recipient_of_a_locker_hears_once_the_parcel_is_in_it(parcel, codes, inbox) -> None:
    locker = Destination("LOCKER", location_id="locker-1")
    record = parcel("IN_LOCKER", destination=locker)
    for _ in range(2):
        codes.follow(record)
    codes.deliver()

    [(_, message)] = inbox.messages
    assert (message.purpose.value, message.holder.kind.value) == ("handover", "recipient")


def test_the_seller_receives_the_return_code(parcel, codes, inbox) -> None:
    record = parcel("RETURNING", route="return")
    codes.follow(record)
    codes.deliver()

    assert purposes(codes.rows(record)) == [("return", "issued")]
    assert inbox.messages[0][1].holder.kind.value == "seller"


def test_hearing_twice_makes_one_code(parcel, codes, inbox) -> None:
    record = parcel("AT_POINT")
    for _ in range(3):
        codes.follow(record)
    codes.deliver()

    assert len(codes.rows(record)) == len(inbox.messages) == 1


def test_codes_the_parcel_no_longer_needs_are_revoked_and_cleared(parcel, codes, moved) -> None:
    record = parcel("READY")
    codes.follow(record)
    moved(record, status="CANCELLED")

    (row,) = codes.rows(record)
    assert (row.status, row.code_ciphertext) == ("revoked", None)


def test_a_message_that_waited_too_long_sends_nothing(parcel, codes, inbox, moved) -> None:
    record = parcel("READY")
    codes.follow(record)
    moved(record, status="CANCELLED")
    codes.deliver()

    assert inbox.messages == []


def test_a_corrected_phone_replaces_the_recipients_code(parcel, codes, moved) -> None:
    record = parcel("AT_POINT")
    codes.follow(record)
    old = codes.live(record, "handover")
    moved(record, recipient=replace(record.recipient, phone=ConfirmedPhone("+254712340000")))

    new = codes.live(record, "handover")
    assert (new.generation, new.id != old.id) == (2, True)
    assert not codes.redeem(new, codes.code_of(new), suffix="5678").accepted
    assert codes.redeem(new, codes.code_of(new), suffix="0000").accepted


def test_the_worker_closes_a_code_whose_time_is_over_and_makes_the_next(
    parcel, codes, clock
) -> None:
    record = parcel("AT_POINT")
    codes.follow(record)
    clock.advance(timedelta(hours=72))

    assert (codes.expire(), codes.expire()) == (1, 0)
    (old,) = codes.rows(record)
    assert (old.status, old.code_ciphertext) == ("expired", None)
    codes.deliver()
    new = codes.live(record, "handover")
    assert new.generation == 2


@pytest.mark.parametrize(
    ("status", "route", "purpose"),
    [("AT_POINT", None, "handover"), ("READY", None, "collect"), ("RETURNING", "return", "return")],
)
def test_waiting_alone_never_uses_up_the_codes(
    parcel, codes, clock, query, status, route, purpose
) -> None:
    record = parcel(status, **({"route": route} if route else {}))
    codes.follow(record)
    for _ in range(8):
        clock.advance(timedelta(hours=73))
        codes.expire()
        codes.follow(record)

    row = codes.live(record, purpose)
    assert row.generation == 9
    assert codes.redeem(row, codes.code_of(row)).accepted
    assert not query("SELECT 1 FROM audit_entry WHERE action = 'access_grant.limit_reached'")


def try_wrongly(codes, record, clock, times: int) -> None:
    """One wrong try on each of that many codes, which then run out."""
    for _ in range(times):
        codes.redeem(codes.live(record, "handover"), "000000")
        clock.advance(timedelta(hours=73))
        codes.expire()
        codes.follow(record)


def test_a_hand_off_has_a_last_code_once_someone_guesses(parcel, codes, clock, query) -> None:
    record = parcel("AT_POINT")
    codes.follow(record)
    try_wrongly(codes, record, clock, times=4)
    clock.advance(timedelta(hours=73))
    codes.follow(record)
    try_wrongly(codes, record, clock, times=1)

    codes.follow(record)
    assert not any(row.code_ciphertext for row in codes.rows(record))
    assert max(row.generation for row in codes.rows(record)) == 6
    assert query("SELECT 1 FROM audit_entry WHERE action = 'access_grant.limit_reached'")


def test_a_try_that_a_device_reports_late_still_counts(parcel, codes, clock) -> None:
    record = parcel("AT_POINT")
    codes.follow(record)
    for _ in range(5):
        row = codes.live(record, "handover")
        device_id, _ = codes.armed(row, record)
        clock.advance(timedelta(hours=73))
        codes.expire()
        with codes.custody() as custody:
            assert custody.reject(row.id, device_id, 1)
        if row.generation < 5:
            codes.follow(record)

    codes.follow(record)
    assert not any(row.code_ciphertext for row in codes.rows(record))


def test_a_corrected_phone_after_the_last_code_waits_for_a_person(
    parcel, codes, clock, moved
) -> None:
    record = parcel("AT_POINT")
    codes.follow(record)
    try_wrongly(codes, record, clock, times=4)
    old = codes.live(record, "handover")
    code = codes.code_of(old)
    codes.redeem(old, "000000")
    moved(record, recipient=replace(record.recipient, phone=ConfirmedPhone("+254712340000")))

    assert codes.rows(record)[-1].status == "locked"
    assert codes.redeem(old, code).reason == "locked"


def transfer(record, leg_id=None, holder=None) -> GrantAsked:
    leg = leg_id or UUID(record.route.open_legs[0].id)
    rider = CodeHolder(HolderKind.RIDER, holder or uuid4())
    scope = GrantScope(UUID(record.id), GrantPurpose.TRANSFER, DeliveryMode.OFFLINE, leg, rider.id)
    return GrantAsked(scope, rider)


def test_a_transfer_code_is_asked_for_once(parcel, codes) -> None:
    record = parcel("AT_HUB", route="assigned")
    asked = transfer(record)

    assert codes.issue(asked) == codes.issue(asked)
    with pytest.raises(Conflict) as other:
        codes.issue(transfer(record))
    assert other.value.code == "grant_exists"


def test_a_code_the_parcel_makes_itself_cannot_be_asked_for(parcel, codes) -> None:
    record = parcel("AT_POINT")
    scope = GrantScope(UUID(record.id), GrantPurpose.HANDOVER, DeliveryMode.OFFLINE, None, None)

    with pytest.raises(Conflict):
        codes.issue(GrantAsked(scope, CodeHolder(HolderKind.RECIPIENT, UUID(record.id))))


def test_no_transfer_for_a_leg_of_another_parcel_or_one_that_ended(parcel, codes) -> None:
    record, other = parcel("AT_HUB", route="assigned"), parcel("AT_HUB", route="assigned")
    with pytest.raises(Conflict):
        codes.issue(transfer(record, UUID(other.route.open_legs[0].id)))
    with pytest.raises(Conflict):
        codes.issue(transfer(parcel("LOST"), uuid4()))
    unknown = GrantScope(uuid4(), GrantPurpose.TRANSFER, DeliveryMode.OFFLINE, uuid4(), None)
    with pytest.raises(NotFound):
        codes.issue(GrantAsked(unknown, CodeHolder(HolderKind.RIDER, uuid4())))


def test_the_database_refuses_a_second_live_grant(parcel, codes, database) -> None:
    """Without a leg too, where plain uniqueness would let NULLs repeat."""
    record = parcel("AT_POINT")
    codes.follow(record)
    row = codes.live(record, "handover")
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute(
            "CREATE TEMP TABLE twin AS SELECT * FROM access_grant WHERE id = %s", [row.id]
        )
        connection.execute("UPDATE twin SET id = gen_random_uuid()")
        with pytest.raises(UniqueViolation, match="uq_access_grant_live"):
            connection.execute("INSERT INTO access_grant SELECT * FROM twin")


@pytest.mark.parametrize(
    "change",
    [
        "status = 'expired'",
        "code_ciphertext = NULL",
        "status = 'consumed', code_ciphertext = NULL",
        "holder_kind = 'seller'",
        "verifier = 'short'",
        "attempts = attempt_limit + 1",
    ],
)
def test_the_database_refuses_a_grant_that_cannot_be(parcel, codes, database, change) -> None:
    codes.follow(parcel("AT_POINT"))
    with (
        database.cluster.connect_admin(database.name) as connection,
        pytest.raises(CheckViolation),
    ):
        connection.execute(f"UPDATE access_grant SET {change}")  # noqa: S608


def test_a_corrected_phone_with_the_same_ending_also_replaces_the_code(
    parcel, codes, inbox, moved
) -> None:
    record = parcel("AT_POINT")
    codes.follow(record)
    codes.deliver()
    old = codes.live(record, "handover")
    old_code = codes.code_of(old)
    moved(record, recipient=replace(record.recipient, phone=ConfirmedPhone("+254722345678")))
    codes.deliver()

    assert codes.live(record, "handover").generation == 2
    assert not codes.redeem(old, old_code, suffix="5678").accepted
    assert len(inbox.messages) == 2
