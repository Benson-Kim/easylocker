from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import cast
from uuid import UUID

from app.features.access_grants.domain.errors import (
    DeviceUseRefusedError,
    GrantAlreadyUsedError,
    GrantNotLiveError,
    InvalidGrantError,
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
from app.features.access_grants.domain.sealing import CodeSealer
from app.features.access_grants.domain.times import duration_ms, to_ms
from easylocker_rules import (
    ArmedGrant,
    CodeEntry,
    Grant,
    GrantTerms,
    GrantUse,
    VerifierState,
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


@dataclass(frozen=True)
class IssuedGrant:
    """The only place the plain code exists. Encrypt it for resending, then drop it."""

    grant: "AccessGrant"
    entry: CodeEntry = field(repr=False)
    events: tuple[GrantEvent, ...] = ()


@dataclass
class AccessGrant:
    id: UUID
    scope: GrantScope
    validity: Validity
    sealed: ArmedGrant = field(repr=False)
    status: GrantStatus = GrantStatus.ISSUED
    attempts: int = 0
    acknowledged_by_device: dict[UUID, bool] = field(default_factory=dict)
    consumed_handover_id: UUID | None = None
    consumed_at: datetime | None = None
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
    ) -> IssuedGrant:
        validity.ensure_within(limits.cap_for(scope.delivery_mode), now)
        if scope.purpose is GrantPurpose.HANDOVER and phone_suffix is None:
            raise InvalidGrantError("a handover grant needs the recipient's phone suffix")
        terms = GrantTerms(
            str(grant_id),
            to_ms(validity.not_before),
            to_ms(validity.expires_at),
            limits.attempt_limit,
        )
        entry, sealed = sealer.seal(terms, phone_suffix)
        return IssuedGrant(cls(grant_id, scope, validity, sealed), entry, (GrantIssued(grant_id),))

    def is_armed_on(self, device_id: UUID, now: datetime) -> bool:
        return self._is_live(now) and self.acknowledged_by_device.get(device_id, False)

    def push(self, device_id: UUID, now: datetime) -> None:
        if self.scope.delivery_mode is not DeliveryMode.OFFLINE:
            raise InvalidGrantError("only an offline grant is sent to devices")
        if not self._is_live(now):
            raise GrantNotLiveError("this grant can no longer be sent to a device")
        self.acknowledged_by_device.setdefault(device_id, False)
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
        server_key: bytes,
        now: datetime,
        rider_id: UUID | None = None,
    ) -> Redemption:
        if self.status not in _LIVE:
            return Redemption(_CLOSED_RESULT[self.status])
        if self.scope.bound_rider_id not in (None, rider_id):
            return Redemption(RedeemResult.WRONG_RIDER)
        grant_id = self.sealed.terms.grant_id
        remembered = VerifierState().with_use(grant_id, GrantUse(self.attempts))
        checked = verify_handover_code(server_key, self.sealed, entry, remembered, to_ms(now))
        result = RedeemResult(checked.outcome.lower())
        self.attempts = checked.state.use_of(grant_id).failed_attempts
        if result is RedeemResult.ACCEPTED:
            return Redemption(result, self._consume(handover_id, now))
        if result is RedeemResult.EXPIRED:
            self.status = GrantStatus.EXPIRED
        return Redemption(result, self._lock_at_limit())

    def record_device_rejection(self) -> tuple[GrantEvent, ...]:
        """A device reported a wrong code against this grant."""
        if self.status not in _LIVE:
            return ()
        self.attempts += 1
        return self._lock_at_limit()

    def record_device_use(
        self, use: DeviceUse, allowance: DeviceUseAllowance
    ) -> tuple[GrantEvent, ...]:
        """Consume for a release that already happened. Reported again it changes nothing."""
        if self.status is GrantStatus.CONSUMED:
            if self.consumed_handover_id == use.handover_id:
                return ()
            raise GrantAlreadyUsedError("this grant was used for another handover")
        if self.scope.bound_rider_id not in (None, *use.rider_ids):
            raise DeviceUseRefusedError("this grant is bound to another rider")
        rule_grant = self.as_custody_grant(allowance.offline_cap)
        if rule_grant.locked or not rule_grant.in_time(
            to_ms(use.effective_at), to_ms(use.received_at), duration_ms(allowance.clock_skew)
        ):
            raise DeviceUseRefusedError("the grant did not cover this use")
        was_revoked = self.revoked_at is not None
        events = self._consume(use.handover_id, use.effective_at)
        if was_revoked:
            events = (*events, KnownRiskUse(self.id, use.handover_id))
        return events

    def revoke(self, now: datetime) -> tuple[GrantEvent, ...]:
        if self.status is GrantStatus.REVOKED:
            return ()
        if not self._is_live(now):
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
    ) -> IssuedGrant:
        """A new code for the same purpose. The old one stops working in the same step."""
        if self.status not in _REPLACEABLE or self.replaced_by is not None:
            raise GrantNotLiveError("a used, revoked or replaced grant cannot be regenerated")
        if grant_id == self.id:
            raise InvalidGrantError("a regenerated grant needs its own id")
        fresh = AccessGrant.issue(grant_id, self.scope, validity, phone_suffix, limits, sealer, now)
        retired = self.revoke(now) if self._is_live(now) else self._device_revocations()
        self.replaced_by = grant_id
        self.revoked_at = now
        return IssuedGrant(fresh.grant, fresh.entry, (*retired, *fresh.events))

    def expire(self, now: datetime) -> bool:
        if self.status not in _LIVE or self._is_live(now):
            return False
        self.status = GrantStatus.EXPIRED
        return True

    def as_custody_grant(self, offline_cap: timedelta) -> Grant:
        """The view the shared custody rule judges."""
        scope = self.scope
        return Grant(
            id=str(self.id),
            parcel_id=str(scope.parcel_id),
            leg_id=str(scope.leg_id) if scope.leg_id else None,
            purpose=cast(RulePurpose, scope.purpose.value.upper()),
            not_before_ms=self.sealed.terms.not_before_ms,
            expires_at_ms=self.sealed.terms.expires_at_ms,
            offline_cap_ms=duration_ms(offline_cap),
            bound_rider_id=str(scope.bound_rider_id) if scope.bound_rider_id else None,
            consumed=self.status is GrantStatus.CONSUMED,
            consumed_handover_id=(
                str(self.consumed_handover_id) if self.consumed_handover_id else None
            ),
            revoked=self.revoked_at is not None,
            locked=self.status is GrantStatus.LOCKED,
        )

    def _is_live(self, now: datetime) -> bool:
        return self.status in _LIVE and to_ms(now) < self.sealed.terms.expires_at_ms

    def _consume(self, handover_id: UUID, at: datetime) -> tuple[GrantEvent, ...]:
        self.status = GrantStatus.CONSUMED
        self.consumed_handover_id = handover_id
        self.consumed_at = at
        return (GrantConsumed(self.id, handover_id), *self._device_revocations())

    def _lock_at_limit(self) -> tuple[GrantEvent, ...]:
        if self.status not in _LIVE or self.attempts < self.sealed.terms.attempt_limit:
            return ()
        self.status = GrantStatus.LOCKED
        return (GrantLocked(self.id), *self._device_revocations())

    def _device_revocations(self) -> tuple[GrantEvent, ...]:
        return tuple(
            DeviceRevocationDue(self.id, device_id) for device_id in self.acknowledged_by_device
        )
