from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.custody import CARRIER, OPERATOR, DeviceWorld, custody_world, in_ms

from app.features.devices.domain import DeviceKind
from app.features.parcels.domain.values import Destination
from device_sim.device import DeviceIdentity, Pairing, SimulatedDevice
from device_sim.entropy import SeededEntropy
from device_sim.payloads import Heartbeat, HolderRef
from device_sim.signing import SigningKey
from easylocker_rules import PublicKey


@pytest.fixture
def world(database, clock):
    yield from custody_world(database, clock)


@dataclass(frozen=True)
class Unit:
    """One of the simulator's devices, paired with the real server."""

    device: SimulatedDevice
    holder: HolderRef

    @property
    def id(self) -> str:
        return self.device.device_id


class Crew:
    """Devices that write real signed logs, and send them to the real endpoint."""

    def __init__(self, world: DeviceWorld) -> None:
        self.world = world
        self.entropy = SeededEntropy("crew")

    def now_ms(self) -> int:
        return in_ms(self.world.clock.now())

    def phone(self, organisation: UUID = CARRIER) -> Unit:
        rider = self.world.person()
        identity = DeviceIdentity(str(uuid4()), "field_phone", rider_id=str(rider))
        return self._pair(identity, HolderRef(kind="RIDER", id=str(rider)), organisation)

    def desk(self, at: HolderRef | None = None, organisation: UUID = CARRIER) -> Unit:
        holder = at or self.place(organisation)
        identity = DeviceIdentity(str(uuid4()), "desk", location_id=holder.id)
        return self._pair(identity, holder, organisation)

    def operations(self) -> Unit:
        location = str(self.world.location(organisation=OPERATOR))
        identity = DeviceIdentity(str(uuid4()), "operations", location_id=location)
        return self._pair(identity, HolderRef(kind="OPERATOR", id=str(OPERATOR)), OPERATOR)

    def place(self, organisation: UUID = CARRIER) -> HolderRef:
        location = self.world.location(organisation=organisation)
        return HolderRef(kind="LOCATION", id=str(location))

    def _pair(self, identity: DeviceIdentity, holder: HolderRef, organisation: UUID) -> Unit:
        key = SigningKey.generate(self.entropy)
        device = SimulatedDevice(
            identity,
            Pairing(key, b"v" * 32, SigningKey.generate(self.entropy).public),
            self,
            self.entropy.child(identity.device_id),
        )
        self.world.device(
            UUID(identity.device_id),
            DeviceKind(identity.kind),
            PublicKey.from_hex(key.public.alg, key.public.hex),
            key.sign,
            rider=UUID(identity.rider_id) if identity.rider_id else None,
            location=UUID(identity.location_id) if identity.location_id else None,
            organisation=organisation,
        )
        return Unit(device, holder)

    def parcel(
        self, holder: HolderRef, state: str = "IN_TRANSIT", to: HolderRef | None = None
    ) -> str:
        end = Destination("POINT", location_id=to.id) if to else None
        return self.world.parcel(state, holder.to_rule(), destination=end)

    def move(
        self,
        unit: Unit,
        parcel: str,
        giver: Unit | HolderRef,
        taker: Unit | HolderRef,
        kind: str = "TRANSFER",
        **more: Any,
    ) -> Any:
        ends = [end.holder if isinstance(end, Unit) else end for end in (giver, taker)]
        fields = {
            "parcel_id": parcel,
            "leg_id": None,
            "from_holder": ends[0].to_wire(),
            "to_holder": ends[1].to_wire(),
            "handover_id": str(uuid4()),
            "grant_id": None,
            "position": None,
            "distance_to_place_m": None,
            "evidence_refs": [],
            **more,
        }
        return unit.device.record_unchecked(kind, fields)

    def beat(self, unit: Unit, **changes: Any) -> Any:
        usual = Heartbeat(battery_pct=80, mains=False, unsynced=0).to_wire()
        return unit.device.record_unchecked("HEARTBEAT", {**usual, **changes})

    def batch(self, unit: Unit, *events: Any) -> dict[str, Any]:
        sent = [event if isinstance(event, dict) else event.to_wire() for event in events]
        return {
            "batch_id": str(uuid4()),
            "device_id": unit.id,
            "sent_at_ms": self.now_ms(),
            "events": sent,
        }

    def send(self, unit: Unit, *events: Any) -> Any:
        response = self.world.post(unit.id, self.batch(unit, *events))
        assert response.status_code == 200, response.text
        return response.json()

    def outcomes(self, answer: Any) -> list[tuple[str, str | None]]:
        return [(item["outcome"], item["reason"]) for item in answer["results"]]

    def exceptions(self, **wanted: Any) -> list[dict[str, Any]]:
        found = self.world.rows("SELECT * FROM custody_exception ORDER BY created_at, id")
        return [row for row in found if all(row[key] == value for key, value in wanted.items())]

    def chain(self, parcel: str) -> list[tuple[str, str, str]]:
        rows = self.world.rows(
            "SELECT kind, from_id, to_id FROM custody_event WHERE parcel_id = %s"
            " ORDER BY chain_order",
            UUID(parcel),
        )
        return [(row["kind"], str(row["from_id"]), str(row["to_id"])) for row in rows]


@pytest.fixture
def crew(world) -> Crew:
    return Crew(world)
