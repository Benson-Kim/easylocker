from collections.abc import Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Literal, get_args

from easylocker_rules.checks import (
    require_flag,
    require_id,
    require_integer,
    require_member,
    require_optional_id,
)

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
Side = Literal["RELEASING", "RECEIVING"]
GrantPurpose = Literal["COLLECT", "TRANSFER", "DEPOSIT", "HANDOVER", "RETURN", "SERVICE"]
DeviceStatus = Literal["REGISTERED", "ACTIVE", "SUSPENDED", "REVOKED"]
LegKind = Literal["COLLECT", "LINE_HAUL", "FINAL", "RETURN"]
SequenceStatus = Literal["NEW", "SAME_EVENT", "DIFFERENT_EVENT"]
ParcelState = Literal[
    "BOOKED",
    "READY",
    "IN_TRANSIT",
    "AT_HUB",
    "OUT_FOR_DELIVERY",
    "AT_POINT",
    "IN_LOCKER",
    "DISPUTED",
    "EXPIRED",
    "RETURNING",
    "IN_CUSTODY",
    "DELIVERED",
    "RETURNED",
    "CANCELLED",
    "LOST",
    "DAMAGED",
    "DISPOSED",
    "SEIZED",
]
Outcome = Literal["APPLY", "DUPLICATE", "PENDING", "CONFLICT", "QUARANTINED"]
Reason = Literal[
    "MALFORMED",
    "BAD_SIGNATURE",
    "BROKEN_CHAIN",
    "SEQUENCE_REUSED",
    "REVOKED_DEVICE",
    "DEVICE_NOT_ACTIVE",
    "WRONG_DEVICE",
    "BAD_TIME",
    "BAD_GRANT",
    "GRANT_REUSED",
    "AFTER_TERMINAL",
    "WRONG_STATE",
    "NOT_HOLDER",
]
Flag = Literal["FLAG_DEVICE", "CLOCK_SUSPECT", "CONFIRMS_PAIR", "UNCONFIRMED", "KNOWN_RISK"]

TERMINAL_STATES: frozenset[ParcelState] = frozenset(
    {"DELIVERED", "RETURNED", "CANCELLED", "LOST", "DAMAGED", "DISPOSED", "SEIZED"}
)

_CLOSED_TO_DELIVERY: frozenset[ParcelState] = frozenset(
    {"BOOKED", "DISPUTED", "IN_CUSTODY", "RETURNING"}
)
_PAIRED: frozenset[MovementKind] = frozenset({"TRANSFER", "RETURN"})
_KEYED_FROM_PAPER: frozenset[MovementKind] = frozenset({"COLLECT", "TRANSFER", "RETURN"})
_PROVED_BY_CODE_ALONE: frozenset[MovementKind] = frozenset({"HANDOVER", "RETURN_HANDOVER"})


@dataclass(frozen=True)
class Credential:
    """What a hand-off between two kinds of holder needs. `purpose` is None when no code exists."""

    purpose: GrantPurpose | None
    required: bool
    reporters: tuple[Side, ...]


_EITHER_SIDE = Credential("TRANSFER", False, ("RELEASING", "RECEIVING"))
_EITHER_SIDE_WITH_CODE = Credential("TRANSFER", True, ("RELEASING", "RECEIVING"))

_ROUTES: tuple[
    tuple[MovementKind, tuple[HolderKind, ...], tuple[HolderKind, ...], Credential], ...
] = (
    ("COLLECT", ("SELLER",), ("RIDER",), Credential("COLLECT", True, ("RECEIVING",))),
    ("COLLECT", ("SELLER",), ("LOCATION",), Credential("COLLECT", False, ("RECEIVING",))),
    ("TRANSFER", ("RIDER",), ("RIDER",), _EITHER_SIDE_WITH_CODE),
    ("TRANSFER", ("RIDER",), ("LOCATION",), _EITHER_SIDE),
    ("TRANSFER", ("LOCATION",), ("RIDER", "LOCATION"), _EITHER_SIDE),
    ("DEPOSIT", ("RIDER",), ("COMPARTMENT",), Credential("DEPOSIT", True, ("RECEIVING",))),
    (
        "HANDOVER",
        ("RIDER", "LOCATION", "COMPARTMENT"),
        ("RECIPIENT",),
        Credential("HANDOVER", True, ("RELEASING",)),
    ),
    (
        "PUT_BACK",
        ("RECIPIENT",),
        ("RIDER", "LOCATION", "COMPARTMENT"),
        Credential(None, False, ("RECEIVING",)),
    ),
    ("RETURN", ("RIDER",), ("RIDER",), _EITHER_SIDE_WITH_CODE),
    ("RETURN", ("RIDER",), ("LOCATION",), _EITHER_SIDE),
    ("RETURN", ("LOCATION", "COMPARTMENT", "OPERATOR"), ("RIDER", "LOCATION"), _EITHER_SIDE),
    (
        "RETURN_HANDOVER",
        ("RIDER", "LOCATION"),
        ("SELLER",),
        Credential("RETURN", True, ("RELEASING",)),
    ),
    (
        "TAKE_CUSTODY",
        ("SELLER", "RIDER", "LOCATION", "COMPARTMENT", "RECIPIENT"),
        ("OPERATOR",),
        Credential(None, False, ("RECEIVING",)),
    ),
)

