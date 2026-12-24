from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

HolderKind = Literal["SELLER", "RIDER", "LOCATION", "COMPARTMENT", "RECIPIENT", "OPERATOR"]
MovementKind = Literal[
    "COLLECT",
    "TRANSFER",
    "DEPOSIT",
    "HANDOVER",
    "PUT_BACK",
    "RETURN",
    "RETURN_HANDOVER",
    "TAKE_CUSTODY",
]
EventKind = MovementKind | Literal["MANUAL"]
GrantPurpose = Literal["COLLECT", "TRANSFER", "DEPOSIT", "HANDOVER", "RETURN", "SERVICE"]
DeviceStatus = Literal["REGISTERED", "ACTIVE", "SUSPENDED", "REVOKED"]
Outcome = Literal["APPLY", "DUPLICATE", "PENDING", "CONFLICT", "QUARANTINED"]
Reason = Literal[
    "MALFORMED",
    "BAD_SIGNATURE",
    "BROKEN_CHAIN",
    "REVOKED_DEVICE",
    "WRONG_DEVICE",
    "AFTER_TERMINAL",
    "BAD_GRANT",
    "GRANT_REUSED",
    "NOT_HOLDER",
]
Flag = Literal["FLAG_DEVICE", "KNOWN_RISK"]

TERMINAL_STATES = frozenset({"DELIVERED", "RETURNED", "CANCELLED", "LOST", "DAMAGED", "DISPOSED"})


@dataclass(frozen=True)
class _Movement:
    from_kinds: frozenset[HolderKind]
    to_kinds: frozenset[HolderKind]
    purpose: GrantPurpose | None = None
    grant_optional_to: frozenset[HolderKind] = frozenset()

    def allows(self, from_kind: HolderKind, to_kind: HolderKind) -> bool:
        return from_kind in self.from_kinds and to_kind in self.to_kinds

    def needs_grant(self, to_kind: HolderKind) -> bool:
        return self.purpose is not None and to_kind not in self.grant_optional_to


_CARRIERS: frozenset[HolderKind] = frozenset({"RIDER", "LOCATION"})
_STORES: frozenset[HolderKind] = frozenset({"LOCATION", "COMPARTMENT"})

_MOVEMENTS: Mapping[MovementKind, tuple[_Movement, ...]] = MappingProxyType(
    {
        "COLLECT": (
            _Movement(frozenset({"SELLER"}), _CARRIERS, "COLLECT", frozenset({"LOCATION"})),
        ),
        "TRANSFER": (
            _Movement(frozenset({"RIDER"}), frozenset({"LOCATION"}), "TRANSFER", _CARRIERS),
            _Movement(frozenset({"LOCATION"}), _CARRIERS, "TRANSFER", _CARRIERS),
        ),
        "DEPOSIT": (_Movement(frozenset({"RIDER"}), frozenset({"COMPARTMENT"}), "DEPOSIT"),),
        "HANDOVER": (_Movement(_CARRIERS | _STORES, frozenset({"RECIPIENT"}), "HANDOVER"),),
        "PUT_BACK": (_Movement(frozenset({"RECIPIENT"}), _STORES),),
        "RETURN": (
            _Movement(
                _CARRIERS | _STORES | frozenset({"OPERATOR"}), _CARRIERS, "TRANSFER", _CARRIERS
            ),
        ),
        "RETURN_HANDOVER": (_Movement(_CARRIERS, frozenset({"SELLER"}), "RETURN"),),
        "TAKE_CUSTODY": (
            _Movement(
                _CARRIERS | _STORES | frozenset({"SELLER", "RECIPIENT"}), frozenset({"OPERATOR"})
            ),
        ),
    }
)


@dataclass(frozen=True)
class Holder:
    kind: HolderKind
    id: str


@dataclass(frozen=True)
class CustodyEvent:
    kind: EventKind
    parcel_id: str
    leg_id: str | None
    from_holder: Holder
    to_holder: Holder
    handover_id: str
    grant_id: str | None
    occurred_at_ms: int

    def movement(self) -> tuple[MovementKind, _Movement] | None:
        """A MANUAL event takes the rules of the movement its holders describe."""
        if self.from_holder == self.to_holder:
            return None
        for kind, variants in _MOVEMENTS.items():
            if self.kind not in (kind, "MANUAL"):
                continue
            for movement in variants:
                if movement.allows(self.from_holder.kind, self.to_holder.kind):
                    return kind, movement
        return None


@dataclass(frozen=True)
class Device:
    id: str
    status: DeviceStatus
    revoked_at_sequence: int | None = None
    rider_id: str | None = None
    location_id: str | None = None
    compartment_ids: frozenset[str] = frozenset()
    is_operations: bool = False

    def accepts_sequence(self, sequence: int) -> bool:
        if self.status == "ACTIVE":
            return True
        return self.revoked_at_sequence is not None and sequence <= self.revoked_at_sequence

    def speaks_for(self, holder: Holder) -> bool:
        if holder.kind == "RIDER":
            return holder.id == self.rider_id
        if holder.kind == "LOCATION":
            return holder.id == self.location_id
        if holder.kind == "COMPARTMENT":
            return holder.id in self.compartment_ids
        return holder.kind == "OPERATOR" and self.is_operations

    def may_report(self, event: CustodyEvent) -> bool:
        if event.to_holder.kind == "OPERATOR":
            return self.speaks_for(event.to_holder)
        return self.speaks_for(event.from_holder) or self.speaks_for(event.to_holder)


