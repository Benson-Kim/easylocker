"""Parcels on the road, seen from outside: phones that pair, ask for codes, work without network
and sync, and people who receive codes. Everything goes through HTTP and the worker's consumers,
with the partners of a running system."""

import json
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import and_, select

from app.features.access_grants.consumers import GrantDelivery, access_grant_consumers
from app.features.access_grants.events import CODE_LOCKED
from app.features.access_grants.ports import CodeMessage
from app.features.access_grants.tables import AccessGrantRow
from app.features.access_grants.wiring import EXPIRE_OVERDUE
from app.features.custody.consumers import custody_consumers
from app.features.custody.wiring import custody_jobs
from app.features.devices.consumers import device_consumers
from app.features.holds.consumers import hold_consumers
from app.features.identity.consumers import notice_consumer
from app.features.identity.events import ROLE_ENDED
from app.features.identity.queries import staff_hold
from app.features.parcels.consumers import parcel_consumers, recipient_consumers
from app.shared.consumers import Consumers, Lane
from app.shared.jobs import Job
from app.shared.tenancy import within
from app.shared.uow import Transactions, UnitOfWork
from devdb.custody import in_ms
from devdb.identity import Person, Service, done
from devdb.telling import NobodyIsTold, OpenedSignIn, opened_for
from device_sim.device import CodeResult, DeviceIdentity, DeviceKind, Pairing, SimulatedDevice
from device_sim.entropy import SeededEntropy
from device_sim.errors import LinkUnreachableError
from device_sim.messages import GrantBatch, GrantRecord
from device_sim.payloads import CUSTODY_PAYLOADS, HolderRef, TakenBy
from device_sim.requests import SyncRequest, request_message
from device_sim.signing import PublicKey, SigningKey
from device_sim.wire import BatchAck, EventBatch
from easylocker_rules import CodeEntry
from worker.delivery import LaneWorker

RECIPIENT_PHONE_ENDS_IN = "5678"
Result = tuple[str, str | None]


@dataclass
class Inbox:
    """The people who receive codes. Nobody else ever sees one."""

    messages: list[CodeMessage] = field(default_factory=list)
    locked: list[str] = field(default_factory=list)

    def send(self, message: CodeMessage, *, message_id: UUID) -> None:
        self.messages.append(message)

    def tell_locked(self, parcel_id: UUID, *, message_id: UUID) -> None:
        self.locked.append(str(parcel_id))

    def codes(self, parcel: str, purpose: str) -> list[str]:
        return [
            message.code.reveal()
            for message in self.messages
            if (str(message.parcel_id), message.purpose.value) == (parcel, purpose)
        ]


@dataclass(frozen=True)
class Holding:
    """Somebody whose phone is not played here."""

    holder: HolderRef


class Phone:
    """A paired device that really checks codes, with its own log and its own store of codes."""

    def __init__(self, road: "Road", device: SimulatedDevice, holder: HolderRef) -> None:
        self.road = road
        self.device = device
        self.holder = holder
        self.held_through = 0
        self.has_network = True
        self.results: list[Result] = []
        self.labels: dict[str, str] = {}
        self.person: Person | None = None

    @property
    def id(self) -> str:
        return self.device.device_id

    def ask(self, held_through: int | None = None, *, sign_as: str = "grants") -> Any:
        """One request for codes, as it was answered."""
        through = self.held_through if held_through is None else held_through
        body = json.dumps({"device_id": self.id, "held_through": through}).encode()
        signature = self.device.signing_key.sign(
            request_message(sign_as, body)  # type: ignore[arg-type]
        )
        headers = {"Content-Type": "application/json", "Device-Signature": signature}
        return self.road.service.client.post("/device-grants", content=body, headers=headers)

    def hand_on(self, colleague: "Phone", *parcels: str, sign_as: str = "hand-on") -> Any:
        person = colleague.person
        phone = person.phone if person else "0799000000"
        asked = {"device_id": self.id, "colleague_phone": phone, "parcel_ids": parcels}
        body = json.dumps(asked).encode()
        signature = self.device.signing_key.sign(
            request_message(sign_as, body)  # type: ignore[arg-type]
        )
        headers = {"Content-Type": "application/json", "Device-Signature": signature}
        return self.road.service.client.post("/device-hand-ons", content=body, headers=headers)

    def fetch(self) -> list[GrantRecord]:
        """Asks until nothing new comes, and says which codes it can check now."""
        while sent := self._received():
            for batch in sent:
                self.held_through = self.device.accept_grants(batch)
        return self.armed

    def _received(self) -> list[GrantBatch]:
        answer = done(self.ask())
        self.labels |= {item["parcel_id"]: item["tracking_number"] for item in answer["parcels"]}
        return [read_batch(batch) for batch in answer["batches"]]

    @property
    def armed(self) -> list[GrantRecord]:
        return list(self.device.vault.armed())

    def holds_code_for(self, parcel: str) -> bool:
        return any(grant.parcel_id == parcel for grant in self.armed)

    def enter(
        self,
        parcel: str,
        code: str,
        digits: str | None = RECIPIENT_PHONE_ENDS_IN,
        *,
        taken_by: TakenBy | None = None,
    ) -> CodeResult:
        """What someone types is checked here, without network."""
        [grant] = [grant for grant in self.armed if grant.parcel_id == parcel]
        entry = CodeEntry(code, digits if grant.purpose == "HANDOVER" else None)
        return self.device.use_code(grant.grant_id, entry, taken_by)

    def take(self, parcel: str, giver: HolderRef, kind: str = "TRANSFER", **more: Any) -> None:
        self._move(kind, parcel, giver, self.holder, **more)

    def give(self, parcel: str, taker: HolderRef, kind: str = "TRANSFER", **more: Any) -> None:
        self._move(kind, parcel, self.holder, taker, **more)

    def _move(
        self, kind: str, parcel: str, giver: HolderRef, taker: HolderRef, **more: Any
    ) -> None:
        fields = {"leg_id": None, "handover_id": str(uuid4()), **more}
        self.device.record(
            kind,
            CUSTODY_PAYLOADS[kind](parcel_id=parcel, from_holder=giver, to_holder=taker, **fields),
        )

    def sync(self) -> list[Result]:
        """Sends what the server does not have yet, and says what became of it."""
        self.results = []
        self.device.sync(self)
        return self.results

    def sync_all_again(self) -> list[Result]:
        """Its whole log from the start, as when every answer was lost."""
        events = tuple(self.device.log.events)
        beside = self.device.beside(events)
        batch = EventBatch(uuid4().hex, self.id, self.road.now_ms(), events, beside)
        self.results = []
        self.exchange(self.device.sign_batch(batch))
        return self.results

    def exchange(self, request: SyncRequest) -> BatchAck:
        if not self.has_network:
            raise LinkUnreachableError
        headers = {"Content-Type": "application/json", "Device-Signature": request.signature}
        client = self.road.service.client
        answer = done(client.post("/device-events", content=request.body, headers=headers))
        self.results += [(item["outcome"], item["reason"]) for item in answer["results"]]
        names = BatchAck.__dataclass_fields__
        return BatchAck(**{name: answer[name] for name in names})


