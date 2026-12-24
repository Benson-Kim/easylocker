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


@dataclass(frozen=True)
class MaintenanceCaseRequired:
    """Nobody could learn what the door did in time. The case owns the command from here."""

    command_id: UUID


@dataclass(frozen=True)
class RateCapReached:
    device_id: UUID


UnlockEvent = (
    DoorStateQueryDue
    | UnlockSettled
    | UnexpectedDoorOpening
    | MaintenanceCaseRequired
    | RateCapReached
)
