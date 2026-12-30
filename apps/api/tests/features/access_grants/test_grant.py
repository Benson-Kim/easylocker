import pickle
import traceback
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from app.features.access_grants.domain.errors import (
    AccessGrantError,
    DeviceUseRefusedError,
    GrantAlreadyUsedError,
    GrantNotLiveError,
    InvalidGrantError,
    TooManyCodesError,
)
from app.features.access_grants.domain.events import (
    DeviceRevocationDue,
    GrantConsumed,
    GrantIssued,
    GrantLocked,
    GrantRevoked,
    KnownRiskUse,
)
from app.features.access_grants.domain.grant import (
    AccessGrant,
    DeliveryMode,
    DeviceUse,
    DeviceUseAllowance,
    GrantLimits,
    GrantPurpose,
    GrantScope,
    GrantStatus,
    RedeemResult,
    Validity,
)
from app.features.access_grants.domain.guess_guard import (
    GuessLimits,
    GuessScope,
    RecentFailures,
    decide_attempt,
)
from app.features.access_grants.domain.sealing import CodeSealer, ServerKey
from easylocker_rules import (
    CodeEntry,
    CustodyContext,
    CustodyEvent,
    CustodySettings,
    Device,
    Holder,
    Parcel,
    Receipt,
    judge_event,
)

S = GrantStatus
KEY = ServerKey("key-1", bytes(range(32)))
NOW = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)
VALID = Validity(NOW, NOW + 12 * HOUR)
LIMITS = GrantLimits(online_cap=72 * HOUR, offline_cap=24 * HOUR, attempt_limit=3, max_codes=3)
ALLOWANCE = DeviceUseAllowance(offline_cap=24 * HOUR, clock_skew=timedelta(minutes=5))
DEVICE, OTHER_DEVICE = UUID(int=50), UUID(int=51)
HANDOVER, OTHER_HANDOVER = UUID(int=60), UUID(int=61)
RIDER = UUID(int=70)
CODE, SUFFIX = "482915", "5678"
RIGHT, WRONG = CodeEntry(CODE, SUFFIX), CodeEntry("000000", SUFFIX)
LIVE = {S.ISSUED, S.PUSHED, S.ARMED}


class FixedCodes:
    def __init__(self, *codes: str) -> None:
        self.codes = list(codes)

    def new_code(self) -> str:
        return self.codes.pop(0)


def scope(purpose=GrantPurpose.HANDOVER, mode=DeliveryMode.OFFLINE, **changes) -> GrantScope:
    return GrantScope(UUID(int=10), purpose, mode, **{"leg_id": UUID(int=11), **changes})


def issue(grant_scope=None, validity=VALID, suffix=SUFFIX, code=CODE, limits=LIMITS):
    sealer = CodeSealer(KEY, FixedCodes(code))
    return AccessGrant.issue(
        UUID(int=1), grant_scope or scope(), validity, suffix, limits, sealer, NOW
    )


def regenerate(grant: AccessGrant, number=2, now=NOW, tried=1, **options):
    sealer = CodeSealer(KEY, FixedCodes("777777"))
    validity = Validity(now, now + 12 * HOUR)
    return grant.regenerate(
        UUID(int=number), validity, SUFFIX, LIMITS, sealer, now, codes_tried=tried, **options
    )


def grant_in(status, **changes) -> AccessGrant:
    grant = issue(scope(**changes)).grant
    if status is not S.ISSUED:
        grant.push(DEVICE, NOW)
    if status not in {S.ISSUED, S.PUSHED}:
        grant.acknowledge(DEVICE, NOW)
    if status is S.CONSUMED:
        grant.redeem(RIGHT, HANDOVER, KEY, NOW)
    elif status is S.REVOKED:
        grant.revoke(NOW)
    elif status is S.LOCKED:
        for _ in range(3):
            grant.redeem(WRONG, HANDOVER, KEY, NOW)
    elif status is S.EXPIRED:
        grant.expire(VALID.expires_at)
    assert grant.status is status
    return grant


def used(handover=HANDOVER, at=NOW, received=None, riders=frozenset(), device=DEVICE) -> DeviceUse:
    return DeviceUse(device, handover, at, received or at, riders)