_CREDENTIALS: Mapping[tuple[MovementKind, HolderKind, HolderKind], Credential] = MappingProxyType(
    {
        (kind, from_kind, to_kind): credential
        for kind, from_kinds, to_kinds, credential in _ROUTES
        for from_kind in from_kinds
        for to_kind in to_kinds
    }
)


def _movement_between(from_kind: HolderKind, to_kind: HolderKind) -> MovementKind | None:
    return next((kind for kind, *ends in _CREDENTIALS if ends == [from_kind, to_kind]), None)


def credential_for(from_kind: HolderKind, to_kind: HolderKind) -> Credential | None:
    """None when no movement joins these kinds. A return leg needs the same as a transfer."""
    movement = _movement_between(from_kind, to_kind)
    return None if movement is None else _CREDENTIALS[movement, from_kind, to_kind]


@dataclass(frozen=True)
class Holder:
    kind: HolderKind
    id: str

    def __post_init__(self) -> None:
        require_id(self.id)

    def require_known_kind(self) -> None:
        require_member(self.kind, get_args(HolderKind))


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

    def __post_init__(self) -> None:
        require_id(self.parcel_id)
        require_id(self.handover_id)
        require_optional_id(self.leg_id)
        require_optional_id(self.grant_id)
        require_integer(self.occurred_at_ms)

    def movement(self, leg_kind: LegKind | None) -> MovementKind | None:
        """A MANUAL event is judged as the movement its holders and leg describe."""
        ends = self.from_holder.kind, self.to_holder.kind
        if self.from_holder == self.to_holder:
            return None
        if self.kind == "MANUAL":
            is_return = leg_kind == "RETURN" and ("RETURN", *ends) in _CREDENTIALS
            return "RETURN" if is_return else _movement_between(*ends)
        return self.kind if (self.kind, *ends) in _CREDENTIALS else None

    def may_stand_for(self, movement: MovementKind) -> bool:
        return self.kind != "MANUAL" or movement in _KEYED_FROM_PAPER


@dataclass(frozen=True)
class Device:
    id: str
    status_at_receipt: DeviceStatus
    revoked_at_sequence: int | None = None
    rider_id: str | None = None
    location_id: str | None = None
    compartment_ids: frozenset[str] = frozenset()
    is_operations: bool = False

    def __post_init__(self) -> None:
        require_id(self.id)
        require_optional_id(self.rider_id)
        require_optional_id(self.location_id)
        require_member(self.status_at_receipt, get_args(DeviceStatus))
        require_flag(self.is_operations)
        if self.revoked_at_sequence is not None:
            require_integer(self.revoked_at_sequence)

    def standing_problem(self, sequence: int) -> Reason | None:
        if self.status_at_receipt == "ACTIVE":
            return None
        if self.status_at_receipt != "REVOKED":
            return "DEVICE_NOT_ACTIVE"
        if self.revoked_at_sequence is not None and sequence <= self.revoked_at_sequence:
            return None
        return "REVOKED_DEVICE"

    def speaks_for(self, holder: Holder) -> bool:
        if holder.kind == "RIDER":
            return holder.id == self.rider_id
        if holder.kind == "LOCATION":
            return holder.id == self.location_id
        if holder.kind == "COMPARTMENT":
            return holder.id in self.compartment_ids
        return holder.kind == "OPERATOR" and self.is_operations


@dataclass(frozen=True)
class Receipt:
    """What the server established about the signed envelope when the event arrived.

    `prev_hash_matches` compares with the stored event at `sequence - 1`, never the newest one.
    `previous_effective_at_ms` is the `effective_time_ms` stored with that same event.
    """

    sequence: int
    signature_valid: bool
    prev_hash_matches: bool
    sequence_status: SequenceStatus
    received_at_ms: int
    previous_effective_at_ms: int | None

    def __post_init__(self) -> None:
        require_integer(self.sequence, minimum=1)
        require_flag(self.signature_valid)
        require_flag(self.prev_hash_matches)
        require_member(self.sequence_status, get_args(SequenceStatus))
        require_integer(self.received_at_ms)
        if self.previous_effective_at_ms is not None:
            require_integer(self.previous_effective_at_ms)