@dataclass(frozen=True)
class Receipt:
    """What the server established about the signed envelope when the event arrived."""

    sequence: int
    signature_valid: bool
    prev_hash_matches: bool
    sequence_seen: bool


@dataclass(frozen=True)
class Delivery:
    device_id: str
    occurred_at_ms: int


@dataclass(frozen=True)
class Parcel:
    state: str
    holder: Holder
    delivery: Delivery | None = None


@dataclass(frozen=True)
class Grant:
    id: str
    parcel_id: str
    leg_id: str | None
    purpose: GrantPurpose
    not_before_ms: int
    expires_at_ms: int
    consumed: bool = False
    consumed_handover_id: str | None = None
    revoked: bool = False

    def covers(self, event: CustodyEvent, purpose: GrantPurpose | None, skew_ms: int) -> bool:
        return (
            self.id == event.grant_id
            and self.parcel_id == event.parcel_id
            and self.leg_id in (None, event.leg_id)
            and self.purpose == purpose
            and self.not_before_ms - skew_ms <= event.occurred_at_ms < self.expires_at_ms + skew_ms
        )

    def spent_elsewhere(self, handover_id: str) -> bool:
        return self.consumed and self.consumed_handover_id != handover_id


@dataclass(frozen=True)
class AppliedHandover:
    """The already applied event that carries the judged event's handover_id, if any."""

    handover_id: str
    device_id: str
    from_holder: Holder
    to_holder: Holder

    def is_other_half_of(self, event: CustodyEvent, device_id: str) -> bool:
        return (
            self.device_id != device_id
            and self.handover_id == event.handover_id
            and self.from_holder == event.from_holder
            and self.to_holder == event.to_holder
        )


@dataclass(frozen=True)
class CustodySettings:
    clock_skew_ms: int
    dispute_window_ms: int
    pending_window_ms: int


@dataclass(frozen=True)
class CustodyContext:
    device: Device
    parcel: Parcel
    grant: Grant | None
    applied_handover: AppliedHandover | None
    settings: CustodySettings


@dataclass(frozen=True)
class Decision:
    outcome: Outcome
    reason: Reason | None = None
    flags: tuple[Flag, ...] = ()


def judge_event(event: CustodyEvent | None, receipt: Receipt, context: CustodyContext) -> Decision:
    """Judge a newly received event. `event` is None when its payload did not parse."""
    if event is None or event.movement() is None:
        return Decision("QUARANTINED", "MALFORMED")
    if not receipt.signature_valid:
        return Decision("QUARANTINED", "BAD_SIGNATURE", ("FLAG_DEVICE",))
    if not receipt.prev_hash_matches:
        return Decision("QUARANTINED", "BROKEN_CHAIN", ("FLAG_DEVICE",))
    if receipt.sequence_seen:
        return Decision("DUPLICATE")
    if not context.device.accepts_sequence(receipt.sequence):
        return Decision("CONFLICT", "REVOKED_DEVICE")
    if not context.device.may_report(event):
        return Decision("CONFLICT", "WRONG_DEVICE")
    return _judge_against_parcel(event, context)


def rejudge_pending_event(
    event: CustodyEvent, context: CustodyContext, received_at_ms: int, now_ms: int
) -> Decision:
    """Judge a stored PENDING event again. Its receipt checks passed when it arrived."""
    decision = _judge_against_parcel(event, context)
    window_over = now_ms - received_at_ms >= context.settings.pending_window_ms
    if decision.outcome == "PENDING" and window_over:
        return Decision("CONFLICT", "NOT_HOLDER")
    return decision


def _judge_against_parcel(event: CustodyEvent, context: CustodyContext) -> Decision:
    resolved = event.movement()
    if resolved is None:
        return Decision("QUARANTINED", "MALFORMED")
    kind, movement = resolved
    applied = context.applied_handover
    if (
        kind in ("TRANSFER", "RETURN")
        and applied is not None
        and applied.is_other_half_of(event, context.device.id)
    ):
        return Decision("DUPLICATE")

    grant = context.grant
    if event.grant_id is None:
        if movement.needs_grant(event.to_holder.kind):
            return Decision("CONFLICT", "BAD_GRANT")
    elif grant is None or not grant.covers(event, movement.purpose, context.settings.clock_skew_ms):
        return Decision("CONFLICT", "BAD_GRANT")
    elif grant.spent_elsewhere(event.handover_id):
        return Decision("CONFLICT", "GRANT_REUSED")

    refusal = _terminal_refusal(kind, event, context)
    if refusal is not None:
        return Decision("CONFLICT", refusal)
    if event.from_holder != context.parcel.holder:
        return Decision("PENDING")
    used_revoked = event.grant_id is not None and grant is not None and grant.revoked
    return Decision("APPLY", flags=("KNOWN_RISK",) if used_revoked else ())


def _terminal_refusal(
    kind: MovementKind, event: CustodyEvent, context: CustodyContext
) -> Reason | None:
    parcel = context.parcel
    if parcel.state not in TERMINAL_STATES:
        return None
    if kind != "PUT_BACK" or parcel.state != "DELIVERED" or parcel.delivery is None:
        return "AFTER_TERMINAL"
    if parcel.delivery.device_id != context.device.id:
        return "WRONG_DEVICE"
    elapsed = event.occurred_at_ms - parcel.delivery.occurred_at_ms
    return None if 0 <= elapsed < context.settings.dispute_window_ms else "AFTER_TERMINAL"