@pytest.mark.parametrize("status", S)
def test_push_and_acknowledge(status) -> None:
    grant = grant_in(status)
    if status not in LIVE:
        with pytest.raises(GrantNotLiveError):
            grant.push(OTHER_DEVICE, NOW)
        assert grant.acknowledge(DEVICE, NOW) is False
        assert grant.status is status
        assert not grant.is_armed_on(DEVICE, NOW)
        return
    grant.push(OTHER_DEVICE, NOW)
    assert grant.status is (S.ARMED if status is S.ARMED else S.PUSHED)
    assert not grant.is_armed_on(OTHER_DEVICE, NOW)
    assert grant.acknowledge(OTHER_DEVICE, NOW)
    assert grant.status is S.ARMED
    assert grant.is_armed_on(OTHER_DEVICE, NOW)


@pytest.mark.parametrize(
    ("status", "result"),
    [
        *((live, RedeemResult.ACCEPTED) for live in sorted(LIVE)),
        (S.CONSUMED, RedeemResult.ALREADY_USED),
        (S.REVOKED, RedeemResult.REVOKED),
        (S.LOCKED, RedeemResult.LOCKED),
        (S.EXPIRED, RedeemResult.EXPIRED),
    ],
)
def test_the_right_code_opens_only_a_live_grant(status, result) -> None:
    grant = grant_in(status)
    redemption = grant.redeem(RIGHT, HANDOVER, KEY, NOW)
    assert redemption.result is result
    assert grant.status is (S.CONSUMED if status in LIVE else status)
    assert (GrantConsumed(grant.id, HANDOVER) in redemption.events) == (status in LIVE)


@pytest.mark.parametrize("status", S)
def test_a_wrong_code_counts_only_on_a_live_grant(status) -> None:
    grant = grant_in(status)
    before = grant.attempts
    grant.redeem(WRONG, HANDOVER, KEY, NOW)
    assert grant.attempts == before + (status in LIVE)
    assert grant.status is status


@pytest.mark.parametrize("status", S)
def test_revoke(status) -> None:
    grant = grant_in(status)
    if status in LIVE:
        held = () if status is S.ISSUED else (DeviceRevocationDue(grant.id, DEVICE),)
        assert grant.revoke(NOW) == (GrantRevoked(grant.id), *held)
        assert grant.status is S.REVOKED
    elif status is S.REVOKED:
        assert grant.revoke(NOW) == ()
    else:
        with pytest.raises(GrantNotLiveError):
            grant.revoke(NOW)
        assert grant.status is status


@pytest.mark.parametrize("status", S)
def test_expire(status) -> None:
    grant = grant_in(status)
    just_before = VALID.expires_at - timedelta(milliseconds=1)
    assert grant.expire(just_before) is False
    assert grant.expire(VALID.expires_at) is (status in LIVE)
    assert grant.status is (S.EXPIRED if status in LIVE else status)


@pytest.mark.parametrize("status", S)
def test_a_device_rejection_counts_until_the_grant_is_used_or_locked(status) -> None:
    grant = grant_in(status)
    before = grant.attempts
    if status is S.ISSUED:
        with pytest.raises(DeviceUseRefusedError):
            grant.record_device_rejection(DEVICE, 1, NOW)
        return
    grant.record_device_rejection(DEVICE, 1, NOW)
    grant.record_device_rejection(DEVICE, 1, NOW)
    assert grant.attempts == before + (status not in {S.CONSUMED, S.LOCKED})
    assert grant.status is status


@pytest.mark.parametrize("status", S)
def test_a_release_made_by_a_device(status) -> None:
    grant = grant_in(status)
    if status in {S.LOCKED, S.ISSUED}:
        with pytest.raises(DeviceUseRefusedError):
            grant.record_device_use(used(), ALLOWANCE)
        return
    events = grant.record_device_use(used(), ALLOWANCE)
    assert grant.status is S.CONSUMED
    assert grant.consumed_handover_id == HANDOVER
    assert (KnownRiskUse(grant.id, HANDOVER) in events) == (status is S.REVOKED)
    assert (events == ()) == (status is S.CONSUMED)


