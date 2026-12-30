"""Where a device was, to the metre. The signed event holds a hash of it, or the position itself
from an earlier release. Here the two are taken apart, so that the position can be deleted."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from easylocker_rules import InvalidRuleInputError, SaltedPosition, position_hash

DROPPED = {"taken_out": "dropped"}
KEPT_APART = {"taken_out": "kept apart"}
"""Stands where an earlier release signed the position itself. Until it is deleted it can be put
back, and the event proves itself."""

DEEPEST = 32
AREA_E7 = 100_000
"""A hundredth of a degree, which is about a kilometre."""

_PLACES = frozenset({"position", "lat_e7", "lon_e7", "lat", "lon", "lng", "latitude", "longitude"})
_FIELDS = ("lat_e7", "lon_e7", "accuracy_m")
PositionsBeside = Mapping[str, SaltedPosition]
NONE_BESIDE: PositionsBeside = MappingProxyType({})


class Ambiguous:
    """A JSON object that named a field twice. Two parsers would read it differently."""

    def __init__(self, pairs: Sequence[tuple[str, Any]]) -> None:
        self.pairs = pairs


@dataclass(frozen=True)
class KeptPosition:
    """salt is None when the event itself held the position."""

    lat_e7: int = field(repr=False)
    lon_e7: int = field(repr=False)
    accuracy_m: int
    salt: str | None = field(default=None, repr=False)

    @classmethod
    def of(cls, payload: Mapping[str, Any], beside: PositionsBeside) -> "KeptPosition | None":
        """None as well when what came beside the event is not what it signed."""
        holder = _holder(payload)
        proof, signed = holder.get("position_hash"), holder.get("position")
        if isinstance(proof, str) and proof in beside:
            found = beside[proof]
            return cls(found.lat_e7, found.lon_e7, found.accuracy_m, found.salt)
        if not isinstance(signed, dict) or signed.keys() != set(_FIELDS):
            return None
        return cls(*(signed[name] for name in _FIELDS)) if _is_exact(signed) else None

    @property
    def area(self) -> tuple[int, int]:
        lat, lon = (AREA_E7 * round(part / AREA_E7) for part in (self.lat_e7, self.lon_e7))
        return lat, lon

    @property
    def signed(self) -> dict[str, int]:
        return {name: getattr(self, name) for name in _FIELDS}


def read_beside(sent: Iterable[Any]) -> PositionsBeside:
    """What fits no event is left out. It is never a reason to refuse a batch."""
    found = {}
    for item in sent:
        try:
            position = SaltedPosition(**item)
            found[position_hash(position)] = position
        except (TypeError, InvalidRuleInputError):
            continue
    return found


def was_signed(payload: Mapping[str, Any]) -> bool:
    """Whether the device said where it was, kept or not."""
    holder = _holder(payload)
    return holder.get("position") is not None or holder.get("position_hash") is not None


def without_position(payload: Mapping[str, Any]) -> dict[str, Any]:
    visit = payload.get("visit")
    kept = {
        name: value
        for name, value in payload.items()
        if name not in ("position", "position_hash", "visit")
    }
    if isinstance(visit, Mapping):
        kept["visit"] = without_position(visit)
    return kept


def take_out(sent: Any, depth: int = 0) -> Any:
    """What was sent, with every exact position gone, wherever a faulty app put it."""
    if depth > DEEPEST:
        return {"too_deep": True}
    if isinstance(sent, Ambiguous):
        return Ambiguous([(name, _take(name, item, depth)) for name, item in sent.pairs])
    if isinstance(sent, dict):
        return {name: _take(name, item, depth) for name, item in sent.items()}
    if isinstance(sent, list):
        return [take_out(item, depth + 1) for item in sent]
    return sent


def _take(name: str, item: Any, depth: int) -> Any:
    if name in _PLACES and item is not None:
        return DROPPED
    return take_out(item, depth + 1)


def take_apart(sent: Any, position: KeptPosition | None) -> Any:
    stored = take_out(sent)
    if position is not None and position.salt is None:
        _holder(stored["payload"])["position"] = KEPT_APART
    return stored


def put_back(stored: Any, position: KeptPosition | None) -> Any:
    """The event as it was signed, or without a position when that is deleted."""
    payload = stored.get("payload") if isinstance(stored, dict) else None
    holder = _holder(payload) if isinstance(payload, dict) else {}
    if holder.get("position") == KEPT_APART:
        holder["position"] = position.signed if position is not None else None
    return stored


def _holder(payload: Mapping[str, Any]) -> Any:
    """A hand-off says where it was itself, a visit says it inside."""
    visit = payload.get("visit")
    return visit if isinstance(visit, dict) else payload


def _is_exact(signed: Mapping[str, Any]) -> bool:
    try:
        SaltedPosition(**signed, salt="0" * 32)
    except InvalidRuleInputError:
        return False
    return all(type(signed[name]) is int for name in _FIELDS)
