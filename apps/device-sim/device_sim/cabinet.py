from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from device_sim.clock import HOUR_MS
from device_sim.messages import DoorReading


@dataclass
class Compartment:
    """One physical door and what is behind it."""

    compartment_id: str
    number: int
    is_open: bool = False
    contains_item: bool = False
    jammed: bool = False
    sensor_failed: bool = False
    jams_met: int = 0
    openings_missed: int = 0

    def pulse_lock(self) -> bool:
        """Drive the lock. True when the bolt moved, which the lock board reports by itself."""
        if self.jammed:
            self.jams_met += 1
            return False
        self.is_open = True
        return True

    def read_door(self) -> DoorReading:
        """A failed sensor reads closed, whatever the door does."""
        if self.is_open and self.sensor_failed:
            self.openings_missed += 1
            return "CLOSED"
        return "OPEN" if self.is_open else "CLOSED"


class Cabinet:
    def __init__(self, compartments: Iterable[Compartment], has_occupancy_sensor: bool) -> None:
        self.compartments: Mapping[str, Compartment] = {
            compartment.compartment_id: compartment for compartment in compartments
        }
        self._has_occupancy_sensor = has_occupancy_sensor

    def __getitem__(self, compartment_id: str) -> Compartment:
        return self.compartments[compartment_id]

    def read_occupied(self, compartment_id: str) -> bool | None:
        return self[compartment_id].contains_item if self._has_occupancy_sensor else None

    def seen_open(self) -> tuple[str, ...]:
        return tuple(
            compartment_id
            for compartment_id, compartment in self.compartments.items()
            if compartment.read_door() == "OPEN"
        )


@dataclass(frozen=True)
class PowerProfile:
    capacity_mwh: int = 240_000
    load_mw: int = 5_000
    charge_mw: int = 20_000


class PowerSupply:
    """Mains with a battery behind it. The controller dies when the battery is flat."""

    def __init__(self, now_ms: int, profile: PowerProfile | None = None) -> None:
        self._profile = profile or PowerProfile()
        self._capacity = self._profile.capacity_mwh * HOUR_MS
        self._charge = self._capacity
        self._updated_ms = now_ms
        self.mains = True

    @property
    def battery_pct(self) -> int:
        return 100 * self._charge // self._capacity

    @property
    def is_flat(self) -> bool:
        return self._charge == 0 and not self.mains

    def run_until(self, now_ms: int) -> None:
        rate = self._profile.charge_mw if self.mains else -self._profile.load_mw
        charge = self._charge + rate * (now_ms - self._updated_ms)
        self._charge = max(0, min(self._capacity, charge))
        self._updated_ms = now_ms

    def set_mains(self, present: bool, now_ms: int) -> None:
        self.run_until(now_ms)
        self.mains = present