@pytest.mark.parametrize("status", S)
def test_regenerate_retires_the_old_grant(status) -> None:
    grant = grant_in(status)
    if status in {S.CONSUMED, S.REVOKED}:
        with pytest.raises(GrantNotLiveError):
            regenerate(grant)
        return
    issued = regenerate(grant)
    assert grant.status is (S.REVOKED if status in LIVE else status)
    assert issued.grant.status is S.ISSUED
    assert issued.grant.scope == grant.scope
    assert issued.events[-1] == GrantIssued(issued.grant.id)
    assert (DeviceRevocationDue(grant.id, DEVICE) in issued.events) == (status is not S.ISSUED)
    assert grant.redeem(RIGHT, HANDOVER, KEY, NOW).result is not RedeemResult.ACCEPTED
    with pytest.raises(GrantNotLiveError):
        regenerate(grant, number=3)


def test_a_failed_regeneration_leaves_the_old_grant_working() -> None:
    grant = grant_in(S.ARMED)
    sealer = CodeSealer(KEY, FixedCodes("12"))
    with pytest.raises(InvalidGrantError):
        grant.regenerate(UUID(int=2), VALID, SUFFIX, LIMITS, sealer, NOW, codes_tried=0)
    assert grant.status is S.ARMED


def test_wrong_codes_lock_at_the_limit_and_the_count_survives() -> None:
    grant = grant_in(S.ARMED)
    results = [grant.redeem(WRONG, HANDOVER, KEY, NOW) for _ in range(3)]
    assert [r.result for r in results] == [RedeemResult.WRONG_CODE] * 3
    assert results[1].events == ()
    assert results[2].events == (GrantLocked(grant.id), DeviceRevocationDue(grant.id, DEVICE))
    assert grant.redeem(RIGHT, HANDOVER, KEY, NOW).result is RedeemResult.LOCKED
    assert (grant.status, grant.attempts) == (S.LOCKED, 3)


def test_the_last_attempt_may_still_be_the_right_code() -> None:
    grant = grant_in(S.PUSHED)
    grant.redeem(WRONG, HANDOVER, KEY, NOW)
    grant.record_device_rejection(DEVICE, 1, NOW)
    assert grant.redeem(RIGHT, HANDOVER, KEY, NOW).result is RedeemResult.ACCEPTED
    assert grant.attempts == 2


def test_device_rejections_and_server_rejections_share_one_limit() -> None:
    grant = grant_in(S.PUSHED)
    grant.redeem(WRONG, HANDOVER, KEY, NOW)
    grant.record_device_rejection(DEVICE, 1, NOW)
    assert GrantLocked(grant.id) in grant.record_device_rejection(DEVICE, 2, NOW)


@pytest.mark.parametrize(
    "entry", [CodeEntry(CODE, None), CodeEntry(CODE, "0000"), CodeEntry("", SUFFIX)]
)
def test_the_code_alone_or_a_wrong_suffix_is_a_wrong_attempt(entry) -> None:
    grant = grant_in(S.ISSUED)
    assert grant.redeem(entry, HANDOVER, KEY, NOW).result is RedeemResult.WRONG_CODE
    assert grant.attempts == 1


def test_a_consumed_grant_refuses_reuse_except_by_its_own_handover() -> None:
    grant = grant_in(S.ARMED, purpose=GrantPurpose.TRANSFER)
    grant.record_device_use(used(), ALLOWANCE)
    assert grant.record_device_use(used(), ALLOWANCE) == ()
    with pytest.raises(GrantAlreadyUsedError):
        grant.record_device_use(used(OTHER_HANDOVER), ALLOWANCE)
    assert grant.redeem(RIGHT, HANDOVER, KEY, NOW).result is RedeemResult.ALREADY_USED
    assert grant.consumed_handover_id == HANDOVER


def test_a_bound_grant_works_only_for_its_rider() -> None:
    bound = {"purpose": GrantPurpose.COLLECT, "bound_rider_id": RIDER}
    grant = grant_in(S.ARMED, **bound)
    for rider in (None, UUID(int=71)):
        result = grant.redeem(RIGHT, HANDOVER, KEY, NOW, rider_id=rider).result
        assert result is RedeemResult.WRONG_RIDER
    with pytest.raises(DeviceUseRefusedError):
        grant.record_device_use(used(), ALLOWANCE)
    assert grant.attempts == 0
    assert grant.redeem(RIGHT, HANDOVER, KEY, NOW, rider_id=RIDER).result is RedeemResult.ACCEPTED


