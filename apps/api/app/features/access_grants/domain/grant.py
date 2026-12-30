from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from hmac import compare_digest
from typing import cast
from uuid import UUID

from app.features.access_grants.domain.errors import (
    DeviceUseRefusedError,
    GrantAlreadyUsedError,
    GrantNotLiveError,
    InvalidGrantError,
    TooManyCodesError,
)
from app.features.access_grants.domain.events import (
    DeviceRevocationDue,
    GrantConsumed,
    GrantEvent,
    GrantIssued,
    GrantLocked,
    GrantRevoked,
    KnownRiskUse,
)
from app.features.access_grants.domain.sealing import CodeSealer, ServerKey
from app.features.access_grants.domain.times import duration_ms, to_ms
from easylocker_rules import (
    ArmedGrant,
    CodeEntry,
    Grant,
    GrantTerms,
    GrantUse,
    InvalidRuleInputError,
    VerifierState,
    make_verifier,
    verify_handover_code,
)
from easylocker_rules.custody import GrantPurpose as RulePurpose


class GrantStatus(str, Enum):
    ISSUED = "issued"
    PUSHED = "pushed"
    ARMED = "armed"
    CONSUMED = "consumed"
    REVOKED = "revoked"
    LOCKED = "locked"
    EXPIRED = "expired"


class GrantPurpose(str, Enum):
    COLLECT = "collect"
    TRANSFER = "transfer"
    DEPOSIT = "deposit"
    HANDOVER = "handover"
    RETURN = "return"
    SERVICE = "service"


