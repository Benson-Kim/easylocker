"""The real API seen from devices, with a world that is written straight into the database: people,
places, paired devices and parcels in any state. It speaks the simulator's recorded lines."""

import json
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from itertools import count
from typing import Any, TypeVar
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from httpx2 import Response

from app.features.approvals.tables import ApprovalRow
from app.features.custody.commands.support import CloseGap, SupportCommands
from app.features.custody.consumers import custody_consumers
from app.features.custody.fakes import FakeCustodyPartners
from app.features.custody.wiring import custody_jobs, support_commands
from app.features.devices.adapters import SqlDevices
from app.features.devices.domain import (
    Device,
    DeviceKey,
    DeviceKind,
    DeviceStatus,
    KeyProtection,
    Owner,
    Purpose,
    Revocation,
    RevocationReason,
    request_message,
)
from app.features.identity.domain.roles import RULES, OrganisationKind, Role, access_of
from app.features.identity.tables import MemberRow, OrganisationRow, UserRow
from app.features.locations.tables import LocationRow
from app.features.parcels.adapters import SqlParcels
from app.features.parcels.domain.legs import Route
from app.features.parcels.domain.money import Money
from app.features.parcels.domain.parcel import Booking, Parcel
from app.features.parcels.domain.quote import ChosenOption, LegPlan, PriceLine, RuleVersion
from app.features.parcels.domain.record import Acceptance, DeliveryRecord, Dispute
from app.features.parcels.domain.refused_goods import CURRENT_LIST, RefusedGoodsAnswer
from app.features.parcels.domain.values import (
    ConfirmedPhone,
    DeclaredContents,
    Destination,
    Place,
    RecipientSnapshot,
    TrackingNumber,
    parcel_size,
)
from app.main import create_app
from app.shared.access import Access, Permission
from app.shared.consumers import Consumers
from app.shared.http.kernel import Kernel
from app.shared.jobs import job_context
from app.shared.request_context import Actor, RequestContext
from app.shared.scope import Scope
from app.shared.secret import Secret
from app.shared.uow import Transactions, UnitOfWork
from devdb.callers import Caller, settings_for, stub_sign_in
from devdb.clock import FrozenClock
from devdb.fixtures import Database
from devdb.partners import custody_stand_ins
from easylocker_rules import Grant, Holder, PublicKey
from easylocker_rules.custody import ParcelState
from worker.delivery import LaneWorker

T = TypeVar("T")
Sign = Callable[[bytes], str]

OPERATOR = UUID("0b5e7a10-0000-4000-8000-000000000001")
CARRIER = UUID("0b5e7a10-0000-4000-8000-000000000002")
STAFF = UUID("0b5e7a10-0000-4000-8000-000000000003")
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def moment(at_ms: int) -> datetime:
    return EPOCH + timedelta(milliseconds=at_ms)


def in_ms(at: datetime) -> int:
    return (at - EPOCH) // timedelta(milliseconds=1)


