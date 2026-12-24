from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class DoorStateQueryDue:
    command_id: UUID


@dataclass(frozen=True)
class UnlockSettled:
    command_id: UUID
    status: str


@dataclass(frozen=True)
class UnexpectedDoorOpening:
    """The door opened for a command already settled as not opened. A person must look."""

    command_id: UUID


UnlockEvent = DoorStateQueryDue | UnlockSettled | UnexpectedDoorOpening