def read_batch(wire: dict[str, Any]) -> GrantBatch:
    arm = tuple(GrantRecord.from_wire(item) for item in wire["arm"])
    return GrantBatch(**{**wire, "arm": arm, "revoke": tuple(wire["revoke"])})


class Road:
    """Phones, places and riders of one running application."""

    def __init__(self, service: Service, admin: Person, operations: Person) -> None:
        self.service = service
        self.admin = admin
        self.operations = operations
        self.inbox = Inbox()
        self.entropy = SeededEntropy("road")
        tools = service.app.state.access_grant_tools
        delivery = GrantDelivery(tools, opened_for(tools, self.inbox))

        def signed_in(uow: UnitOfWork) -> OpenedSignIn:
            return OpenedSignIn(uow, service.identity.codes, service.phone)

        self._consumers = Consumers(
            [
                *parcel_consumers(service.app.state.parcel_partners, lambda uow: NobodyIsTold()),
                *recipient_consumers(service.app.state.parcel_partners, lambda uow: NobodyIsTold()),
                *device_consumers(),
                *hold_consumers(),
                notice_consumer(signed_in),
                *custody_consumers(
                    service.app.state.custody_partners,
                    code_locked=CODE_LOCKED,
                    role_ended=ROLE_ENDED,
                    still_hold=staff_hold,
                ),
                *access_grant_consumers(lambda: delivery),
            ]
        )

    def now_ms(self) -> int:
        return in_ms(self.service.clock.now())

    def work(self) -> None:
        """The worker, until nothing waits."""
        sessions = self.service.kernel.transactions.sessions
        transactions = Transactions(sessions, self._consumers)
        lanes = [
            LaneWorker(transactions, self._consumers, self.service.clock, lane=lane)
            for lane in (Lane.DEFAULT, Lane.CODE, Lane.MESSAGE)
        ]
        while any([worker.deliver_next() for worker in lanes]):
            pass

    def run_job(self, name: str) -> int:
        jobs: list[Job] = [
            EXPIRE_OVERDUE,
            *custody_jobs(self.service.app.state.custody_partners),
        ]
        [job] = [job for job in jobs if job.name == name]
        return job.run(self.service.kernel.transactions, self.service.clock)

    def rider(self, name: str = "New Person") -> Phone:
        return self.rider_with_two_phones(1, name)[0]

    def rider_with_two_phones(self, count: int = 2, name: str = "New Person") -> list[Phone]:
        person = self.service.join(self.admin, "rider", name=name)
        user_id = person.session()["person"]["id"]
        holder = HolderRef(kind="RIDER", id=user_id)
        first = self._pair(person, "field_phone", holder)
        first.person = person
        further = [self._pair(person, "field_phone", holder) for _ in range(count - 1)]
        return [first, *map(self._approved, further)]

    def second_desk(self, location: str) -> Phone:
        return self._approved(self.desk(location))

    def _approved(self, phone: Phone) -> Phone:
        """A further phone of one owner waits until someone else approves it."""
        boss = self.service.join(self.admin, "operations")
        done(boss.send("POST", f"/devices/{phone.id}/approve", {"version": 1}))
        return phone

    def desk(self, location: str) -> Phone:
        return self._pair(self.operations, "desk", HolderRef(kind="LOCATION", id=location))

    def _pair(self, person: Person, kind: DeviceKind, holder: HolderRef) -> Phone:
        key = SigningKey.generate(self.entropy)
        at = holder.id if holder.kind == "LOCATION" else None
        body = json.dumps(
            {
                "key": {"alg": key.public.alg, "publicKey": key.public.hex},
                "claimedProtection": "TEE",
                "replaces": None,
                "kind": kind,
                "locationId": at,
            }
        ).encode()
        headers = {
            "Authorization": f"Bearer {person.token}",
            "Content-Type": "application/json",
            "Idempotency-Key": uuid4().hex,
            "Device-Signature": key.sign(request_message("pair", body)),
        }
        paired = done(self.service.client.post("/devices", content=body, headers=headers))
        platform = paired["platformKey"]
        identity = DeviceIdentity(
            paired["deviceId"],
            kind,
            rider_id=holder.id if holder.kind == "RIDER" else None,
            location_id=at,
        )
        device = SimulatedDevice(
            identity,
            Pairing(
                key,
                bytes.fromhex(paired["verifierKey"]),
                PublicKey(platform["alg"], bytes.fromhex(platform["publicKey"])),
            ),
            self,
            self.entropy.child(identity.device_id),
        )
        return Phone(self, device, holder)

    def deliver_through(self, consumers: Consumers) -> None:
        """Another set of them, such as one that also sends messages."""
        self._consumers = consumers

    def assign(self, parcel: str, rider: "Phone | Holding") -> None:
        body = {"version": self.parcel(parcel)["version"], "rider_id": rider.holder.id}
        done(self.operations.send("POST", f"/parcels/{parcel}/rider", body))
        self.work()

    def parcel(self, parcel: str) -> Any:
        return done(self.operations.get(f"/parcels/{parcel}"))

    def status(self, parcel: str) -> str:
        status: str = self.parcel(parcel)["status"]
        return status

    def code(self, parcel: str, purpose: str) -> str:
        """The newest code that somebody was sent."""
        self.work()
        return self.inbox.codes(parcel, purpose)[-1]

    def code_on_file(self, parcel: str, purpose: str) -> str:
        """What the server made and keeps sealed, also when nobody was sent it yet. A recipient
        can know it early only from a release that still sent it before the parcel arrived."""
        row = AccessGrantRow
        mine = and_(row.parcel_id == UUID(parcel), row.purpose == purpose)
        with self.service.kernel.transactions.sessions() as session:
            found = session.scalars(
                within(select(row), row, mine).order_by(row.generation.desc()).limit(1)
            ).one()
        sealed = found.code_ciphertext
        assert sealed is not None  # noqa: S101
        keys = self.service.app.state.access_grant_tools.keys
        return str(keys.open(found.id, sealed).code)

    def hold(self, phone: Phone, reason: str = "SAFETY", person: Person | None = None) -> Any:
        by = person or self.operations
        version = done(self.operations.get(f"/devices/{phone.id}"))["version"]
        body = {"version": version, "reason": reason, "note": "Seen riding without a helmet."}
        return by.send("POST", f"/devices/{phone.id}/suspend", body)

    def lift(self, phone: Phone, person: Person | None = None) -> Any:
        by = person or self.operations
        version = done(self.operations.get(f"/devices/{phone.id}"))["version"]
        return by.send("POST", f"/devices/{phone.id}/reactivate", {"version": version})

    def revoke(self, phone: Phone, reason: str = "REPORTED_LOST") -> None:
        version = done(self.operations.get(f"/devices/{phone.id}"))["version"]
        body = {"version": version, "reason": reason, "after_sequence": None}
        done(self.operations.send("POST", f"/devices/{phone.id}/revoke", body))

    def exceptions(self, support: Person, parcel: str) -> list[Any]:
        found: list[Any] = done(support.get(f"/custody-exceptions?parcel_id={parcel}"))["items"]
        return found


def another_code(code: str) -> str:
    """Six digits that are not the right ones."""
    return f"{(int(code) + 1) % 10**6:06d}"


def pay_to(phone: Phone, parcel_id: str, sign_as: str = "pay-to") -> Any:
    """The phone of whoever has the parcel asks where its buyer pays."""
    body = json.dumps({"device_id": phone.id, "parcel_id": parcel_id}).encode()
    signature = phone.device.signing_key.sign(request_message(sign_as, body))  # type: ignore[arg-type]
    headers = {"Content-Type": "application/json", "Device-Signature": signature}
    client = phone.road.service.client
    return client.post("/pay-on-delivery/pay-to", content=body, headers=headers)