@dataclass(frozen=True)
class Delivery:
    """The applied HANDOVER that made the parcel DELIVERED."""

    device_id: str
    from_holder: Holder
    effective_at_ms: int

    def __post_init__(self) -> None:
        require_id(self.device_id)
        self.from_holder.require_known_kind()
        require_integer(self.effective_at_ms)


@dataclass(frozen=True)
class Parcel:
    state: ParcelState
    holder: Holder
    payment_outstanding: bool = False
    delivery: Delivery | None = None

    def __post_init__(self) -> None:
        require_member(self.state, get_args(ParcelState))
        self.holder.require_known_kind()
        require_flag(self.payment_outstanding)

    def forbids(self, movement: MovementKind) -> bool:
        if movement in ("HANDOVER", "DEPOSIT"):
            return self.state in _CLOSED_TO_DELIVERY
        return movement == "COLLECT" and self.state == "BOOKED" and self.payment_outstanding


@dataclass(frozen=True)
class Grant:
    """`locked_at_ms` is when the server recorded the lock, in server time.

    `sent_to_device` says whether the grant had been sent to the device that reports the event.
    """

    id: str
    parcel_id: str
    leg_id: str | None
    purpose: GrantPurpose
    not_before_ms: int
    expires_at_ms: int
    offline_cap_ms: int
    bound_rider_id: str | None = None
    consumed: bool = False
    consumed_handover_id: str | None = None
    revoked: bool = False
    locked_at_ms: int | None = None
    sent_to_device: bool = False

    def __post_init__(self) -> None:
        require_id(self.id)
        require_id(self.parcel_id)
        require_optional_id(self.leg_id)
        require_optional_id(self.bound_rider_id)
        require_optional_id(self.consumed_handover_id)
        require_member(self.purpose, get_args(GrantPurpose))
        require_integer(self.not_before_ms)
        require_integer(self.expires_at_ms, minimum=self.not_before_ms + 1)
        require_integer(self.offline_cap_ms)
        for flag in (self.consumed, self.revoked, self.sent_to_device):
            require_flag(flag)
        if self.locked_at_ms is not None:
            require_integer(self.locked_at_ms)

    def covers(self, event: CustodyEvent, purpose: GrantPurpose | None) -> bool:
        riders = [
            holder.id for holder in (event.from_holder, event.to_holder) if holder.kind == "RIDER"
        ]
        return (
            self.id == event.grant_id
            and self.parcel_id == event.parcel_id
            and self.leg_id in (None, event.leg_id)
            and self.purpose == purpose
            and (self.bound_rider_id is None or self.bound_rider_id in riders)
        )

    def refuses_as_locked(self, effective_ms: int) -> bool:
        """A device cannot know of a lock the server records after the code was used."""
        if self.locked_at_ms is None:
            return False
        return not self.sent_to_device or effective_ms >= self.locked_at_ms

    @property
    def is_known_risk(self) -> bool:
        return self.revoked or self.locked_at_ms is not None

    def in_time(self, effective_ms: int, received_ms: int, skew_ms: int) -> bool:
        return (
            self.not_before_ms - skew_ms <= effective_ms < self.expires_at_ms + skew_ms
            and received_ms - effective_ms <= self.offline_cap_ms
        )

    def spent_for(self, event: CustodyEvent, movement: MovementKind) -> bool:
        if not self.consumed:
            return False
        return movement not in _PAIRED or self.consumed_handover_id != event.handover_id


@dataclass(frozen=True)
class AppliedHandover:
    """The already applied event that carries the judged event's handover_id, if any.

    `kind` is the kind the event was recorded with, so MANUAL stays MANUAL.
    """

    kind: EventKind
    handover_id: str
    parcel_id: str
    device_id: str
    reported_by: Side
    from_holder: Holder
    to_holder: Holder

    def __post_init__(self) -> None:
        for value in (self.handover_id, self.parcel_id, self.device_id):
            require_id(value)
        self.from_holder.require_known_kind()
        self.to_holder.require_known_kind()
        require_member(self.reported_by, get_args(Side))
        require_member(self.kind, (*get_args(MovementKind), "MANUAL"))

    @property
    def reporter(self) -> Holder:
        return self.from_holder if self.reported_by == "RELEASING" else self.to_holder

    def is_reported_again_by(self, event: CustodyEvent, device: Device) -> bool:
        """A MANUAL event does not name its movement, so it matches any kind."""
        return (
            self.device_id != device.id
            and (self.kind == event.kind or "MANUAL" in (self.kind, event.kind))
            and self.handover_id == event.handover_id
            and self.parcel_id == event.parcel_id
            and self.from_holder == event.from_holder
            and self.to_holder == event.to_holder
        )