@dataclass
class DeviceWorld:
    """Records are added once. Asking again for a known id changes nothing."""

    client: TestClient
    clock: FrozenClock
    partners: FakeCustodyPartners
    signers: dict[str, Sign] = field(default_factory=dict)
    known: set[UUID] = field(default_factory=set)
    has_operator: bool = False
    """The application has an operator of its own already, and there can be only one."""
    _numbers: Any = field(default_factory=lambda: count(1))

    def __post_init__(self) -> None:
        self.organisation(CARRIER, "carrier")
        if not self.has_operator:
            self.organisation(OPERATOR, "operator")
        self.person(STAFF, member_of=None if self.has_operator else OPERATOR)

    @property
    def kernel(self) -> Kernel:
        kernel: Kernel = self.client.app.state.kernel  # type: ignore[attr-defined]
        return kernel

    def run(self, work: Callable[[UnitOfWork], T]) -> T:
        with self.kernel.transactions.begin(job_context(self.clock)) as uow:
            return work(uow)

    def at(self, at_ms: int) -> None:
        self.clock.advance(moment(at_ms) - self.clock.now())

    def run_job(self, name: str) -> int:
        custody = custody_stand_ins(self.partners)
        job = next(job for job in custody_jobs(custody) if job.name == f"custody.{name}")
        return job.run(self.kernel.transactions, self.clock)

    def as_support(self, work: Callable[[SupportCommands], T], person: UUID | None = None) -> T:
        """What a route does for someone who may do everything."""
        person = person or self.person(member_of=OPERATOR)
        access = Access(everywhere=frozenset(Permission))
        actor = Actor.person(person, OPERATOR, access=access)
        context = RequestContext(actor, uuid4().hex, self.clock)
        custody = custody_stand_ins(self.partners)
        with self.kernel.transactions.begin(context) as uow:
            return work(support_commands(uow, custody))

    def caller(
        self, role: str, organisation: UUID = OPERATOR, person: UUID | None = None
    ) -> Caller:
        """Someone signed in with a role, who calls the routes."""
        caller = Caller(self.client, str(organisation))
        caller.user_id, caller.role = str(person or self.person()), role
        return caller

    def deliver(self) -> int:
        """Runs the worker until nothing waits."""
        partners = custody_stand_ins(self.partners)
        consumers = Consumers(custody_consumers(partners))
        transactions = Transactions(self.kernel.transactions.sessions, consumers)
        worker, delivered = LaneWorker(transactions, consumers, self.clock), 0
        while worker.deliver_next():
            delivered += 1
        return delivered

    def close_gap(self, device_id: str, first: int, last: int, reason: str = "It is gone") -> None:
        self.as_support(lambda it: it.close_gap(CloseGap(UUID(device_id), first, last, reason)))
        self.run_job("judge_waiting")

    def organisation(self, organisation_id: UUID, kind: str) -> UUID:
        self._add(
            organisation_id,
            lambda dates: OrganisationRow(
                id=organisation_id,
                kind=kind,
                code=organisation_id.hex,
                legal_type="business",
                name="Test Organisation",
                country="KE",
                phone="+254712000999",
                status="active",
                kyc_level=0,
                limits={},
                **dates,
            ),
        )
        return organisation_id

    def person(
        self,
        person_id: UUID | None = None,
        member_of: UUID | None = None,
        role: str = "operations",
        kind: str = "operator",
    ) -> UUID:
        person_id = person_id or uuid4()
        self._add(
            person_id,
            lambda dates: UserRow(
                id=person_id,
                email=f"{person_id.hex}@example.test",
                full_name="Test Person",
                status="active",
                failed_logins=0,
                **dates,
            ),
        )
        if member_of:
            member_id = uuid4()
            role_id = self.rows("SELECT id FROM role WHERE key = %s", role)[0]["id"]
            self._add(
                member_id,
                lambda dates: MemberRow(
                    id=member_id,
                    user_id=person_id,
                    organisation_id=member_of,
                    organisation_kind=kind,
                    role_id=role_id,
                    status="active",
                    **dates,
                ),
            )
        return person_id

    def approved(
        self,
        parcel_id: str,
        people: tuple[UUID, UUID] | None = None,
        approval_id: UUID | None = None,
    ) -> str:
        """What two people agreed to in their own sessions: that the platform takes this parcel."""
        first, second = people or [self.person(member_of=OPERATOR) for _ in range(2)]
        now, approval_id = self.clock.now(), approval_id or uuid4()
        self._add(
            approval_id,
            lambda dates: ApprovalRow(
                id=approval_id,
                kind="take_custody",
                subject_id=UUID(parcel_id),
                reason="Nobody collected it",
                requested_by=first,
                status="approved",
                expires_at=now + timedelta(hours=72),
                decided_by=second,
                decided_at=now,
                **dates,
            ),
        )
        return str(approval_id)

    def location(self, location_id: UUID | None = None, organisation: UUID = CARRIER) -> UUID:
        location_id = location_id or uuid4()
        self._add(
            location_id,
            lambda dates: LocationRow(
                id=location_id,
                organisation_id=organisation,
                kind="hub",
                code=location_id.hex,
                name="Hub",
                address="Tom Mboya Street",
                area="Nairobi CBD",
                area_key="nairobi cbd",
                latitude=-1.28,
                longitude=36.81,
                timezone="Africa/Nairobi",
                status="active",
                capabilities={},
                max_length_mm=600,
                max_width_mm=400,
                max_height_mm=400,
                max_weight_g=20_000,
                schedule_version=0,
                **dates,
            ),
        )
        return location_id

    def _add(self, record_id: UUID, make: Callable[[dict[str, Any]], Any]) -> None:
        if record_id in self.known:
            return
        now = self.clock.now()
        with self.kernel.transactions.sessions.begin() as session:
            session.add(make({"version": 1, "created_at": now, "updated_at": now}))
        self.known.add(record_id)

    def device(
        self,
        device_id: UUID,
        kind: DeviceKind,
        key: PublicKey,
        sign: Sign,
        *,
        rider: UUID | None = None,
        location: UUID | None = None,
        status: DeviceStatus = DeviceStatus.ACTIVE,
        organisation: UUID = CARRIER,
    ) -> UUID:
        if rider:
            self.person(rider)
        else:
            location = self.location(location, organisation)
        now = self.clock.now()
        device = replace(
            Device.register(
                kind,
                Owner(organisation, rider, location),
                DeviceKey(key, KeyProtection.TEE),
                STAFF,
                now,
            ),
            id=device_id,
            status=status,
        )
        self.run(lambda uow: SqlDevices(uow.session).add(device, b"sealed"))
        self.signers[str(device_id)] = sign
        return device_id

    def set_status(self, device_id: UUID, status: str, after: int | None = None) -> None:
        """What support does, without its rules."""

        def change(uow: UnitOfWork) -> None:
            devices = SqlDevices(uow.session)
            device = devices.lock(Scope.all_organisations(), [device_id])[device_id]
            before = device.version
            device.status = DeviceStatus(status.lower())
            if device.status is DeviceStatus.REVOKED:
                point = device.log.last_sequence if after is None else after
                device.revocation = Revocation(
                    self.clock.now(), RevocationReason.REPORTED_LOST, point, STAFF
                )
            device.version += 1
            devices.save(device, before)

        self.run(change)

    def parcel(
        self,
        state: ParcelState,
        holder: Holder,
        *,
        parcel_id: UUID | None = None,
        seller: UUID | None = None,
        destination: Destination | None = None,
        legs: Mapping[str, str] | None = None,
        assigned_to: UUID | None = None,
        acceptance: Acceptance | None = None,
    ) -> str:
        parcel_id = parcel_id or uuid4()
        if holder.kind == "SELLER":
            seller = UUID(holder.id)
        seller = self.organisation(seller or uuid4(), "seller")
        end = destination or Destination("POINT", location_id=str(uuid4()))
        if end.location_id:
            self.location(UUID(end.location_id))
        now = self.clock.now()
        plans = [_leg(leg_id, kind, str(seller), end) for leg_id, kind in (legs or {}).items()]
        digits = iter(int(d) for d in f"{next(self._numbers):0>4}" * 8)
        option = ChosenOption(
            quote_id=str(uuid4()),
            service="NEXT_DAY",
            destination=end,
            size_limit=parcel_size(600, 400, 400, 20_000),
            expires_at=now + timedelta(hours=1),
            total=_money(200),
            platform_fee=_money(0),
            price_lines=(
                PriceLine("carriage", _money(200), str(CARRIER), RuleVersion(str(uuid4()), 1)),
            ),
            legs=(_leg(str(uuid4()), "FINAL", str(seller), end),),
        )
        booked = Parcel.book(
            Booking(
                parcel_id=str(parcel_id),
                tracking_number=TrackingNumber.generate(lambda _: next(digits)),
                seller_organisation_id=str(seller),
                booked_via="PORTAL",
                recipient=RecipientSnapshot(
                    "Achieng", ConfirmedPhone.from_entries("0712345678", "+254712345678", "KE")
                ),
                size=parcel_size(300, 200, 100, 1500),
                contents=DeclaredContents.declare(
                    "shoes",
                    _money(3000),
                    accepts_prohibited_items_rule=True,
                    refused_goods=RefusedGoodsAnswer.of(CURRENT_LIST, []),
                    now=now,
                ),
                option=option,
                expected_on_delivery=_money(0),
                acceptance=acceptance or Acceptance(),
            ),
            now,
        )
        waits = state in ("AT_POINT", "IN_LOCKER")
        record = replace(
            booked.record,
            status=state,
            holder=holder,
            route=Route.planned(plans),
            pickup_deadline=now + timedelta(days=30) if waits else None,
            in_custody_since=now if state == "IN_CUSTODY" else None,
            delivery=DeliveryRecord(str(STAFF), holder, now, "AT_POINT")
            if state == "DELIVERED"
            else None,
            dispute=Dispute("DAMAGED", str(uuid4()), now, "AT_POINT")
            if state == "DISPUTED"
            else None,
        )
        self.run(lambda uow: SqlParcels(uow.session, lambda: now).add(Parcel(record)))
        return str(parcel_id)

    def post(self, device_id: str, batch: Any, *, sign: Sign | None = None) -> Response:
        body = batch if isinstance(batch, bytes) else json.dumps(batch).encode()
        signed = (sign or self.signers[device_id])(request_message(Purpose.SYNC, body))
        headers = {"Content-Type": "application/json", "Device-Signature": signed}
        return self.client.post("/device-events", content=body, headers=headers)

    def rows(self, statement: str, *values: Any) -> list[dict[str, Any]]:
        with self.kernel.engine.connect() as connection:
            found = connection.exec_driver_sql(statement, values or None)
            return [dict(row) for row in found.mappings()]

    def holder_of(self, parcel_id: str) -> tuple[str, str, str]:
        row = self.rows(
            "SELECT status, holder_kind, holder_id FROM parcel WHERE id = %s", UUID(parcel_id)
        )[0]
        return row["status"].upper(), row["holder_kind"].upper(), str(row["holder_id"])


