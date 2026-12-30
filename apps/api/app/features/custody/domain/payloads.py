"""What a payload of each kind holds. Every field is present, and null when it has no value, so one
fact has one form and one hash."""

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Literal, cast, get_args

from easylocker_rules import CustodyEvent, Holder
from easylocker_rules.custody import EventKind, HolderKind

Check = Callable[[Any], bool]
Fields = Mapping[str, Check]

_UUID = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}")
_SHA256 = re.compile(r"[0-9a-f]{64}")


def _id(value: Any) -> bool:
    """One spelling for each id, or two spellings would be two parcels."""
    return isinstance(value, str) and _UUID.fullmatch(value) is not None


def _text(value: Any) -> bool:
    return isinstance(value, str) and 1 <= len(value) <= 200


def _whole(least: int, most: int | None = None) -> Check:
    return lambda value: type(value) is int and value >= least and (most is None or value <= most)


def _flag(value: Any) -> bool:
    return isinstance(value, bool)


def _maybe(check: Check) -> Check:
    return lambda value: value is None or check(value)


def _among(*names: str) -> Check:
    return lambda value: isinstance(value, str) and value in names


def _record(fields: Fields) -> Check:
    return lambda value: (
        isinstance(value, dict)
        and value.keys() == fields.keys()
        and all(check(value[name]) for name, check in fields.items())
    )


def _list_of(check: Check) -> Check:
    return lambda value: isinstance(value, list) and all(check(item) for item in value)


def _two_people(value: Any) -> bool:
    return _list_of(_id)(value) and len(value) == len(set(value)) == 2


_HOLDER = _record({"kind": _among(*get_args(HolderKind)), "id": _id})
_POSITION = _maybe(
    _record(
        {
            "lat_e7": _whole(-900_000_000, 900_000_000),
            "lon_e7": _whole(-1_800_000_000, 1_800_000_000),
            "accuracy_m": _whole(0),
        }
    )
)
_POSITION_HASH = _maybe(
    lambda value: isinstance(value, str) and _SHA256.fullmatch(value) is not None
)
_MOVEMENT: Fields = MappingProxyType(
    {
        "parcel_id": _id,
        "leg_id": _maybe(_id),
        "from_holder": _HOLDER,
        "to_holder": _HOLDER,
        "handover_id": _id,
        "grant_id": _maybe(_id),
        "position_hash": _POSITION_HASH,
        "distance_to_place_m": _maybe(_whole(0)),
        "evidence_refs": _list_of(
            _record(
                {
                    "kind": _among("PHOTO", "SIGNATURE"),
                    "sha256": lambda value: (
                        isinstance(value, str) and _SHA256.fullmatch(value) is not None
                    ),
                }
            )
        ),
    }
)
_TAKEN_BY: Fields = {
    "who": _among("RECIPIENT", "NAMED", "OTHER"),
    "named_since_ms": _maybe(_whole(0)),
    "id_seen": _maybe(_flag),
}
_TAKEN_BY_BEFORE: Fields = {
    "who": _among("NAMED", "OTHER"),
    "named_since_ms": _maybe(_whole(0)),
}
"""Without the question whether they showed an ID."""
_DOOR = _record(
    {
        "opened_sequence": _maybe(_whole(1)),
        "closed_sequence": _maybe(_whole(1)),
        "occupied": _maybe(_flag),
    }
)

WHY_PUT_BACK = ("WRONG_PARCEL", "DAMAGED", "OTHER")
_PUT_BACK: Fields = {**_MOVEMENT, "item_inside": lambda value: value is True}

CUSTODY_FIELDS: Mapping[str, Fields] = MappingProxyType(
    {
        "COLLECT": _MOVEMENT,
        "TRANSFER": _MOVEMENT,
        "DEPOSIT": {**_MOVEMENT, "door": _DOOR},
        "HANDOVER": {**_MOVEMENT, "taken_by": _maybe(_record(_TAKEN_BY))},
        "PUT_BACK": {**_PUT_BACK, "report": _among(*WHY_PUT_BACK)},
        "RETURN": _MOVEMENT,
        "RETURN_HANDOVER": _MOVEMENT,
        "TAKE_CUSTODY": {**_MOVEMENT, "approval_id": _id, "reason": _text},
        "MANUAL": {
            **_MOVEMENT,
            "stated_at_ms": _whole(0),
            "keyed_by": _text,
            "paper_code": _maybe(_text),
        },
    }
)


def _with_position_inside(fields: Fields) -> Fields:
    """As an earlier release signs it: the position itself."""
    kept = {name: check for name, check in fields.items() if name != "position_hash"}
    return {**kept, "position": _POSITION}


