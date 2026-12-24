import traceback
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from app.features.access_grants.domain.errors import (
    AccessGrantError,
    DeviceUseRefusedError,
    GrantAlreadyUsedError,
    GrantNotLiveError,
    InvalidGrantError,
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
from app.features.access_grants.domain.sealing import CodeSealer
from easylocker_rules import CodeEntry, InvalidRuleInputError

S = GrantStatus
KEY = bytes(range(32))
NOW = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)
VALID = Validity(NOW, NOW + 12 * HOUR)
LIMITS = GrantLimits(online_cap=72 * HOUR, offline_cap=24 * HOUR, attempt_limit=3)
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


def regenerate(grant: AccessGrant, number=2, now=NOW):
    sealer = CodeSealer(KEY, FixedCodes("777777"))
    validity = Validity(now, now + 12 * HOUR)
    return grant.regenerate(UUID(int=number), validity, SUFFIX, LIMITS, sealer, now)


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


def used(handover=HANDOVER, at=NOW, received=None, riders=frozenset()) -> DeviceUse:
    return DeviceUse(handover, at, received or at, riders)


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
def test_a_device_rejection_counts_only_on_a_live_grant(status) -> None:
    grant = grant_in(status)
    before = grant.attempts
    grant.record_device_rejection()
    assert grant.attempts == before + (status in LIVE)


@pytest.mark.parametrize("status", S)
def test_a_release_made_by_a_device(status) -> None:
    grant = grant_in(status)
    if status is S.LOCKED:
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
        grant.regenerate(UUID(int=2), VALID, SUFFIX, LIMITS, sealer, NOW)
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
    grant = grant_in(S.ISSUED)
    grant.redeem(WRONG, HANDOVER, KEY, NOW)
    grant.record_device_rejection()
    assert grant.redeem(RIGHT, HANDOVER, KEY, NOW).result is RedeemResult.ACCEPTED
    assert grant.attempts == 2


def test_device_rejections_and_server_rejections_share_one_limit() -> None:
    grant = grant_in(S.PUSHED)
    grant.redeem(WRONG, HANDOVER, KEY, NOW)
    grant.record_device_rejection()
    assert GrantLocked(grant.id) in grant.record_device_rejection()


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
    assert grant.as_custody_grant(24 * HOUR).purpose == purpose.name


def test_required_parts_are_checked_at_issue() -> None:
    with pytest.raises(InvalidGrantError):
        issue(suffix=None)
    with pytest.raises(InvalidGrantError):
        scope(GrantPurpose.TRANSFER, leg_id=None)
    with pytest.raises(InvalidRuleInputError):
        issue(limits=GrantLimits(72 * HOUR, 24 * HOUR, attempt_limit=0))


@pytest.mark.parametrize("code", ["48291", "4829150", "48291a", "٤٨٢٩١٥"])
def test_a_generator_that_breaks_the_code_format_is_refused_without_naming_the_code(code) -> None:
    with pytest.raises(InvalidGrantError) as caught:
        issue(code=code)
    assert code not in "".join(traceback.format_exception_only(caught.type, caught.value))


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
        assert repr(KEY) not in text


def test_the_plain_code_is_not_kept_on_the_grant() -> None:
    issued = issue()
    assert issued.entry == RIGHT
    assert not any(CODE in str(value) for value in vars(issued.grant).values())
    assert CODE not in str(vars(issued.grant.sealed))