def signed_in_with_a_role(token: Secret | None) -> Actor:
    """Believes the caller, and gives what the registry gives their role in their organisation."""
    actor = stub_sign_in(token)
    kind = OrganisationKind.OPERATOR if actor.organisation_id == OPERATOR else None
    role = Role(actor.role)
    kind = kind or next(iter(RULES[role].placements - {OrganisationKind.OPERATOR}))
    return replace(actor, access=access_of([role], kind))


def custody_world(
    database: Database, clock: FrozenClock, *, as_deployed: bool = False
) -> Iterator[DeviceWorld]:
    """`as_deployed` has the partners of a production server, without a single fake."""
    fakes = FakeCustodyPartners()
    app = create_app(
        settings_for(database, environment="production" if as_deployed else "test"),
        clock,
        custody=None if as_deployed else custody_stand_ins(fakes),
        authenticate=signed_in_with_a_role,
    )
    with TestClient(app) as client:
        yield DeviceWorld(client, clock, fakes)


def _money(amount: int) -> Money:
    return Money(Decimal(amount), "KES")


def _leg(leg_id: str, kind: str, seller: str, end: Destination) -> LegPlan:
    home, away = Place("SELLER", seller), end.place
    start, finish = (away, home) if kind == "RETURN" else (home, away)
    return LegPlan(leg_id, kind, start, finish, _money(100), str(CARRIER))  # type: ignore[arg-type]


def grant_from(line: Mapping[str, Any]) -> Grant:
    names = ("parcel_id", "leg_id", "purpose", "not_before_ms", "expires_at_ms", "offline_cap_ms")
    return Grant(id=line["grant_id"], **{name: line[name] for name in names})
