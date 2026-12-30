from collections.abc import Mapping
from datetime import date, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from app.features.compliance.commands import AddPaper, EndPaper, PaperCommands, PaperStep
from app.features.compliance.domain.kinds import (
    CheckedHow,
    LicenceClass,
    PaperKind,
    SubjectKind,
    VehicleKind,
)
from app.features.compliance.domain.paper import Paper, PaperFacts, PaperStatus, Vehicle
from app.features.compliance.queries import PaperFilter, PaperState, shown_number
from app.features.compliance.wiring import (
    PaperPartners,
    paper_commands,
    paper_queries,
    record_reading,
)
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import CurrentKernel, Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, Writes, replays
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/compliance-papers", tags=["compliance"])
needs_router = APIRouter(prefix="/compliance-needs", tags=["compliance"])

READS = [requires(Permission.COMPLIANCE_READ)]
KEEPS = [requires(Permission.COMPLIANCE_MANAGE)]


def get_partners(request: Request) -> PaperPartners:
    partners: PaperPartners = request.app.state.paper_partners
    return partners


Partners = Annotated[PaperPartners, Depends(get_partners)]
Words = Annotated[str, Field(min_length=2, max_length=200)]
Why = Annotated[str, Field(min_length=5, max_length=500)]
Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]


class NewPaper(RequestModel):
    """What is written on the paper, as it is written there."""

    subject_kind: SubjectKind
    subject_id: UUID = Field(description="The location, the organisation, or the rider's user id.")
    kind: PaperKind
    number: Annotated[str, Field(min_length=2, max_length=80)] = Field(
        description="For `no_motor`, how it was seen that the rider walks or cycles."
    )
    issuer: Words
    holder_name: Words = Field(description="The name on the paper.")
    valid_from: date
    valid_to: date = Field(description="The last day it counts. Read it from the paper.")
    file_reference: Annotated[str, Field(min_length=2, max_length=200)] = Field(
        description="Where the copy is kept, such as a folder and a sheet. Never a link."
    )
    licence_classes: Annotated[list[LicenceClass], Field(max_length=len(LicenceClass))] = Field([])
    vehicle_kind: VehicleKind | None = None
    vehicle_registration: Annotated[str, Field(min_length=3, max_length=20)] | None = None
    covers_delivery: bool | None = Field(
        None, description="Whether the policy says that the vehicle carries goods for others."
    )

    def facts(self) -> PaperFacts:
        vehicle = None
        if self.vehicle_kind is not None and self.vehicle_registration is not None:
            vehicle = Vehicle(self.vehicle_kind, self.vehicle_registration)
        return PaperFacts(
            kind=self.kind,
            number=self.number,
            issuer=self.issuer,
            holder_name=self.holder_name,
            valid_from=self.valid_from,
            valid_to=self.valid_to,
            file_reference=self.file_reference,
            licence_classes=tuple(dict.fromkeys(self.licence_classes)),
            vehicle=vehicle,
            covers_delivery=self.covers_delivery,
        )


class Looked(RequestModel):
    version: Version
    how: CheckedHow


class Ended(RequestModel):
    version: Version
    reason: Why = Field(description="Kept here for good. Leave out numbers and personal details.")


class NewOwner(RequestModel):
    version: Version
    owner_id: UUID


class PaperItem(BaseModel):
    """`number` is cut to its end for a place and for a rider. `GET /compliance-papers/{id}` has
    it in full."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    subject_kind: SubjectKind
    subject_id: UUID
    kind: PaperKind
    number: str
    issuer: str
    valid_from: date
    valid_to: date
    status: PaperStatus
    owner_id: UUID = Field(description="Who sees to it that a new one comes in time.")
    added_by: UUID
    checked_by: UUID | None
    checked_at: datetime | None
    checked_how: CheckedHow | None
    last_confirmed_at: datetime | None
    created_at: datetime


class PaperView(PaperItem, ReadView):
    holder_name: str
    file_reference: str
    licence_classes: list[LicenceClass]
    vehicle_kind: VehicleKind | None
    vehicle_registration: str | None
    covers_delivery: bool | None
    ended_by: UUID | None
    ended_at: datetime | None
    end_reason: str | None


class PaperPage(ReadView):
    items: list[PaperItem]
    next_cursor: str | None


class NeededPaperItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: PaperKind
    stops: bool = Field(description="Without it nothing new begins, whoever agrees.")
    in_force: bool
    valid_to: date | None
    waiting: int = Field(description="How many wait to be checked.")


class NeedsView(ReadView):
    items: list[NeededPaperItem]
    stopped_by: list[str]


def paper_filter(
    subject_id: UUID | None = None,
    subject_kind: SubjectKind | None = None,
    kind: PaperKind | None = None,
    state: PaperState | None = None,
    owner_id: UUID | None = None,
) -> PaperFilter:
    return PaperFilter(subject_id, subject_kind, kind, state, owner_id)


def _item(row: Any) -> dict[str, Any]:
    names = [name for name in PaperItem.model_fields if name != "number"]
    return {**{name: getattr(row, name) for name in names}, "number": shown_number(row)}


@router.get("", response_model=PaperPage, dependencies=READS)
def list_papers(
    reads: SignedInReads, paging: Paging, wanted: Annotated[PaperFilter, Depends(paper_filter)]
) -> Any:
    """Newest first. `state=ending` lists what ends within `papers.tell_before_days` and has no
    successor, and `state=unconfirmed` the licences that nobody looked up for
    `papers.confirm_every_days`."""
    actor, now = reads.context.actor, reads.context.now()

    def found(session: Any) -> dict[str, Any]:
        page = paper_queries(session).page(actor, wanted, paging, now)
        return {"items": [_item(row) for row in page.items], "next_cursor": page.next_cursor}

    return reads.run(found, view=PaperPage)


@router.get("/{paper_id}", response_model=PaperView, dependencies=READS)
def read_paper(paper_id: UUID, reads: SignedInReads) -> Any:
    """With the whole number. That somebody read it is on record."""

    def found(uow: UnitOfWork) -> Any:
        row = paper_queries(uow.session).one(uow.context.actor, paper_id)
        record_reading(uow, row.id, Subject(f"paper_of_{row.subject_kind}", row.subject_id))
        return row

    return reads.run_recorded(found, view=PaperView)


@needs_router.get("/{subject_kind}/{subject_id}", response_model=NeedsView, dependencies=READS)
def read_needs(subject_kind: SubjectKind, subject_id: UUID, reads: SignedInReads) -> Any:
    """Every paper that should be on file for one place, carrier or rider. A rider who walks or
    cycles has `no_motor` instead of the two others. `stopped_by` says what keeps new parcels away
    today: papers by name, or `licence_for_this_vehicle` when the licence is for another class of
    vehicle than the insured one."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: paper_queries(session).needs(actor, subject_kind, subject_id, now),
        view=NeedsView,
    )