def test_redeem_respects_the_start_and_the_end() -> None:
    grant = issue(validity=Validity(NOW + HOUR, NOW + 2 * HOUR)).grant
    assert grant.redeem(RIGHT, HANDOVER, KEY, NOW).result is RedeemResult.NOT_YET_VALID
    assert grant.status is S.ISSUED
    assert grant.redeem(RIGHT, HANDOVER, KEY, NOW + 2 * HOUR).result is RedeemResult.EXPIRED
    assert (grant.status, grant.attempts) == (S.EXPIRED, 0)


def test_an_offline_release_that_syncs_after_expiry_still_counts() -> None:
    grant = grant_in(S.EXPIRED)
    grant.record_device_use(used(received=NOW + 20 * HOUR), ALLOWANCE)
    assert grant.status is S.CONSUMED


@pytest.mark.parametrize(
    "use",
    [
        used(at=VALID.expires_at + timedelta(minutes=5)),
        used(at=NOW - timedelta(minutes=6)),
        used(received=NOW + 24 * HOUR + timedelta(milliseconds=1)),
    ],
)
def test_a_device_use_outside_the_grant_or_the_offline_cap_is_refused(use) -> None:
    grant = grant_in(S.ARMED)
    with pytest.raises(DeviceUseRefusedError):
        grant.record_device_use(use, ALLOWANCE)
    assert grant.status is S.ARMED


@pytest.mark.parametrize(
    ("mode", "cap"), [(DeliveryMode.OFFLINE, 24 * HOUR), (DeliveryMode.ONLINE, 72 * HOUR)]
)
def test_no_grant_outlives_the_cap_for_its_mode(mode, cap) -> None:
    assert issue(scope(mode=mode), Validity(NOW, NOW + cap)).grant.status is S.ISSUED
    with pytest.raises(InvalidGrantError):
        issue(scope(mode=mode), Validity(NOW, NOW + cap + timedelta(milliseconds=1)))
    with pytest.raises(InvalidGrantError):
        issue(scope(mode=mode), Validity(NOW + HOUR, NOW + cap + HOUR))


@pytest.mark.parametrize(
    "validity",
    [Validity(NOW, NOW), Validity(NOW - 2 * HOUR, NOW - HOUR), Validity(NOW + HOUR, NOW)],
)
def test_a_grant_that_could_never_work_is_refused(validity) -> None:
    with pytest.raises(InvalidGrantError):
        issue(validity=validity)


def test_an_online_grant_never_reaches_a_device() -> None:
    grant = issue(scope(mode=DeliveryMode.ONLINE)).grant
    with pytest.raises(InvalidGrantError):
        grant.push(DEVICE, NOW)


def test_only_a_device_that_was_sent_the_grant_can_acknowledge_it() -> None:
    grant = grant_in(S.PUSHED)
    with pytest.raises(InvalidGrantError):
        grant.acknowledge(OTHER_DEVICE, NOW)
    assert grant.status is S.PUSHED


def test_an_overdue_grant_is_not_armed_even_before_the_clock_job_runs() -> None:
    grant = grant_in(S.ARMED)
    assert not grant.is_armed_on(DEVICE, VALID.expires_at)
    with pytest.raises(GrantNotLiveError):
        grant.push(OTHER_DEVICE, VALID.expires_at)


@pytest.mark.parametrize("purpose", GrantPurpose)
def test_every_purpose_maps_to_the_shared_custody_rule(purpose) -> None:
    grant = issue(scope(purpose)).grant
    grant.push(DEVICE, NOW)
    assert grant.as_custody_grant(DEVICE, HANDOVER, 24 * HOUR).purpose == purpose.name


def test_required_parts_are_checked_at_issue() -> None:
    with pytest.raises(InvalidGrantError):
        issue(suffix=None)
    with pytest.raises(InvalidGrantError):
        scope(GrantPurpose.TRANSFER, leg_id=None)
    with pytest.raises(InvalidGrantError):
        issue(limits=GrantLimits(72 * HOUR, 24 * HOUR, attempt_limit=0, max_codes=3))