@dataclass(frozen=True)
class CustodySettings:
    clock_skew_ms: int
    dispute_window_ms: int
    pending_window_ms: int

    def __post_init__(self) -> None:
        for value in (self.clock_skew_ms, self.dispute_window_ms, self.pending_window_ms):
            require_integer(value)


@dataclass(frozen=True)
class CustodyContext:
    """`parcel` is None while the server does not know it. `leg_kind` is that of the event's leg."""

    device: Device
    parcel: Parcel | None
    leg_kind: LegKind | None
    grant: Grant | None
    paper_code_valid: bool
    applied_handover: AppliedHandover | None
    settings: CustodySettings

    def __post_init__(self) -> None:
        require_flag(self.paper_code_valid)
        if self.leg_kind is not None:
            require_member(self.leg_kind, get_args(LegKind))


@dataclass(frozen=True)
class Decision:
    """`movement` is what was judged, also for MANUAL. `reported_by` is the reporting side."""

    outcome: Outcome
    reason: Reason | None = None
    flags: tuple[Flag, ...] = ()
    movement: MovementKind | None = None
    reported_by: Side | None = None


def effective_time_ms(occurred_at_ms: int, receipt: Receipt, clock_skew_ms: int) -> int | None:
    """The device's effective time after this event, to store with it whatever its outcome.

    A time too far ahead of receipt leaves it where it was, which is None before any usable time.
    """
    require_integer(occurred_at_ms)
    require_integer(clock_skew_ms)
    if _is_ahead(occurred_at_ms, receipt, clock_skew_ms):
        return receipt.previous_effective_at_ms
    return _not_before_previous(occurred_at_ms, receipt)


def _is_ahead(occurred_at_ms: int, receipt: Receipt, clock_skew_ms: int) -> bool:
    return occurred_at_ms > receipt.received_at_ms + clock_skew_ms


def _not_before_previous(occurred_at_ms: int, receipt: Receipt) -> int:
    previous = receipt.previous_effective_at_ms
    return occurred_at_ms if previous is None else max(occurred_at_ms, previous)


def judge_envelope(receipt: Receipt, device: Device) -> Decision | None:
    """Judge what every device event shares, custody or not. None means it may be used."""
    if not receipt.signature_valid:
        return Decision("QUARANTINED", "BAD_SIGNATURE", ("FLAG_DEVICE",))
    if not receipt.prev_hash_matches:
        return Decision("QUARANTINED", "BROKEN_CHAIN", ("FLAG_DEVICE",))
    if receipt.sequence_status == "SAME_EVENT":
        return Decision("DUPLICATE")
    if receipt.sequence_status == "DIFFERENT_EVENT":
        return Decision("QUARANTINED", "SEQUENCE_REUSED", ("FLAG_DEVICE",))
    problem = device.standing_problem(receipt.sequence)
    return None if problem is None else Decision("CONFLICT", problem)


def judge_event(event: CustodyEvent | None, receipt: Receipt, context: CustodyContext) -> Decision:
    """Judge a newly received event. `event` is None when its payload did not parse."""
    if event is None or event.movement(context.leg_kind) is None:
        return Decision("QUARANTINED", "MALFORMED")
    return judge_envelope(receipt, context.device) or _judge_movement(event, receipt, context)


def rejudge_pending_event(
    event: CustodyEvent, receipt: Receipt, context: CustodyContext, now_ms: int
) -> Decision:
    """Judge a stored PENDING event again, with the receipt and device status it arrived with."""
    require_integer(now_ms)
    decision = _judge_movement(event, receipt, context)
    window_over = now_ms - receipt.received_at_ms >= context.settings.pending_window_ms
    if decision.outcome == "PENDING" and window_over:
        return replace(decision, outcome="CONFLICT", reason="NOT_HOLDER")
    return decision