def _again(uow: UnitOfWork, kept: Mapping[str, Any]) -> Any:
    return paper_queries(uow.session).one(uow.context.actor, UUID(kept["id"]))


KEPT = Replay.rebuilt(lambda paper: {"id": str(paper.id)}, _again)
"""The number and the name on a paper are not kept with the answer."""


@router.post("", status_code=201, response_model=PaperView, dependencies=KEEPS)
@replays(KEPT)
def add_paper(sent: NewPaper, writes: SignedInWrites, partners: Partners) -> Any:
    """It counts for nothing until somebody else has checked it. Refused with `other_name` when it
    is in another name than the subject's."""
    command = AddPaper(sent.subject_kind, sent.subject_id, sent.facts())
    return writes.run(
        lambda uow: _stored(uow, paper_commands(uow, partners).add(command)),
        permit=lambda uow: paper_commands(uow, partners).permit(),
        view=PaperView,
        status_code=201,
    )


@router.post("/{paper_id}/check", response_model=PaperView, dependencies=KEEPS)
@replays(KEPT)
def check_paper(paper_id: UUID, sent: Looked, writes: SignedInWrites, partners: Partners) -> Any:
    """Never by whoever added it (`second_person_needed`). A courier licence is looked up with its
    issuer (`ask_the_issuer`). `number_used_elsewhere` when somebody else has a checked paper with
    this number."""
    step = PaperStep(paper_id, sent.version)
    return _step(paper_id, writes, partners, lambda it: it.check(step, sent.how))


@router.post("/{paper_id}/confirm", response_model=PaperView, dependencies=KEEPS)
@replays(KEPT)
def confirm_paper(paper_id: UUID, sent: Looked, writes: SignedInWrites, partners: Partners) -> Any:
    """Somebody looked it up again, and it is still in force."""
    step = PaperStep(paper_id, sent.version)
    return _step(paper_id, writes, partners, lambda it: it.confirm(step, sent.how))


@router.post("/{paper_id}/refuse", response_model=PaperView, dependencies=KEEPS)
@replays(KEPT)
def refuse_paper(paper_id: UUID, sent: Ended, writes: SignedInWrites, partners: Partners) -> Any:
    """One that waits. Whoever added it may take it back this way."""
    command = EndPaper(paper_id, sent.version, sent.reason)
    return _step(paper_id, writes, partners, lambda it: it.refuse(command))


@router.post("/{paper_id}/withdraw", response_model=PaperView, dependencies=KEEPS)
@replays(KEPT)
def withdraw_paper(paper_id: UUID, sent: Ended, writes: SignedInWrites, partners: Partners) -> Any:
    """One that counted, and is no longer in force. One person is enough, and it stops at once.
    What is on its way goes on."""
    command = EndPaper(paper_id, sent.version, sent.reason)
    return _step(paper_id, writes, partners, lambda it: it.withdraw(command))


@router.put("/{paper_id}/owner", response_model=PaperView, dependencies=KEEPS)
@replays(KEPT)
def give_paper_to(
    paper_id: UUID,
    sent: NewOwner,
    writes: SignedInWrites,
    partners: Partners,
    kernel: CurrentKernel,
) -> Any:
    step, still_hold = PaperStep(paper_id, sent.version), kernel.still_hold
    return writes.run(
        lambda uow: _stored(
            uow, paper_commands(uow, partners, still_hold).give_to(step, sent.owner_id)
        ),
        permit=lambda uow: paper_commands(uow, partners).permit(),
        view=PaperView,
        latest=_latest(writes, paper_id),
    )


def _step(paper_id: UUID, writes: Writes, partners: PaperPartners, change: Any) -> Any:
    def changed(uow: UnitOfWork) -> Any:
        commands: PaperCommands = paper_commands(uow, partners)
        return _stored(uow, change(commands))

    return writes.run(
        changed,
        permit=lambda uow: paper_commands(uow, partners).permit(),
        view=PaperView,
        latest=_latest(writes, paper_id),
    )


def _stored(uow: UnitOfWork, paper: Paper) -> Any:
    return paper_queries(uow.session).one(uow.context.actor, paper.id)


def _latest(writes: Writes, paper_id: UUID) -> Latest:
    actor = writes.context.actor
    return Latest(
        Subject("compliance_paper", paper_id),
        lambda session: paper_queries(session).one(actor, paper_id),
    )


ROUTERS = (router, needs_router)
