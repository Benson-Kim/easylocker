from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.features.counter.domain import CounterReport, Said, Shelf
from app.features.counter.policy import CounterPolicy
from app.features.counter.ports import Cases, ParcelsAtShops, Reports, Shelves, Shops
from app.shared.errors import NotFound, Unauthenticated
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.reference import reference_for
from app.shared.request_context import RequestContext


@dataclass(frozen=True)
class PutOnShelf:
    location_id: UUID
    parcel_id: UUID
    shelf: str | None


@dataclass(frozen=True)
class SaySomething:
    location_id: UUID
    parcel_id: UUID
    what: Said
    words: str | None = field(repr=False)


@dataclass(frozen=True)
class SayFound:
    location_id: UUID
    parcel_id: UUID


@dataclass(frozen=True)
class CounterTools:
    shops: Shops
    parcels: ParcelsAtShops
    shelves: Shelves
    reports: Reports
    cases: Cases
    audit: AuditTrail


class CounterCommands:
    """What the people of a shop do with the parcels on their shelves. None of it moves one."""

    def __init__(self, context: RequestContext, tools: CounterTools, policy: CounterPolicy) -> None:
        self._context = context
        self._tools = tools
        self._policy = policy

    def permit(self, location_id: UUID) -> None:
        """A place of somebody else is reported as missing, and so is a parcel that is not here."""
        if not self._tools.shops.is_within(self._policy.serve(self._context.actor), location_id):
            raise NotFound("There is no such place.")

    def shelve(self, command: PutOnShelf) -> None:
        self.permit(command.location_id)
        stay_id = self._stay(command.location_id, command.parcel_id)
        if command.shelf is None:
            self._tools.shelves.clear(command.parcel_id)
            return
        self._tools.shelves.put(
            Shelf(
                command.parcel_id,
                command.location_id,
                stay_id,
                command.shelf,
                self._person(),
                self._context.now(),
            )
        )

    def say(self, command: SaySomething) -> CounterReport:
        """Only a parcel that is here can be missing. Something can be wrong with one that has
        left as well: the buyer opens it outside and comes back."""
        self.permit(command.location_id)
        if command.what is Said.NOT_FOUND:
            self._stay(command.location_id, command.parcel_id)
        elif not self._tools.parcels.was_at(command.location_id, command.parcel_id):
            raise _not_here()
        case_id = self._tools.cases.give_to_staff(command.parcel_id, command.what)
        report = CounterReport(
            id=uuid4(),
            number=reference_for(str(case_id)),
            exception_id=case_id,
            parcel_id=command.parcel_id,
            location_id=command.location_id,
            what=command.what,
            words=command.words,
            said_by=self._person(),
            created_at=self._context.now(),
        )
        self._tools.reports.add(report)
        self._record("counter.reported", command.parcel_id, command.location_id, command.what)
        return report

    def found(self, command: SayFound) -> None:
        self.permit(command.location_id)
        self._stay(command.location_id, command.parcel_id)
        self._tools.cases.end_search(command.parcel_id)
        self._tools.parcels.leave_time_to_collect(command.parcel_id)
        self._record("counter.found", command.parcel_id, command.location_id, None)

    def _stay(self, location_id: UUID, parcel_id: UUID) -> UUID:
        stay_id = self._tools.parcels.stay_of(location_id, parcel_id)
        if stay_id is None:
            raise _not_here()
        return stay_id

    def _person(self) -> UUID:
        if self._context.actor.id is None:
            raise Unauthenticated
        return self._context.actor.id

    def _record(self, action: str, parcel_id: UUID, location_id: UUID, what: Said | None) -> None:
        facts = {"location_id": str(location_id), "what": what.value if what else None}
        self._tools.audit.record(AuditRecord(action, Subject("parcel", parcel_id), facts))


def _not_here() -> NotFound:
    return NotFound("This parcel is not at this place.")