class DeliveryMode(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"


class RedeemResult(str, Enum):
    ACCEPTED = "accepted"
    WRONG_CODE = "wrong_code"
    WRONG_RIDER = "wrong_rider"
    ALREADY_USED = "already_used"
    LOCKED = "locked"
    REVOKED = "revoked"
    NOT_YET_VALID = "not_yet_valid"
    EXPIRED = "expired"


_LIVE = frozenset({GrantStatus.ISSUED, GrantStatus.PUSHED, GrantStatus.ARMED})
_REPLACEABLE = _LIVE | {GrantStatus.LOCKED, GrantStatus.EXPIRED}
_NEEDS_LEG = frozenset(
    {GrantPurpose.COLLECT, GrantPurpose.TRANSFER, GrantPurpose.DEPOSIT, GrantPurpose.RETURN}
)
_CLOSED_RESULT = {
    GrantStatus.CONSUMED: RedeemResult.ALREADY_USED,
    GrantStatus.REVOKED: RedeemResult.REVOKED,
    GrantStatus.LOCKED: RedeemResult.LOCKED,
    GrantStatus.EXPIRED: RedeemResult.EXPIRED,
}


@dataclass(frozen=True)
class GrantLimits:
    online_cap: timedelta
    offline_cap: timedelta
    attempt_limit: int
    max_codes: int
    """How many codes of one hand-off may have had a wrong try before a person is checked."""

    def cap_for(self, mode: DeliveryMode) -> timedelta:
        return self.offline_cap if mode is DeliveryMode.OFFLINE else self.online_cap


@dataclass(frozen=True)
class GrantScope:
    """What a grant opens and for whom. A regenerated grant keeps it."""

    parcel_id: UUID
    purpose: GrantPurpose
    delivery_mode: DeliveryMode
    leg_id: UUID | None = None
    bound_rider_id: UUID | None = None

    def __post_init__(self) -> None:
        if self.leg_id is None and self.purpose in _NEEDS_LEG:
            raise InvalidGrantError("this purpose needs a leg")


@dataclass(frozen=True)
class Validity:
    not_before: datetime
    expires_at: datetime

    def ensure_within(self, cap: timedelta, now: datetime) -> None:
        start, end = to_ms(self.not_before), to_ms(self.expires_at)
        if end <= start or end <= to_ms(now):
            raise InvalidGrantError("the grant would never be valid")
        if end - to_ms(now) > duration_ms(cap):
            raise InvalidGrantError("the grant would outlive the cap for its delivery mode")


@dataclass(frozen=True)
class DeviceUse:
    """A release a device already made, as judged by the custody rule."""

    device_id: UUID
    handover_id: UUID
    effective_at: datetime
    received_at: datetime
    rider_ids: frozenset[UUID] = frozenset()


@dataclass(frozen=True)
class DeviceUseAllowance:
    offline_cap: timedelta
    clock_skew: timedelta


@dataclass(frozen=True)
class Redemption:
    """Save the grant whatever the result: a wrong code is counted on it."""

    result: RedeemResult
    events: tuple[GrantEvent, ...] = ()


class IssuedGrant:
    """The only place the plain code exists. Encrypt it for resending, then drop it.

    Not a dataclass, so that `asdict` cannot write the code out, and it refuses to be pickled.
    """

    __slots__ = ("entry", "events", "grant")

    def __init__(
        self, grant: "AccessGrant", entry: CodeEntry, events: tuple[GrantEvent, ...]
    ) -> None:
        self.grant = grant
        self.entry = entry
        self.events = events

    def __repr__(self) -> str:
        return f"IssuedGrant(grant_id={self.grant.id})"

    def __reduce_ex__(self, protocol: object) -> str:
        raise TypeError("a fresh code cannot be serialised")


@dataclass
class AccessGrant:
    id: UUID
    scope: GrantScope
    validity: Validity
    sealed: ArmedGrant = field(repr=False)
    server_key_id: str
    generation: int = 1
    status: GrantStatus = GrantStatus.ISSUED
    attempts: int = 0
    acknowledged_by_device: dict[UUID, bool] = field(default_factory=dict)
    last_rejection_by_device: dict[UUID, int] = field(default_factory=dict)
    consumed_handover_id: UUID | None = None
    consumed_at: datetime | None = None
    custody_event_due: bool = False
    locked_at: datetime | None = None
    revoked_at: datetime | None = None
    replaced_by: UUID | None = None

    @classmethod
    def issue(
        cls,
        grant_id: UUID,
        scope: GrantScope,
        validity: Validity,
        phone_suffix: str | None,
        limits: GrantLimits,
        sealer: CodeSealer,
        now: datetime,
        generation: int = 1,
    ) -> IssuedGrant:
        validity.ensure_within(limits.cap_for(scope.delivery_mode), now)
        if scope.purpose is GrantPurpose.HANDOVER and phone_suffix is None:
            raise InvalidGrantError("a handover grant needs the recipient's phone suffix")
        try:
            terms = GrantTerms(
                str(grant_id),
                to_ms(validity.not_before),
                to_ms(validity.expires_at),
                limits.attempt_limit,
            )
        except InvalidRuleInputError:
            raise InvalidGrantError("the attempt limit is out of range") from None
        entry, sealed = sealer.seal(terms, phone_suffix)
        grant = cls(grant_id, scope, validity, sealed, sealer.key.id, generation)
        return IssuedGrant(grant, entry, (GrantIssued(grant_id),))

    @property
    def is_live(self) -> bool:
        """By its status. Its time may be over before anyone has closed it."""
        return self.status in _LIVE

    def has_expired(self, now: datetime) -> bool:
        return to_ms(now) >= self.sealed.terms.expires_at_ms

    def confirms(self, entry: CodeEntry, handover_id: UUID, server_key: ServerKey) -> bool:
        """Whether this is the same code typed again for the hand-off it was just used for, as
        when an answer was lost. It changes nothing."""
        if server_key.id != self.server_key_id:
            raise InvalidGrantError("the grant was sealed with another key")
        if not self.custody_event_due or self.consumed_handover_id != handover_id:
            return False
        try:
            typed = make_verifier(server_key.secret, self.sealed.terms, entry)
        except InvalidRuleInputError:
            return False
        return compare_digest(typed, self.sealed.verifier)

    def is_armed_on(self, device_id: UUID, now: datetime) -> bool:
        return self._is_live(now) and self.acknowledged_by_device.get(device_id, False)

    def push(self, device_id: UUID, now: datetime) -> None:
        if self.scope.delivery_mode is not DeliveryMode.OFFLINE:
            raise InvalidGrantError("only an offline grant is sent to devices")
        if not self._is_live(now):
            raise GrantNotLiveError("this grant can no longer be sent to a device")
        self.acknowledged_by_device[device_id] = False
        if self.status is GrantStatus.ISSUED:
            self.status = GrantStatus.PUSHED

    def acknowledge(self, device_id: UUID, now: datetime) -> bool:
        """False when the acknowledgement comes too late to arm anything."""
        if device_id not in self.acknowledged_by_device:
            raise InvalidGrantError("this grant was never sent to that device")
        if not self._is_live(now):
            return False
        self.acknowledged_by_device[device_id] = True
        self.status = GrantStatus.ARMED
        return True

    def redeem(
        self,
        entry: CodeEntry,
        handover_id: UUID,
        server_key: ServerKey,
        now: datetime,
        rider_id: UUID | None = None,
    ) -> Redemption:
        """The custody event that follows names the same `handover_id` and is not a second use."""
        if server_key.id != self.server_key_id:
            raise InvalidGrantError("the grant was sealed with another key")
        if self.status not in _LIVE:
            return Redemption(_CLOSED_RESULT[self.status])
        if self.scope.bound_rider_id not in (None, rider_id):
            return Redemption(RedeemResult.WRONG_RIDER)
        grant_id = self.sealed.terms.grant_id
        remembered = VerifierState().with_use(grant_id, GrantUse(self.attempts))
        checked = verify_handover_code(
            server_key.secret, self.sealed, entry, remembered, to_ms(now)
        )
        result = RedeemResult(checked.outcome.lower())
        self.attempts = checked.state.use_of(grant_id).failed_attempts
        if result is RedeemResult.ACCEPTED:
            self.custody_event_due = True
            return Redemption(result, self._consume(handover_id, now))
        if result is RedeemResult.EXPIRED:
            self.status = GrantStatus.EXPIRED
        return Redemption(result, self._lock_at_limit(now))

    def record_device_rejection(
        self, device_id: UUID, sequence: int, now: datetime
    ) -> tuple[GrantEvent, ...]:
        """A device reported a wrong code. Its events arrive in sequence, so a repeat is older. A
        try is counted also when the grant was closed before the device could report it, because
        the count decides how many codes may follow."""
        self._require_sent_to(device_id)
        if (
            self.status is GrantStatus.CONSUMED
            or self.attempts >= self.sealed.terms.attempt_limit
            or sequence <= self.last_rejection_by_device.get(device_id, 0)
        ):
            return ()
        self.last_rejection_by_device[device_id] = sequence
        self.attempts += 1
        return self._lock_at_limit(now)

    def record_device_use(
        self, use: DeviceUse, allowance: DeviceUseAllowance
    ) -> tuple[GrantEvent, ...]:
        """Consume for a release that already happened. Reported again it changes nothing.

        What the server decided after the code was used does not undo the release.
        """
        if self.status is GrantStatus.CONSUMED:
            if self.consumed_handover_id != use.handover_id:
                raise GrantAlreadyUsedError("this grant was used for another handover")
            self.custody_event_due = False
            return ()
        self._require_sent_to(use.device_id)
        if self.scope.bound_rider_id not in (None, *use.rider_ids):
            raise DeviceUseRefusedError("this grant is bound to another rider")
        rule_grant = self._as_rule_grant(use.device_id, use.handover_id, allowance.offline_cap)
        effective_ms = to_ms(use.effective_at)
        if rule_grant.refuses_as_locked(effective_ms) or not rule_grant.in_time(
            effective_ms, to_ms(use.received_at), duration_ms(allowance.clock_skew)
        ):
            raise DeviceUseRefusedError("the grant did not cover this use")
        events = self._consume(use.handover_id, use.effective_at)
        if rule_grant.is_known_risk:
            events = (*events, KnownRiskUse(self.id, use.handover_id, self.replaced_by))
        return events

    def revoke(self, now: datetime) -> tuple[GrantEvent, ...]:
        if self.status is GrantStatus.REVOKED:
            return ()
        if self.expire(now):
            return self._device_revocations()
        if self.status not in _LIVE:
            raise GrantNotLiveError("only a live grant can be revoked")
        self.status = GrantStatus.REVOKED
        self.revoked_at = now
        return (GrantRevoked(self.id), *self._device_revocations())

    def regenerate(
        self,
        grant_id: UUID,
        validity: Validity,
        phone_suffix: str | None,
        limits: GrantLimits,
        sealer: CodeSealer,
        now: datetime,
        *,
        codes_tried: int,
        person_checked: bool = False,
    ) -> IssuedGrant:
        """A new code for the same purpose. The old one stops working in the same step.
        codes_tried and person_checked are explained at may_be_followed."""
        if self.status not in _REPLACEABLE or self.replaced_by is not None:
            raise GrantNotLiveError("a used, revoked or replaced grant cannot be regenerated")
        if not person_checked and not self.may_be_followed(limits, codes_tried):
            raise TooManyCodesError("support has to check the parties before another code")
        if grant_id == self.id:
            raise InvalidGrantError("a regenerated grant needs its own id")
        fresh = AccessGrant.issue(
            grant_id,
            self.scope,
            validity,
            phone_suffix,
            limits,
            sealer,
            now,
            self.generation + 1,
        )
        retired = self.revoke(now) if self.status in _LIVE else self._device_revocations()
        self.replaced_by = grant_id
        self.revoked_at = now
        return IssuedGrant(fresh.grant, fresh.entry, (*retired, *fresh.events))

    @property
    def can_be_replaced(self) -> bool:
        return self.status in _REPLACEABLE

    def may_be_followed(self, limits: GrantLimits, codes_tried: int) -> bool:
        """Whether another code may be made without a person checking who asks. codes_tried counts
        the codes of this hand-off that had a wrong try, this one included. A code nobody tried
        gives a guesser nothing, so waiting alone never uses one up."""
        return self.attempts == 0 or codes_tried < limits.max_codes

    def stop(self, now: datetime) -> tuple[GrantEvent, ...]:
        """Nothing opens with it any more, and only a person can replace it."""
        if self.status not in _LIVE:
            raise GrantNotLiveError("only a live grant can be stopped")
        return self._lock(now)

    def expire(self, now: datetime) -> bool:
        if self.status not in _LIVE or self._is_live(now):
            return False
        self.status = GrantStatus.EXPIRED
        return True

    def as_custody_grant(
        self, device_id: UUID, handover_id: UUID, offline_cap: timedelta
    ) -> Grant | None:
        """What the shared custody rule judges, for one device's report of one handover.

        None, so that the rule refuses it, when that device never had the grant and the code was
        not typed online for this handover.
        """
        if device_id in self.acknowledged_by_device or self.consumed_handover_id == handover_id:
            return self._as_rule_grant(device_id, handover_id, offline_cap)
        return None

    def _as_rule_grant(self, device_id: UUID, handover_id: UUID, offline_cap: timedelta) -> Grant:
        """Used online, the grant stays unspent for the one custody event it was used for."""
        scope = self.scope
        awaited = self.custody_event_due and self.consumed_handover_id == handover_id
        return Grant(
            id=str(self.id),
            parcel_id=str(scope.parcel_id),
            leg_id=str(scope.leg_id) if scope.leg_id else None,
            purpose=cast(RulePurpose, scope.purpose.value.upper()),
            not_before_ms=self.sealed.terms.not_before_ms,
            expires_at_ms=self.sealed.terms.expires_at_ms,
            offline_cap_ms=duration_ms(offline_cap),
            bound_rider_id=str(scope.bound_rider_id) if scope.bound_rider_id else None,
            consumed=self.status is GrantStatus.CONSUMED and not awaited,
            consumed_handover_id=(
                str(self.consumed_handover_id)
                if self.consumed_handover_id and not awaited
                else None
            ),
            revoked=self.revoked_at is not None,
            locked_at_ms=to_ms(self.locked_at) if self.locked_at else None,
            sent_to_device=device_id in self.acknowledged_by_device,
        )

    def _require_sent_to(self, device_id: UUID) -> None:
        if device_id not in self.acknowledged_by_device:
            raise DeviceUseRefusedError("this grant was never sent to that device")

    def _is_live(self, now: datetime) -> bool:
        return self.status in _LIVE and to_ms(now) < self.sealed.terms.expires_at_ms

    def _consume(self, handover_id: UUID, at: datetime) -> tuple[GrantEvent, ...]:
        self.status = GrantStatus.CONSUMED
        self.consumed_handover_id = handover_id
        self.consumed_at = at
        return (GrantConsumed(self.id, handover_id), *self._device_revocations())

    def _lock_at_limit(self, now: datetime) -> tuple[GrantEvent, ...]:
        if self.status not in _LIVE or self.attempts < self.sealed.terms.attempt_limit:
            return ()
        return self._lock(now)

    def _lock(self, now: datetime) -> tuple[GrantEvent, ...]:
        self.status = GrantStatus.LOCKED
        self.locked_at = now
        return (GrantLocked(self.id), *self._device_revocations())

    def _device_revocations(self) -> tuple[GrantEvent, ...]:
        return tuple(
            DeviceRevocationDue(self.id, device_id) for device_id in self.acknowledged_by_device
        )
