from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.callers import TEST_KEYS, Caller, settings_for, stub_sign_in
from devdb.limits import NoLimits
from devdb.partners import stand_ins
from devdb.standing import ALWAYS_FRESH, everybody_stays
from devdb.telling import NobodyIsTold, opened_for
from sqlalchemy import select, true

from app.features.access_grants.adapters import GrantKeys, PlatformSigner
from app.features.access_grants.commands.on_devices import ArmGrant
from app.features.access_grants.commands.redeeming import RedeemAnswer, RedeemCode
from app.features.access_grants.consumers import GrantDelivery, access_grant_consumers
from app.features.access_grants.domain.batch import HandOff
from app.features.access_grants.ports import CodeMessage
from app.features.access_grants.tables import AccessGrantRow
from app.features.access_grants.wiring import (
    AccessGrantTools,
    device_batches,
    expire_overdue,
    grants_for_custody,
    issuing,
    redeeming,
)
from app.features.identity.domain.roles import OrganisationKind, Role, access_of
from app.features.parcels.adapters import SqlParcels
from app.features.parcels.consumers import parcel_consumers
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.values import ConfirmedPhone
from app.main import create_app
from app.partners.own_parcels import is_own_parcel
from app.shared.consumers import Consumers, Message, Work
from app.shared.keys import KeyRing
from app.shared.outbox import OutboxRow
from app.shared.ports import Subject
from app.shared.request_context import Actor, RequestContext
from app.shared.scope import Scope
from app.shared.secret import Secret
from app.shared.tenancy import within
from easylocker_rules import Holder

SIGNING_SECRET = b"s" * 32


@dataclass
class Inbox:
    """Stands in for the people who receive codes."""

    messages: list[tuple[UUID, CodeMessage]] = field(default_factory=list)
    broken: bool = False
    locked: list[UUID] = field(default_factory=list)

    def send(self, message: CodeMessage, *, message_id: UUID) -> None:
        if self.broken:
            raise TimeoutError
        self.messages.append((message_id, message))

    def tell_locked(self, parcel_id: UUID, *, message_id: UUID) -> None:
        self.locked.append(parcel_id)

    @property
    def codes(self) -> list[str]:
        return [message.code.reveal() for _, message in self.messages]


class CountingCodes:
    """Different codes that are easy to read in a failure."""

    def __init__(self) -> None:
        self.made = 0

    def new_code(self) -> str:
        self.made += 1
        return f"73915{self.made % 10}" if self.made < 10 else f"8264{self.made:02d}"


@dataclass
class Devices:
    """The device registry: which devices are active, and the key each was given."""

    keys: dict[UUID, bytes] = field(default_factory=dict)

    def enrol(self) -> UUID:
        device_id = uuid4()
        self.keys[device_id] = device_id.bytes * 2
        return device_id

    def lock_active(self, device_id: UUID) -> bytes | None:
        return self.keys.get(device_id)


class Codes:
    """Drives the feature the way the application does, through its wiring."""

    def __init__(self, kernel: Any, clock: Any, inbox: Inbox, tools: AccessGrantTools) -> None:
        self.kernel, self.clock, self.inbox, self.tools = kernel, clock, inbox, tools
        self.delivered: set[UUID] = set()
        self.devices, self.signer = Devices(), PlatformSigner(SIGNING_SECRET)

    @contextmanager
    def begin(self) -> Iterator[Any]:
        context = RequestContext(Actor.system(), "request-1", self.clock)
        with self.kernel.transactions.begin(context) as uow:
            yield uow

    def follow(self, record: Any) -> None:
        with self.begin() as uow:
            issuing(uow, self.tools).follow(UUID(record.id))

    def issue(self, asked: Any) -> UUID:
        with self.begin() as uow:
            return issuing(uow, self.tools).issue(asked)

    def rows(self, record: Any = None) -> list[AccessGrantRow]:
        reach = AccessGrantRow.parcel_id == UUID(record.id) if record else true()
        statement = within(select(AccessGrantRow), AccessGrantRow, reach)
        with self.kernel.transactions.sessions() as session:
            return list(
                session.scalars(
                    statement.order_by(AccessGrantRow.created_at, AccessGrantRow.generation)
                )
            )

    def live(self, record: Any, purpose: str) -> AccessGrantRow:
        (row,) = [
            row for row in self.rows(record) if row.purpose == purpose and row.code_ciphertext
        ]
        return row

    def code_of(self, row: AccessGrantRow) -> str:
        assert row.code_ciphertext is not None
        return self.tools.keys.open(row.id, row.code_ciphertext).code

    def redeem(
        self, row: AccessGrantRow, code: str, handover_id: UUID | None = None, **options: Any
    ) -> RedeemAnswer:
        suffix = Secret(options.pop("suffix", "5678")) if row.purpose == "handover" else None
        command = RedeemCode(
            row.id,
            handover_id or uuid4(),
            Secret(code),
            options.pop("source_id", None) or uuid4(),
            suffix,
            **options,
        )
        with self.begin() as uow:
            return redeeming(uow, self.tools).redeem(command)

    def expire(self) -> int:
        return expire_overdue(self.kernel.transactions, self.clock)

    def arm(self, device_id: UUID, row: AccessGrantRow, record: Any, **options: Any) -> Any:
        hand_off = options.get("hand_off") or hand_off_for(row, record)
        with self.batches() as batches:
            return batches.make(device_id, [ArmGrant(row.id, hand_off)])

    @contextmanager
    def batches(self) -> Iterator[Any]:
        with self.begin() as uow:
            yield device_batches(uow, self.tools, self.devices, self.signer)

    def armed(self, row: AccessGrantRow, record: Any) -> tuple[UUID, HandOff]:
        """A device that has the grant and said so."""
        device_id, hand_off = self.devices.enrol(), hand_off_for(row, record)
        made = self.arm(device_id, row, record, hand_off=hand_off)
        with self.batches() as batches:
            batches.acknowledge(device_id, made.batch.batch.sequence)
        return device_id, hand_off

    @contextmanager
    def custody(self) -> Iterator[Any]:
        with self.begin() as uow:
            yield grants_for_custody(uow, self.tools)

    def deliver(self) -> None:
        """Runs what waits in the outbox for this feature, until nothing is left."""
        consumers = {
            consumer.name: consumer
            for consumer in access_grant_consumers(
                lambda: GrantDelivery(self.tools, opened_for(self.tools, self.inbox))
            )
        }
        while waiting := [row for row in self.outbox() if row.id not in self.delivered]:
            for row in waiting:
                if row.consumer in consumers:
                    consumers[row.consumer].handle(*self.received(row))
                self.delivered.add(row.id)

    def received(self, row: OutboxRow) -> tuple[Message, Work]:
        actor = Actor.system()
        subject = (
            Subject(row.subject_kind, row.subject_id)
            if row.subject_kind and row.subject_id
            else None
        )
        context = RequestContext(actor, "request-1", self.clock)
        deadline = self.clock.now() + timedelta(seconds=10)
        return (
            Message(row.id, row.topic, row.payload, subject, actor, "request-1", 1),
            Work(self.kernel.transactions, context, deadline),
        )

    def outbox(self) -> list[OutboxRow]:
        with self.kernel.transactions.sessions() as session:
            return list(session.scalars(select(OutboxRow).order_by(OutboxRow.position)))