_EARLIER: Mapping[str, Fields] = {
    "TAKE_CUSTODY": {**_MOVEMENT, "approver_ids": _two_people, "reason": _text},
    "HANDOVER": _MOVEMENT,
    "PUT_BACK": _PUT_BACK,
}
_WITHOUT_WHO: Mapping[str, tuple[Fields, ...]] = {
    "HANDOVER": (_MOVEMENT, {**_MOVEMENT, "taken_by": _record(_TAKEN_BY_BEFORE)})
}
EARLIER_FIELDS: Mapping[str, tuple[Fields, ...]] = MappingProxyType(
    {
        kind: (
            *_WITHOUT_WHO.get(kind, ()),
            *(_with_position_inside(form) for form in (fields, _EARLIER.get(kind)) if form),
        )
        for kind, fields in CUSTODY_FIELDS.items()
    }
)
"""The forms that earlier releases of the device app send. They sign the exact position. For
TAKE_CUSTODY one names two people. They must have approved in their own sessions all the same. For
PUT_BACK one says no reason, which is enough from a counter or a locker, where the parcel stays in
one place. For HANDOVER one does not say who came."""

WHY_LEFT_EARLY = ("RAIN", "LATE", "OTHER")
_VISIT: Fields = MappingProxyType(
    {
        "id": _id,
        "arrived_at_ms": _whole(0),
        "waited_ms": _whole(0),
        "has_number": _flag,
        "calls": _list_of(
            _record(
                {
                    "at_ms": _whole(0),
                    "result": _among("CONNECTED", "NO_ANSWER", "OFF", "DIALLER"),
                }
            )
        ),
        "left_because": _maybe(_among(*WHY_LEFT_EARLY)),
        **{
            name: _MOVEMENT[name]
            for name in ("position_hash", "distance_to_place_m", "evidence_refs")
        },
    }
)
"""One stop of a rider. It is complete in itself, so nothing that arrives before or after it, or
never, changes what it says."""

PAYMENT_CLAIMED = "PAYMENT_CLAIMED"
"""A recipient told whoever holds the parcel that they paid the seller. It is what they said, not
a payment."""

ATTEMPT_FAILED = "ATTEMPT_FAILED"
"""A rider could not hand the parcel over at the door, and says why."""

RECIPIENT_REFUSED = "RECIPIENT_REFUSED"
ON_DUTY = "ON_DUTY"
"""The recipient saw the parcel, before they gave their code, and does not want it."""

HEARD_BY_THE_HOLDER = frozenset({PAYMENT_CLAIMED, ATTEMPT_FAILED, RECIPIENT_REFUSED})
"""What counts only when it comes from whoever has the parcel, and waits until the hand-off that
gave it to them is known."""

OBSERVATION_FIELDS: Mapping[str, Fields] = MappingProxyType(
    {
        PAYMENT_CLAIMED: {"parcel_id": _id},
        ATTEMPT_FAILED: {
            "parcel_id": _id,
            "leg_id": _maybe(_id),
            "reason": _among(
                "NOT_FOUND",
                "NOT_ANSWERING",
                "REFUSED",
                "UNSAFE",
                "CLOSED",
                "PAYMENT_NOT_ANSWERED",
                "LEFT_EARLY",
            ),
            "visit": _record(_VISIT),
        },
        RECIPIENT_REFUSED: {
            "parcel_id": _id,
            "reason": _among("NOT_ORDERED", "DAMAGED", "CHANGED_MIND", "NOT_SAID"),
            "visit": _maybe(_record({**_VISIT, "met": _flag})),
        },
        "DOOR_OPENED": {
            "compartment_id": _id,
            "cause": _among("GRANT", "COMMAND", "UNCOMMANDED", "FOUND_AT_BOOT"),
            "grant_id": _maybe(_id),
            "command_id": _maybe(_id),
        },
        "DOOR_CLOSED": {"compartment_id": _id, "occupied": _maybe(_flag)},
        "CODE_ACCEPTED": {"compartment_id": _id, "grant_id": _id},
        "CODE_REJECTED": {
            "reason": _among(
                "WRONG_CODE", "ALREADY_USED", "LOCKED", "NOT_YET_VALID", "EXPIRED", "KEYPAD_LOCKED"
            ),
            "grant_id": _maybe(_id),
        },
        "CONTENTS_UNKNOWN": {
            "compartment_id": _id,
            "grant_id": _id,
            "parcel_id": _id,
            "reason": _among("DOOR_NOT_SEEN_OPEN", "POWER_LOST", "ANOTHER_CODE_USED"),
            "occupied": _maybe(_flag),
        },
        "TAMPER": {
            "reason": _among("DOOR_OPENED_UNCOMMANDED", "COMMAND_FLOOD"),
            "compartment_id": _maybe(_id),
        },
        "HEARTBEAT": {
            "battery_pct": _whole(0, 100),
            "mains": _flag,
            "unsynced": _whole(0),
            "booted": _flag,
            "open_compartment_ids": _list_of(_id),
        },
        ON_DUTY: {
            "person_id": _maybe(_id),
            "checked_by": _maybe(_among("PIN", "SIGN_IN")),
        },
        "OPEN_FAILED": {
            "compartment_id": _id,
            "reason": _among("LOCK_DID_NOT_MOVE", "DOOR_NOT_SEEN_OPEN", "POWER_LOST"),
            "grant_id": _maybe(_id),
            "command_id": _maybe(_id),
        },
    }
)