@pytest.mark.parametrize("code", ["48291", "4829150", "48291a", "٤٨٢٩١٥", 482915])
def test_a_generator_that_breaks_the_code_format_is_refused_without_naming_the_code(code) -> None:
    with pytest.raises(InvalidGrantError) as caught:
        issue(code=code)
    assert str(code) not in "".join(traceback.format_exception_only(caught.type, caught.value))


def test_no_secret_appears_in_a_repr_or_an_error() -> None:
    issued = issue()
    grant = issued.grant
    sealer = CodeSealer(KEY, FixedCodes(CODE))
    shown = [repr(issued), repr(grant), repr(sealer), repr(grant.redeem(RIGHT, HANDOVER, KEY, NOW))]
    try:
        grant.record_device_use(used(OTHER_HANDOVER), ALLOWANCE)
    except AccessGrantError as error:
        shown.append(repr(error))
    assert len(shown) == 5
    for text in shown:
        assert CODE not in text
        assert SUFFIX not in text
        assert grant.sealed.verifier not in text
        assert repr(KEY.secret) not in text


def test_the_plain_code_is_not_kept_on_the_grant() -> None:
    issued = issue()
    assert issued.entry == RIGHT
    assert not any(CODE in str(value) for value in vars(issued.grant).values())
    assert CODE not in str(vars(issued.grant.sealed))


MINUTE = timedelta(minutes=1)


def test_a_release_made_before_the_device_knew_of_the_lock_counts() -> None:
    grant = grant_in(S.ARMED)
    grant.redeem(WRONG, HANDOVER, KEY, NOW)
    synced = NOW + HOUR
    grant.record_device_rejection(DEVICE, 1, synced)
    grant.record_device_rejection(DEVICE, 2, synced)
    assert grant.status is S.LOCKED

    events = grant.record_device_use(used(at=NOW + MINUTE, received=synced), ALLOWANCE)

    assert grant.status is S.CONSUMED
    assert KnownRiskUse(grant.id, HANDOVER) in events


@pytest.mark.parametrize("wrong", [{"at": NOW + HOUR}, {"at": NOW, "device": OTHER_DEVICE}])
def test_a_use_after_the_lock_or_by_a_device_without_the_grant_is_refused(wrong) -> None:
    grant = grant_in(S.ARMED)
    for _ in range(3):
        grant.redeem(WRONG, HANDOVER, KEY, NOW + HOUR)
    with pytest.raises(DeviceUseRefusedError):
        grant.record_device_use(used(**wrong), ALLOWANCE)
    assert grant.status is S.LOCKED


@pytest.mark.parametrize("mode", DeliveryMode)
def test_a_device_cannot_claim_a_grant_it_was_never_sent(mode) -> None:
    grant = issue(scope(mode=mode)).grant
    with pytest.raises(DeviceUseRefusedError):
        grant.record_device_use(used(), ALLOWANCE)
    assert grant.status is S.ISSUED


def judge(grant: AccessGrant, handover=HANDOVER) -> tuple[str, str | None]:
    shop, scope = Holder("LOCATION", "shop"), grant.scope
    event = CustodyEvent(
        kind="HANDOVER",
        parcel_id=str(scope.parcel_id),
        leg_id=str(scope.leg_id),
        from_holder=shop,
        to_holder=Holder("RECIPIENT", "recipient"),
        handover_id=str(handover),
        grant_id=str(grant.id),
        occurred_at_ms=grant.sealed.terms.not_before_ms,
    )
    received = grant.sealed.terms.not_before_ms + 1_000
    context = CustodyContext(
        device=Device(str(DEVICE), "ACTIVE", None, None, "shop", frozenset(), False),
        parcel=Parcel("AT_POINT", shop),
        leg_kind="LINE_HAUL",
        grant=grant.as_custody_grant(DEVICE, handover, 24 * HOUR),
        paper_code_valid=False,
        applied_handover=None,
        settings=CustodySettings(300_000, 1_800_000, 172_800_000),
    )
    decision = judge_event(event, Receipt(1, True, True, "NEW", received, None), context)
    return decision.outcome, decision.reason


