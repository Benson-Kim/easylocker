from collections.abc import Mapping
from types import MappingProxyType
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from device_sim.encoding import JsonObject, canonical_json
from device_sim.errors import NotCanonicalError
from easylocker_rules.custody import CustodyEvent, EventKind, Holder, HolderKind

Text = Annotated[str, Field(min_length=1, max_length=200)]
Count = Annotated[int, Field(ge=0)]
Sequence = Annotated[int, Field(ge=1)]
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Payload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    def to_wire(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class HolderRef(Payload):
    kind: HolderKind
    id: Text

    def to_rule(self) -> Holder:
        return Holder(self.kind, self.id)


class Position(Payload):
    lat_e7: Annotated[int, Field(ge=-900_000_000, le=900_000_000)]
    lon_e7: Annotated[int, Field(ge=-1_800_000_000, le=1_800_000_000)]
    accuracy_m: Count


class Evidence(Payload):
    kind: Literal["PHOTO", "SIGNATURE"]
    sha256: Sha256


class Movement(Payload):
    """The part of a custody event that every kind shares."""

    parcel_id: Text
    leg_id: Text | None
    from_holder: HolderRef
    to_holder: HolderRef
    handover_id: Text
    grant_id: Text | None = None
    position: Position | None = None
    position_hash: Sha256 | None = None
    distance_to_place_m: Count | None = None
    evidence_refs: tuple[Evidence, ...] = ()

    def to_wire(self) -> dict[str, Any]:
        """With a hash the position travels beside the event. Without one this is the form of the
        last release, which signs the position itself."""
        fields = super().to_wire()
        del fields["position" if self.position_hash else "position_hash"]
        return fields

    def to_rule(self, kind: EventKind, occurred_at_ms: int) -> CustodyEvent:
        return CustodyEvent(
            kind=kind,
            parcel_id=self.parcel_id,
            leg_id=self.leg_id,
            from_holder=self.from_holder.to_rule(),
            to_holder=self.to_holder.to_rule(),
            handover_id=self.handover_id,
            grant_id=self.grant_id,
            occurred_at_ms=occurred_at_ms,
        )


class TakenBy(Payload):
    """Who collected it, as the staff said. `named_since_ms` says which wish of the recipient the
    phone had read. A name is never in a record, and of an ID only whether one was seen."""

    who: Literal["RECIPIENT", "NAMED", "OTHER"]
    named_since_ms: Count | None = None
    id_seen: bool | None = None


class HandOver(Movement):
    """Without `taken_by` nobody was asked, which is also the form of an earlier release."""

    taken_by: TakenBy | None = None

    def to_wire(self) -> dict[str, Any]:
        fields = super().to_wire()
        if self.taken_by is None:
            del fields["taken_by"]
        return fields


class DoorProof(Payload):
    """Points at this device's own door events. `occupied` is None without a sensor.

    A number is None when the power was out while the door moved. Occupancy then has to be True.
    """

    opened_sequence: Sequence | None
    closed_sequence: Sequence | None
    occupied: bool | None


class Deposit(Movement):
    door: DoorProof


class PutBack(Movement):
    item_inside: Literal[True]


class PutBackAtADoor(PutBack):
    report: Literal["WRONG_PARCEL", "DAMAGED", "OTHER"]


class TakeCustody(Movement):
    """`approval_id` names what two people approved in their own sessions. The device never says
    who they are."""

    approval_id: Text
    reason: Text


class Manual(Movement):
    """Keyed in from paper. `stated_at_ms` is the time on the paper, which no clock measured."""

    stated_at_ms: Count
    keyed_by: Text
    paper_code: Text | None


class AttemptFailed(Payload):
    parcel_id: Text
    leg_id: Text | None
    reason: Literal[
        "NOT_FOUND",
        "NOT_ANSWERING",
        "REFUSED",
        "UNSAFE",
        "CLOSED",
        "PAYMENT_NOT_ANSWERED",
        "LEFT_EARLY",
    ]


class RecipientRefused(Payload):
    parcel_id: Text
    reason: Literal["NOT_ORDERED", "DAMAGED", "CHANGED_MIND"]


class PaymentClaimed(Payload):
    """The recipient says that they paid the seller. Nobody at the device can confirm it."""

    parcel_id: Text


class DoorOpened(Payload):
    compartment_id: Text
    cause: Literal["GRANT", "COMMAND", "UNCOMMANDED", "FOUND_AT_BOOT"]
    grant_id: Text | None = None
    command_id: Text | None = None


class DoorClosed(Payload):
    compartment_id: Text
    occupied: bool | None


class CodeAccepted(Payload):
    """Written with the code's use, before the door moves. It moves no parcel."""

    compartment_id: Text
    grant_id: Text


class ContentsUnknown(Payload):
    """Nobody can say from here where the parcel is. A person has to look."""

    compartment_id: Text
    grant_id: Text
    parcel_id: Text
    reason: Literal["DOOR_NOT_SEEN_OPEN", "POWER_LOST", "ANOTHER_CODE_USED"]
    occupied: bool | None


class CodeRejected(Payload):
    """Never carries what was typed."""

    reason: Literal[
        "WRONG_CODE", "ALREADY_USED", "LOCKED", "NOT_YET_VALID", "EXPIRED", "KEYPAD_LOCKED"
    ]
    grant_id: Text | None = None


class Tamper(Payload):
    reason: Literal["DOOR_OPENED_UNCOMMANDED", "COMMAND_FLOOD"]
    compartment_id: Text | None = None


class Heartbeat(Payload):
    battery_pct: Annotated[int, Field(ge=0, le=100)]
    mains: bool
    unsynced: Count
    booted: bool = False
    open_compartment_ids: tuple[Text, ...] = ()


class OnDuty(Payload):
    person_id: Text | None
    checked_by: Literal["PIN", "SIGN_IN"] | None


class OpenFailed(Payload):
    """Not named by the custody document: a door was told to open and no opening was seen."""

    compartment_id: Text
    reason: Literal["LOCK_DID_NOT_MOVE", "DOOR_NOT_SEEN_OPEN", "POWER_LOST"]
    grant_id: Text | None = None
    command_id: Text | None = None


CUSTODY_PAYLOADS: Mapping[str, type[Movement]] = MappingProxyType(
    {
        "COLLECT": Movement,
        "TRANSFER": Movement,
        "DEPOSIT": Deposit,
        "HANDOVER": HandOver,
        "PUT_BACK": PutBack,
        "RETURN": Movement,
        "RETURN_HANDOVER": Movement,
        "TAKE_CUSTODY": TakeCustody,
        "MANUAL": Manual,
    }
)

OBSERVATION_PAYLOADS: Mapping[str, type[Payload]] = MappingProxyType(
    {
        "ATTEMPT_FAILED": AttemptFailed,
        "PAYMENT_CLAIMED": PaymentClaimed,
        "RECIPIENT_REFUSED": RecipientRefused,
        "DOOR_OPENED": DoorOpened,
        "DOOR_CLOSED": DoorClosed,
        "CODE_ACCEPTED": CodeAccepted,
        "CODE_REJECTED": CodeRejected,
        "CONTENTS_UNKNOWN": ContentsUnknown,
        "TAMPER": Tamper,
        "HEARTBEAT": Heartbeat,
        "ON_DUTY": OnDuty,
        "OPEN_FAILED": OpenFailed,
    }
)

PAYLOADS: Mapping[str, type[Payload]] = MappingProxyType(
    {**CUSTODY_PAYLOADS, **OBSERVATION_PAYLOADS}
)


def parse_payload(kind: str, payload: JsonObject) -> Payload | None:
    """None when the kind is unknown or the payload does not match its schema.

    A field without a value is sent as null. Leaving it out is refused, because the two forms
    would give one fact two hashes.
    """
    model = PAYLOADS.get(kind)
    if model is None:
        return None
    try:
        sent = canonical_json(payload)
        parsed = model.model_validate_json(sent)
    except (NotCanonicalError, ValidationError):
        return None
    return parsed if canonical_json(parsed.to_wire()) == sent else None
