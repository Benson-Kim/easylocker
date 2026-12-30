from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import Conflict, Forbidden, NotFound, ValidationFailed
from easylocker_rules import PublicKey

REQUEST_DOMAIN = "easylocker/device-request/v1"


class DeviceKind(str, Enum):
    FIELD_PHONE = "field_phone"
    DESK = "desk"
    LOCKER_CONTROLLER = "locker_controller"
    OPERATIONS = "operations"


PLATFORM_KINDS = frozenset({DeviceKind.LOCKER_CONTROLLER, DeviceKind.OPERATIONS})
"""Only staff who reach every organisation may pair these."""


class DeviceStatus(str, Enum):
    REGISTERED = "registered"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REVOKED = "revoked"


class KeyProtection(str, Enum):
    """Where the signing key lives, in the device's own words."""

    STRONGBOX = "STRONGBOX"
    TEE = "TEE"
    SECURE_HARDWARE = "SECURE_HARDWARE"
    KEYSTORE_SOFTWARE = "KEYSTORE_SOFTWARE"
    APP_MEMORY = "APP_MEMORY"


class RevocationReason(str, Enum):
    KEY_LOST = "KEY_LOST"
    REPORTED_LOST = "REPORTED_LOST"
    RETIRED = "RETIRED"
    COMPROMISED = "COMPROMISED"
    PAIRING_REJECTED = "PAIRING_REJECTED"


class SuspensionReason(str, Enum):
    """Why a device is on hold. LEFT is what the server writes when its person's work ended."""

    LOST = "LOST"
    STOLEN = "STOLEN"
    THEFT = "THEFT"
    WRONG_RECORDS = "WRONG_RECORDS"
    COMPLAINT = "COMPLAINT"
    SAFETY = "SAFETY"
    OTHER = "OTHER"
    LEFT = "LEFT"


IN_WRONG_HANDS = frozenset(
    {
        SuspensionReason.LOST,
        SuspensionReason.STOLEN,
        SuspensionReason.THEFT,
        SuspensionReason.LEFT,
    }
)
"""The codes on it stop working too."""

TAKES_TWO_TO_LIFT = frozenset({SuspensionReason.STOLEN, SuspensionReason.THEFT})

CHOSEN_REASONS = frozenset(
    {RevocationReason.REPORTED_LOST, RevocationReason.RETIRED, RevocationReason.COMPROMISED}
)
"""KEY_LOST comes only from an approved replacement, PAIRING_REJECTED only before approval."""


class Purpose(str, Enum):
    """What a signed request is for. It is part of the signed bytes, so a request made for one
    purpose is worthless for another."""

    PAIR = "pair"
    SYNC = "sync"
    GRANTS = "grants"
    PAY_TO = "pay-to"
    HAND_ON = "hand-on"
    OUTCOMES = "outcomes"


def request_message(purpose: Purpose, body: bytes) -> bytes:
    """What a device signs to prove that a request is its own: the body exactly as it is sent."""
    return f"{REQUEST_DOMAIN}\n{purpose.value}\n".encode() + body


@dataclass(frozen=True)
class Owner:
    """Whom the device speaks for: one person or one location. It never changes, so a stored
    event keeps meaning what it meant."""

    organisation_id: UUID
    user_id: UUID | None = None
    location_id: UUID | None = None

    def __post_init__(self) -> None:
        if (self.user_id is None) == (self.location_id is None):
            raise ValueError("a device belongs to a person or to a location")


@dataclass(frozen=True)
class DeviceKey:
    public: PublicKey = field(repr=False)
    claimed_protection: KeyProtection


@dataclass(frozen=True)
class LogPosition:
    """How far the server is with this device's log.

    acknowledged_through: every number up to it is held or was given up in a closed gap.
    judged_through: the last number the applier has dealt with.
    last_sequence: the highest number held, also behind a gap.
    effective_at: the custody rule's effective time after the last judged event.
    """

    acknowledged_through: int = 0
    judged_through: int = 0
    last_sequence: int = 0
    effective_at: datetime | None = None

    def __post_init__(self) -> None:
        if not 0 <= self.judged_through <= self.acknowledged_through:
            raise ValueError("nothing is judged before it is held")


@dataclass(frozen=True)
class Replacement:
    """The old record a phone names after it lost its key."""

    device_id: UUID
    last_sequence: int | None


@dataclass(frozen=True)
class Revocation:
    at: datetime
    reason: RevocationReason
    after_sequence: int
    by: UUID | None


@dataclass(frozen=True)
class Suspension:
    """by is None when the server did it. What a person typed goes no further than this record."""

    at: datetime
    reason: SuspensionReason
    note: str = field(repr=False)
    by: UUID | None


@dataclass(frozen=True)
class LostEvents:
    """What a phone wrote and the server never received. Without numbers the phone could not say."""

    first_sequence: int | None
    last_sequence: int | None