_FAILED = OBSERVATION_FIELDS[ATTEMPT_FAILED]
EARLIER_OBSERVATION_FIELDS: Mapping[str, tuple[Fields, ...]] = MappingProxyType(
    {
        ATTEMPT_FAILED: (
            {**_FAILED, "visit": _record(_with_position_inside(_VISIT))},
            {name: check for name, check in _FAILED.items() if name != "visit"},
        ),
        RECIPIENT_REFUSED: (
            {"parcel_id": _id, "reason": _among("NOT_ORDERED", "DAMAGED", "CHANGED_MIND")},
        ),
    }
)
"""One earlier app signs the exact position in its visit. The one before says only why, so nobody
can tell from it whether the rider waited. The earlier refusal has no visit, which is enough from a
place."""

NewerForm = Literal[
    "ATTEMPT_FAILED.visit",
    "HANDOVER.taken_by",
    "HANDOVER.id_seen",
    "RECIPIENT_REFUSED",
    "RECIPIENT_REFUSED.visit",
    "position_hash",
    "ON_DUTY",
]
ACCEPTS: tuple[NewerForm, ...] = get_args(NewerForm)
"""What a device may send although an earlier release of this server would set it aside. A device
that was never told so keeps to the older form."""


@dataclass(frozen=True)
class DoorProof:
    """Numbers of the controller's own door events. Both are None when the power was out."""

    opened_sequence: int | None
    closed_sequence: int | None
    occupied: bool | None


@dataclass(frozen=True)
class TakenBy:
    """Who collected it, as the staff said. Whom the recipient named is only said by the moment they
    did it, so that a name from before is seen to be one. `id_seen` is yes or no and nothing else
    about the ID. It is None when nobody was asked, which is nobody's fault."""

    who: Literal["RECIPIENT", "NAMED", "OTHER"]
    named_since_ms: int | None
    id_seen: bool | None = None


@dataclass(frozen=True)
class CustodyReport:
    """A custody event as a device reported it, with what only some kinds carry."""

    event: CustodyEvent
    fields: Mapping[str, Any]

    @property
    def stated_at_ms(self) -> int | None:
        return self.fields.get("stated_at_ms")

    @property
    def paper_code(self) -> str | None:
        return self.fields.get("paper_code")

    @property
    def taken_by(self) -> TakenBy | None:
        taken_by = self.fields.get("taken_by")
        return TakenBy(**taken_by) if taken_by else None

    @property
    def door(self) -> DoorProof | None:
        door = self.fields.get("door")
        return DoorProof(**door) if door else None

    @property
    def item_inside(self) -> bool:
        return self.fields.get("item_inside") is True

    @property
    def approval_id(self) -> str | None:
        return self.fields.get("approval_id")

    @property
    def approver_ids(self) -> tuple[str, ...]:
        return tuple(self.fields.get("approver_ids", ()))

    @property
    def reason(self) -> str:
        return str(self.fields.get("reason", ""))


@dataclass(frozen=True)
class Observation:
    """An event that moves no parcel."""

    kind: str
    fields: Mapping[str, Any]


def read_payload(
    kind: str, payload: Mapping[str, Any], occurred_at_ms: int
) -> CustodyReport | Observation | None:
    """None for an unknown kind, and for a payload that does not match its kind exactly."""
    if kind in CUSTODY_FIELDS:
        forms = (CUSTODY_FIELDS[kind], *EARLIER_FIELDS[kind])
        if not any(_record(form)(payload) for form in forms):
            return None
        if (
            kind == "PUT_BACK"
            and payload["to_holder"]["kind"] == "RIDER"
            and "report" not in payload
        ):
            return None
        taken_by = payload.get("taken_by")
        if taken_by and (taken_by["who"] == "NAMED") is (taken_by["named_since_ms"] is None):
            return None
        event = CustodyEvent(
            kind=cast(EventKind, kind),
            parcel_id=payload["parcel_id"],
            leg_id=payload["leg_id"],
            from_holder=Holder(**payload["from_holder"]),
            to_holder=Holder(**payload["to_holder"]),
            handover_id=payload["handover_id"],
            grant_id=payload["grant_id"],
            occurred_at_ms=occurred_at_ms,
        )
        return CustodyReport(event, payload)
    if kind not in OBSERVATION_FIELDS:
        return None
    known = (OBSERVATION_FIELDS[kind], *EARLIER_OBSERVATION_FIELDS.get(kind, ()))
    if not any(_record(form)(payload) for form in known):
        return None
    if kind in (ATTEMPT_FAILED, RECIPIENT_REFUSED) and not _says_why_left(payload):
        return None
    if kind == ON_DUTY and payload["person_id"] is None and payload["checked_by"]:
        return None
    return Observation(kind, payload)


def _says_why_left(payload: Mapping[str, Any]) -> bool:
    visit = payload.get("visit")
    if visit is None:
        return True
    left_early = payload["reason"] == "LEFT_EARLY"
    return left_early is (visit["left_because"] is not None)
