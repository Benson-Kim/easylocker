from dataclasses import dataclass, replace
from typing import Any

from device_sim.journal import DurableState
from device_sim.messages import GrantRecord

_DOORS = "doors"


@dataclass(frozen=True)
class DoorSession:
    """One opening, from the decision to open until the door has closed again.

    `opened_sequence` is the device's own event that saw the door open, or None until then.
    """

    compartment_id: str
    grant: GrantRecord | None = None
    command_id: str | None = None
    opened_sequence: int | None = None

    @property
    def grant_id(self) -> str | None:
        return self.grant.grant_id if self.grant else None

    def opened_again_by(self, command_id: str | None) -> "DoorSession":
        return replace(self, command_id=command_id)

    def seen_open(self, sequence: int) -> "DoorSession":
        """Later openings keep the first number and forget the command that caused them."""
        first = self.opened_sequence or sequence
        return replace(
            self, opened_sequence=first, command_id=None if self.grant else self.command_id
        )


class DoorSessions:
    """The openings that are not finished, kept through a power cut."""

    def __init__(self, state: DurableState) -> None:
        self._state = state

    def find(self, compartment_id: str) -> DoorSession | None:
        stored = self._all().get(compartment_id)
        if stored is None:
            return None
        grant = stored["grant"]
        return DoorSession(**{**stored, "grant": GrantRecord.from_wire(grant) if grant else None})

    def save(self, session: DoorSession) -> None:
        stored = {**session.__dict__, "grant": session.grant.to_wire() if session.grant else None}
        self._state.save(_DOORS, {**self._all(), session.compartment_id: stored})

    def end(self, compartment_id: str) -> None:
        self._state.save(
            _DOORS, {name: kept for name, kept in self._all().items() if name != compartment_id}
        )

    def _all(self) -> dict[str, Any]:
        return self._state.load(_DOORS) or {}