def _judge_movement(event: CustodyEvent, receipt: Receipt, context: CustodyContext) -> Decision:
    movement = event.movement(context.leg_kind)
    if movement is None:
        return Decision("QUARANTINED", "MALFORMED")
    credential = _CREDENTIALS[movement, event.from_holder.kind, event.to_holder.kind]
    reported_by = _reporting_side(event, credential, context.device)
    decision = (
        Decision("CONFLICT", "WRONG_DEVICE")
        if reported_by is None
        else _judge_reported(event, movement, credential, reported_by, receipt, context)
    )
    previous = receipt.previous_effective_at_ms
    clock_went_back = previous is not None and event.occurred_at_ms < previous
    flags: tuple[Flag, ...] = ("CLOCK_SUSPECT",) if clock_went_back else ()
    return replace(
        decision, flags=flags + decision.flags, movement=movement, reported_by=reported_by
    )


def _reporting_side(event: CustodyEvent, credential: Credential, device: Device) -> Side | None:
    if "RECEIVING" in credential.reporters and device.speaks_for(event.to_holder):
        return "RECEIVING"
    if "RELEASING" in credential.reporters and device.speaks_for(event.from_holder):
        return "RELEASING"
    return None


def _judge_reported(
    event: CustodyEvent,
    movement: MovementKind,
    credential: Credential,
    reported_by: Side,
    receipt: Receipt,
    context: CustodyContext,
) -> Decision:
    parcel = context.parcel
    if _is_ahead(event.occurred_at_ms, receipt, context.settings.clock_skew_ms):
        return Decision("CONFLICT", "BAD_TIME")
    if parcel is None:
        return Decision("PENDING")
    repeat = _judge_repeat(event, movement, context)
    if repeat is not None:
        return repeat
    effective_ms = _not_before_previous(event.occurred_at_ms, receipt)
    refusal = _credential_problem(
        event, movement, credential, effective_ms, receipt, context
    ) or _terminal_problem(event, movement, effective_ms, parcel, context)
    if refusal is not None:
        return Decision("CONFLICT", refusal)
    if event.from_holder != parcel.holder:
        return Decision("PENDING")
    if _state_forbids(movement, parcel, context.leg_kind):
        return Decision("CONFLICT", "WRONG_STATE")
    flags: tuple[Flag, ...] = ()
    if movement in _PAIRED and reported_by == "RELEASING" and event.grant_id is None:
        flags = ("UNCONFIRMED",)
    elif event.grant_id is not None and context.grant and context.grant.is_known_risk:
        flags = ("KNOWN_RISK",)
    return Decision("APPLY", flags=flags)


def _judge_repeat(
    event: CustodyEvent, movement: MovementKind, context: CustodyContext
) -> Decision | None:
    """A code spent twice on a recipient or seller is never a repeat: it must reach support."""
    applied, device = context.applied_handover, context.device
    if (
        applied is None
        or movement in _PROVED_BY_CODE_ALONE
        or not event.may_stand_for(movement)
        or not applied.is_reported_again_by(event, device)
    ):
        return None
    same_holder = device.speaks_for(applied.reporter)
    return Decision("DUPLICATE", flags=() if same_holder else ("CONFIRMS_PAIR",))


def _credential_problem(
    event: CustodyEvent,
    movement: MovementKind,
    credential: Credential,
    effective_ms: int,
    receipt: Receipt,
    context: CustodyContext,
) -> Reason | None:
    if not event.may_stand_for(movement):
        return "BAD_GRANT"
    if event.grant_id is None:
        paper_missing = event.kind == "MANUAL" and not context.paper_code_valid
        return "BAD_GRANT" if credential.required or paper_missing else None
    grant = context.grant
    if (
        grant is None
        or not grant.covers(event, credential.purpose)
        or grant.refuses_as_locked(effective_ms)
        or not grant.in_time(effective_ms, receipt.received_at_ms, context.settings.clock_skew_ms)
    ):
        return "BAD_GRANT"
    return "GRANT_REUSED" if grant.spent_for(event, movement) else None


def _state_forbids(movement: MovementKind, parcel: Parcel, leg_kind: LegKind | None) -> bool:
    off_return_leg = movement == "RETURN" and leg_kind != "RETURN"
    return off_return_leg or parcel.forbids(movement)


def _terminal_problem(
    event: CustodyEvent,
    movement: MovementKind,
    effective_ms: int,
    parcel: Parcel,
    context: CustodyContext,
) -> Reason | None:
    if parcel.state not in TERMINAL_STATES:
        return None
    delivery = parcel.delivery
    may_put_back = (
        movement == "PUT_BACK"
        and parcel.state == "DELIVERED"
        and delivery is not None
        and delivery.device_id == context.device.id
        and delivery.from_holder == event.to_holder
        and 0 <= effective_ms - delivery.effective_at_ms < context.settings.dispute_window_ms
    )
    return None if may_put_back else "AFTER_TERMINAL"