@pytest.mark.parametrize("mode", DeliveryMode)
def test_an_online_handover_is_delivered(mode) -> None:
    grant = issue(scope(mode=mode)).grant
    grant.redeem(RIGHT, HANDOVER, KEY, NOW)

    assert judge(grant, OTHER_HANDOVER) == ("CONFLICT", "BAD_GRANT")
    assert judge(grant) == ("APPLY", None)
    assert grant.record_device_use(used(), ALLOWANCE) == ()
    assert judge(grant) == ("CONFLICT", "GRANT_REUSED")


def test_the_rule_and_the_grant_agree_about_a_device_without_the_grant() -> None:
    assert judge(issue().grant) == ("CONFLICT", "BAD_GRANT")
    assert judge(grant_in(S.ARMED)) == ("APPLY", None)
    assert judge(grant_in(S.CONSUMED), OTHER_HANDOVER) == ("CONFLICT", "GRANT_REUSED")


def test_regenerating_stops_at_the_limit_so_guesses_stay_bounded() -> None:
    grant = grant_in(S.ARMED)
    for number in (2, 3):
        grant.redeem(WRONG, HANDOVER, KEY, NOW)
        grant = regenerate(grant, number, tried=number - 1).grant
    grant.redeem(WRONG, HANDOVER, KEY, NOW)
    with pytest.raises(TooManyCodesError):
        regenerate(grant, 4, tried=3)
    assert (grant.generation, grant.status) == (3, S.ISSUED)
    assert regenerate(grant, 4, tried=3, person_checked=True).grant.generation == 4


def test_a_code_nobody_tried_may_always_be_followed() -> None:
    grant = grant_in(S.EXPIRED)
    assert regenerate(grant, tried=LIMITS.max_codes + 5).grant.status is S.ISSUED


@pytest.mark.parametrize("status", S)
def test_a_stopped_grant_opens_nothing_and_waits_for_a_person(status) -> None:
    grant = grant_in(status)
    if status not in LIVE:
        with pytest.raises(GrantNotLiveError):
            grant.stop(NOW)
        return
    assert grant.stop(NOW)[0] == GrantLocked(grant.id)
    assert grant.redeem(RIGHT, HANDOVER, KEY, NOW).result is RedeemResult.LOCKED


@pytest.mark.parametrize(
    ("failures", "exceeded"),
    [
        ((4, 19, 9), ()),
        ((5, 19, 9), (GuessScope.PARCEL,)),
        ((4, 20, 9), (GuessScope.LOCATION,)),
        ((9, 99, 10), (GuessScope.PARCEL, GuessScope.LOCATION, GuessScope.SOURCE)),
    ],
)
def test_guesses_are_limited_per_parcel_location_and_source(failures, exceeded) -> None:
    decision = decide_attempt(RecentFailures(*failures), GuessLimits(5, 20, 10))
    assert decision.exceeded == exceeded
    assert decision.allowed is (not exceeded)


def test_revoking_an_overdue_grant_expires_it_and_still_tells_the_devices() -> None:
    grant = grant_in(S.ARMED)
    assert grant.revoke(VALID.expires_at) == (DeviceRevocationDue(grant.id, DEVICE),)
    assert grant.status is S.EXPIRED


def test_use_of_a_replaced_grant_names_the_one_that_still_opens() -> None:
    grant = grant_in(S.ARMED)
    fresh = regenerate(grant, now=NOW + HOUR).grant
    events = grant.record_device_use(used(received=NOW + 2 * HOUR), ALLOWANCE)
    assert KnownRiskUse(grant.id, HANDOVER, replaced_by=fresh.id) in events


def test_a_changed_server_key_is_an_error_and_not_a_wrong_code() -> None:
    grant = grant_in(S.ARMED)
    with pytest.raises(InvalidGrantError):
        grant.redeem(RIGHT, HANDOVER, ServerKey("key-2", bytes(32)), NOW)
    assert grant.attempts == 0


def test_a_fresh_code_cannot_be_serialised() -> None:
    issued = issue()
    with pytest.raises(TypeError):
        asdict(issued)
    with pytest.raises(TypeError):
        pickle.dumps(issued)
