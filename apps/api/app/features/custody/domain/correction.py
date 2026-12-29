from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any
from uuid import UUID, uuid4

from app.features.custody.domain.our_word import DeliveredByOurWord
from app.shared.errors import Conflict, StaleVersion, ValidationFailed
from easylocker_rules import CustodyEvent, Holder
from easylocker_rules.custody import HolderKind, MovementKind

CORRECTED_BETWEEN: Mapping[HolderKind, frozenset[HolderKind]] = MappingProxyType(
    {
        "SELLER": frozenset({"RIDER", "LOCATION"}),
        "RIDER": frozenset({"SELLER", "RIDER", "LOCATION", "RECIPIENT"}),
        "LOCATION": frozenset({"SELLER", "RIDER", "LOCATION", "RECIPIENT"}),
    }
)
"""A delivery is undone only when it stood on our word alone and its recipient denies it. Goods in
our own care change hands in their own way, and no locker is fitted yet."""


@dataclass
class Correction:
    """What really happened to a parcel, when no device can say it any more. One person writes it
    down and a second one agrees to exactly this. Only then the holder changes, by a new entry in
    the chain."""

    id: UUID
    parcel_id: UUID
    from_holder: Holder
    to_holder: Holder
    happened_at: datetime
    evidence: str = field(repr=False)
    recipient_agrees: bool
    written_by: UUID
    created_at: datetime
    updated_at: datetime
    version: int = 1
    applied_at: datetime | None = None
    applied_by: UUID | None = None

    @classmethod
    def write(
        cls,
        parcel_id: UUID,
        from_holder: Holder,
        to_holder: Holder,
        happened_at: datetime,
        evidence: str,
        by: UUID,
        now: datetime,
        *,
        recipient_agrees: bool,
        undoes: DeliveredByOurWord | None = None,
    ) -> "Correction":
        if to_holder == from_holder:
            raise Conflict("The parcel is recorded there already.", code="holder_is_right")
        if undoes is not None:
            undoes.require_undoable(to_holder)
        elif to_holder.kind not in CORRECTED_BETWEEN.get(from_holder.kind, ()):
            raise Conflict("This holder cannot be corrected here.", code="holder_not_correctable")
        if happened_at > now:
            raise ValidationFailed("That is in the future.", code="time_in_the_future")
        if to_holder.kind == "RECIPIENT" and not recipient_agrees:
            raise ValidationFailed(
                "Ask the recipient first whether they have the parcel.",
                code="recipient_must_agree",
            )
        return cls(
            uuid4(),
            parcel_id,
            from_holder,
            to_holder,
            happened_at,
            evidence,
            recipient_agrees,
            by,
            now,
            now,
        )

    @property
    def undoes_a_delivery(self) -> bool:
        return self.from_holder.kind == "RECIPIENT"

    @property
    def movement(self) -> MovementKind:
        if self.undoes_a_delivery:
            return "PUT_BACK"
        if self.from_holder.kind == "SELLER":
            return "COLLECT"
        if self.to_holder.kind == "RECIPIENT":
            return "HANDOVER"
        return "RETURN_HANDOVER" if self.to_holder.kind == "SELLER" else "TRANSFER"

    @property
    def event(self) -> CustodyEvent:
        return CustodyEvent(
            kind=self.movement,
            parcel_id=str(self.parcel_id),
            leg_id=None,
            from_holder=self.from_holder,
            to_holder=self.to_holder,
            handover_id=str(self.id),
            grant_id=None,
            occurred_at_ms=int(self.happened_at.timestamp() * 1000),
        )

    def apply(
        self, expected_version: int, holder: Holder, by: UUID, now: datetime, *, moved_on: bool
    ) -> None:
        """moved_on: it changed hands after this was written, even if it came back."""
        if self.version != expected_version:
            raise StaleVersion
        if self.applied_at is not None:
            raise Conflict("This correction was already made.", code="already_corrected")
        if moved_on or holder != self.from_holder:
            raise Conflict(
                "The parcel changed hands after this was written. Look again, and write a new one.",
                code="holder_moved_on",
            )
        self.applied_at, self.applied_by = now, by
        self.version += 1
        self.updated_at = now

    def agrees_with(self, report: CustodyEvent) -> bool:
        """The same two sides. A person gives the time as well as they can, so that may differ."""
        return (report.from_holder, report.to_holder) == (self.from_holder, self.to_holder)

    def snapshot(self) -> dict[str, Any]:
        """What was typed stays on the record."""
        return {
            "parcel_id": str(self.parcel_id),
            "from": self.from_holder.kind,
            "to": self.to_holder.kind,
            "recipient_agrees": self.recipient_agrees,
            "applied": self.applied_at is not None,
        }