HOLDERS = {
    "collect": ("SELLER", "RIDER"),
    "handover": ("RIDER", "RECIPIENT"),
    "deposit": ("RIDER", "COMPARTMENT"),
    "return": ("RIDER", "SELLER"),
    "transfer": ("RIDER", "RIDER"),
}


def hand_off_for(row: AccessGrantRow, record: Any) -> HandOff:
    giver, taker = HOLDERS[row.purpose]
    known = {
        "SELLER": record.seller_organisation_id,
        "RECIPIENT": record.id,
        "RIDER": str(row.bound_rider_id or uuid4()),
        "COMPARTMENT": str(uuid4()),
    }
    from_holder, to_holder = Holder(giver, known[giver]), Holder(taker, known[taker])
    compartment = UUID(to_holder.id) if taker == "COMPARTMENT" else None
    return HandOff(uuid4(), from_holder, to_holder, compartment)


@pytest.fixture
def inbox() -> Inbox:
    return Inbox()


@pytest.fixture
def tools() -> AccessGrantTools:
    keys = GrantKeys(KeyRing.parse(TEST_KEYS["grant_code_keys"]))
    return AccessGrantTools(keys, CountingCodes(), everybody_stays, is_own_parcel)


def signed_in_as_anyone(token: Secret | None) -> Actor:
    """Staff roles belong to the operator, the others here to a seller."""
    actor = stub_sign_in(token)
    role = Role(actor.role)
    kind = OrganisationKind.SELLER if "seller" in role.value else OrganisationKind.OPERATOR
    return replace(actor, access=access_of([role], kind), signed_in_at=ALWAYS_FRESH)


@pytest.fixture
def staff(client) -> Callable[[str], Caller]:
    def sign_in(role: str) -> Caller:
        person = Caller(client)
        person.role = role
        return person

    return sign_in


@pytest.fixture
def parcel(real, store, seller) -> Callable[..., Any]:
    """A stored parcel of `seller` in some state, for a recipient whose phone ends in 5678."""

    def make(status: str, **options: Any) -> Any:
        record = real(status, options.pop("seller_id", seller.organisation_id), **options)
        recipient = replace(record.recipient, phone=ConfirmedPhone("+254712345678"))
        return store(replace(record, recipient=recipient))

    return make


@pytest.fixture
def limiter() -> Any:
    return NoLimits()


@pytest.fixture
def api(database, clock, fakes, inbox, tools, limiter) -> Any:
    partners = stand_ins(fakes)
    app = create_app(
        settings_for(database),
        clock,
        consumers=Consumers(
            [
                *parcel_consumers(partners, lambda uow: NobodyIsTold()),
                *access_grant_consumers(lambda: GrantDelivery(tools, opened_for(tools, inbox))),
            ]
        ),
        partners=partners,
        authenticate=signed_in_as_anyone,
        still_hold=everybody_stays,
        rate_limiter=limiter,
    )
    return app


@pytest.fixture
def codes(client, api, clock, inbox, tools) -> Codes:
    api.state.access_grant_tools = tools
    return Codes(api.state.kernel, clock, inbox, tools)


@pytest.fixture
def moved(begin, codes) -> Callable[..., Any]:
    """Puts a stored parcel into another state, and tells the listeners."""

    def move(record: Any, **changes: Any) -> Any:
        with begin(record.seller_organisation_id) as uow:
            parcels = SqlParcels(uow.session, uow.context.now)
            stored = parcels.get_owned(Scope.all_organisations(), UUID(record.id))
            after = replace(stored.record, version=stored.record.version + 1, **changes)
            parcels.save(Parcel(after))
        codes.follow(record)
        return after

    return move


@pytest.fixture
def hand_offs() -> Callable[..., HandOff]:
    return hand_off_for