@dataclass
class Device:
    id: UUID
    version: int
    kind: DeviceKind
    owner: Owner
    key: DeviceKey
    status: DeviceStatus
    registered_by: UUID
    created_at: datetime
    updated_at: datetime
    app_version: str | None = None
    model: str | None = None
    log: LogPosition = LogPosition()
    replaces: Replacement | None = None
    approved_by: UUID | None = None
    approved_at: datetime | None = None
    revocation: Revocation | None = None
    suspension: Suspension | None = None
    last_contact_at: datetime | None = None
    battery_pct: int | None = None
    flagged_at: datetime | None = None
    flag_reason: str | None = None

    @classmethod
    def register(
        cls,
        kind: DeviceKind,
        owner: Owner,
        key: DeviceKey,
        registered_by: UUID,
        now: datetime,
        *,
        app_version: str | None = None,
        model: str | None = None,
        replaces: Replacement | None = None,
    ) -> "Device":
        if key.public.is_published:
            raise ValidationFailed("This key is public. Make a new one.", code="published_key")
        return cls(
            uuid4(),
            1,
            kind,
            owner,
            key,
            DeviceStatus.REGISTERED,
            registered_by,
            now,
            now,
            app_version=app_version,
            model=model,
            replaces=replaces,
        )

    def activate_as_first(self, now: datetime) -> None:
        """The first device a person or location ever had needs no second person."""
        if self.replaces is not None:
            raise ValueError("a replacement needs an approver")
        self._require(DeviceStatus.REGISTERED)
        self.status = DeviceStatus.ACTIVE
        self.updated_at = now

    def require_second_person(self, approver_id: UUID) -> None:
        if approver_id in (self.registered_by, self.owner.user_id):
            raise Forbidden("Someone else has to approve this device.", code="own_device")

    def approve(self, approver_id: UUID, now: datetime) -> None:
        self.require_second_person(approver_id)
        self._require(DeviceStatus.REGISTERED)
        self.status = DeviceStatus.ACTIVE
        self.approved_by, self.approved_at = approver_id, now
        self._saved(now)

    def turn_down(self, now: datetime) -> None:
        """Its person's work ended before anybody approved it."""
        self._require(DeviceStatus.REGISTERED)
        self._revoke(RevocationReason.PAIRING_REJECTED, None, now, self.log.last_sequence)

    def suspend(self, suspension: Suspension, now: datetime) -> None:
        """What it recorded before and sends later is kept for a person to look at."""
        self._require(DeviceStatus.ACTIVE)
        self.status = DeviceStatus.SUSPENDED
        self.suspension = suspension
        self._saved(now)

    def reactivate(self, approver_id: UUID, now: datetime) -> None:
        self.require_second_person(approver_id)
        self._require(DeviceStatus.SUSPENDED)
        held = self.suspension
        if held and held.reason in TAKES_TWO_TO_LIFT and held.by == approver_id:
            raise Forbidden("Someone else has to lift this hold.", code="second_person_needed")
        self.status = DeviceStatus.ACTIVE
        self.suspension = None
        self._saved(now)

    def revoke(
        self, reason: RevocationReason, by: UUID, now: datetime, after_sequence: int | None = None
    ) -> None:
        """Later numbers go to review. The point is the last number held, or an earlier one when
        someone knows that the device was lost before it sent the rest."""
        if self.status is DeviceStatus.REGISTERED:
            reason = RevocationReason.PAIRING_REJECTED
        point = self.log.last_sequence if after_sequence is None else after_sequence
        if point > self.log.last_sequence:
            raise ValidationFailed(
                "The device has not sent that many events.", code="unknown_sequence"
            )
        self._revoke(reason, by, now, point)

    def retire_for(
        self, successor: "Device", approver_id: UUID, now: datetime
    ) -> LostEvents | None:
        """The phone lost its key and its new record is approved. Returns what never arrived."""
        self.require_second_person(approver_id)
        self.require_replaceable_by(successor.owner)
        claim = successor.replaces
        if claim is None or claim.device_id != self.id:
            raise ValueError("the new device replaces another one")
        held = self.log.last_sequence
        self._revoke(RevocationReason.KEY_LOST, approver_id, now, held)
        if claim.last_sequence is None:
            return LostEvents(None, None)
        if claim.last_sequence > held:
            return LostEvents(held + 1, claim.last_sequence)
        return None

    def require_replaceable_by(self, owner: Owner) -> None:
        if self.owner != owner:
            raise NotFound("The old device was not found.", code="old_device_not_found")
        if self.status is DeviceStatus.REVOKED:
            raise Conflict("The old device is already retired.", code="old_device_retired")

    def _revoke(self, reason: RevocationReason, by: UUID | None, now: datetime, point: int) -> None:
        if self.status is DeviceStatus.REVOKED:
            raise Conflict("This device is already revoked.", code="device_revoked")
        self.status = DeviceStatus.REVOKED
        self.revocation = Revocation(now, reason, point, by)
        self._saved(now)

    def hold(self, acknowledged_through: int, last_sequence: int) -> None:
        if acknowledged_through < self.log.acknowledged_through:
            raise ValueError("a log never gets shorter")
        self.log = replace(
            self.log,
            acknowledged_through=acknowledged_through,
            last_sequence=max(last_sequence, self.log.last_sequence),
        )

    def judged(self, sequence: int, effective_at: datetime | None) -> None:
        self.log = replace(self.log, judged_through=sequence, effective_at=effective_at)

    def heard_from(self, now: datetime) -> None:
        self.last_contact_at = now

    def report_battery(self, percent: int) -> None:
        self.battery_pct = percent

    def flag(self, reason: str, now: datetime) -> None:
        """The first reason stays, because the later ones usually follow from it."""
        if self.flagged_at is None:
            self.flagged_at, self.flag_reason = now, reason

    def snapshot(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "status": self.status.value,
            "last_sequence": self.log.last_sequence,
            "suspension_reason": self.suspension.reason.value if self.suspension else None,
            "revocation_reason": self.revocation.reason.value if self.revocation else None,
            "revoked_at_sequence": self.revocation.after_sequence if self.revocation else None,
            "replaces_device_id": str(self.replaces.device_id) if self.replaces else None,
        }

    def _require(self, wanted: DeviceStatus) -> None:
        if self.status is not wanted:
            raise Conflict(
                f"This is not possible while the device is {self.status.value}.",
                code="device_status",
            )

    def _saved(self, now: datetime) -> None:
        self.version += 1
        self.updated_at = now
