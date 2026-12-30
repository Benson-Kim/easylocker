import json
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError

from app.features.custody.commands.correcting import ApplyCorrection, WriteCorrection
from app.features.custody.commands.support import CloseGap, ResolveException, SupportCommands
from app.features.custody.domain.exception import ExceptionKind, ExceptionStatus, Ruling
from app.features.custody.domain.log import Ambiguous, Entry, to_ms
from app.features.custody.domain.note import NoteKind
from app.features.custody.domain.objection import Answer
from app.features.custody.domain.our_word import Said
from app.features.custody.domain.outcome import AppliedState, ServerFlag
from app.features.custody.queries import ExceptionFilter, ExceptionOrder
from app.features.custody.wiring import (
    CustodyPartners,
    correcting,
    exception_queries,
    handing_over,
    objecting,
    put_down_to_me,
    support_commands,
    sync,
    whom_to_call,
)
from app.features.devices.commands import Purpose
from app.features.devices.queries import DeviceSignatures
from app.shared.access import Permission
from app.shared.errors import Unauthenticated, ValidationFailed
from app.shared.http.access import for_anyone_signed_in, requires, signed_by_a_device
from app.shared.http.dependencies import CurrentKernel, Paging, RawBody, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import (
    EventIntake,
    Latest,
    SignedInWrites,
    Writes,
    event_intake_from,
)
from app.shared.ports import Subject
from app.shared.request_context import Actor
from app.shared.uow import UnitOfWork
from easylocker_rules import Holder
from easylocker_rules.custody import HolderKind

router = APIRouter(tags=["custody"])

MOST_EVENTS = 100
Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Number = Annotated[int, Field(ge=1, le=2**53 - 1, strict=True)]
Reason = Annotated[str, Field(min_length=3, max_length=1000, pattern=r"\S")]


def get_partners(request: Request) -> CustodyPartners:
    partners: CustodyPartners = request.app.state.custody_partners
    return partners


Partners = Annotated[CustodyPartners, Depends(get_partners)]


class Envelope(BaseModel):
    """The batch around the events. An entry that is not an event is still kept, so what an event
    must look like is not checked here."""

    model_config = ConfigDict(strict=True)

    batch_id: Annotated[str, Field(min_length=1, max_length=200, pattern=r"^[\x20-\x7e]+$")]
    device_id: Annotated[str, Field(pattern=r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")]
    sent_at_ms: Annotated[int, Field(ge=0, le=2**53 - 1)]
    events: Annotated[
        list[Any],
        Field(
            max_length=MOST_EVENTS,
            description="Signed device events, as packages/rules/vectors/signed_event fixes them.",
        ),
    ]


@dataclass(frozen=True)
class Batch:
    envelope: Envelope
    entries: list[Entry]


def _read_whole(digits: str) -> int | float:
    return int(digits) if len(digits) <= 20 else float("inf")


def _fields(pairs: list[tuple[str, Any]]) -> Any:
    fields = dict(pairs)
    return fields if len(fields) == len(pairs) else Ambiguous(pairs)


def _read_body(body: bytes) -> Any:
    """Keeps what no event may hold, such as a repeated name, so that one bad entry is stored and
    does not stop the others."""
    try:
        return json.loads(body, object_pairs_hook=_fields, parse_int=_read_whole)
    except (ValueError, RecursionError):
        return None


def sending_device(
    kernel: CurrentKernel,
    body: RawBody,
    device_signature: Annotated[
        str | None,
        Header(
            description="Over 'easylocker/device-request/v1', a new line, 'sync', a new line and "
            "the body as it is sent, with the device's key, in lower-case hexadecimal."
        ),
    ] = None,
) -> Actor:
    """An unknown device and a wrong signature get the same answer."""
    sent = _read_body(body) if device_signature else None
    try:
        device_id = UUID(sent["device_id"]) if isinstance(sent, dict) else None
    except (KeyError, ValueError, AttributeError, TypeError):
        device_id = None
    if device_id is None or device_signature is None:
        raise Unauthenticated("This request is not signed by a known device.")
    signature = device_signature
    actor = kernel.read(
        lambda db: DeviceSignatures(db).sender(device_id, Purpose.SYNC, body, signature)
    )
    if actor is None:
        raise Unauthenticated("This request is not signed by a known device.")
    return actor


def received_batch(body: RawBody, sender: Annotated[Actor, Depends(sending_device)]) -> Batch:
    try:
        envelope = Envelope.model_validate(_read_body(body))
    except ValidationError:
        raise ValidationFailed(
            f"A batch has an id, a device, a time and at most {MOST_EVENTS} events.",
            code="bad_batch",
        ) from None
    return Batch(envelope, [Entry.of(entry) for entry in envelope.events])


class SentEventResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sequence: int | None = Field(validation_alias="number")
    outcome: str
    reason: str | None = Field(validation_alias="refused")


class BatchAnswer(ReadView):
    batch_id: str
    device_id: UUID
    acknowledged_through: int = Field(
        description="Every number up to it is held. Only these may be deleted from the device."
    )
    conflict_at: int | None = Field(
        description="The lowest number at which the server holds a different event. The device "
        "stops and keeps its log. Null when there is none."
    )
    device_status: str
    server_time_ms: int
    results: list[SentEventResult]


@router.post(
    "/device-events",
    response_model=BatchAnswer,
    dependencies=[signed_by_a_device()],
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": Envelope.model_json_schema()}},
        }
    },
)
def receive_device_events(
    intake: Annotated[EventIntake, Depends(event_intake_from(sending_device))],
    batch: Annotated[Batch, Depends(received_batch)],
    partners: Partners,
) -> Any:
    """Takes a batch from a device's log. Sending it again changes nothing. A batch without events
    says that the device is alive. When the service is busy it answers 503 for the whole batch,
    and the device sends it again."""
    device_id = UUID(batch.envelope.device_id)
    answer = sync(intake.apply, partners, device_id, batch.entries)
    return intake.answer(
        {
            "batch_id": batch.envelope.batch_id,
            "device_id": device_id,
            "acknowledged_through": answer.acknowledged_through,
            "conflict_at": answer.conflict_at,
            "device_status": answer.device_status,
            "server_time_ms": to_ms(intake.context.now()),
            "results": answer.results,
        },
        view=BatchAnswer,
    )


class GapClosed(ReadView):
    device_id: UUID
    first_missing: int
    last_missing: int


class CloseGapRequest(RequestModel):
    first_missing: Number
    last_missing: Number
    reason: Reason


@router.post(
    "/devices/{device_id}/close-gap",
    response_model=GapClosed,
    dependencies=[requires(Permission.DEVICE_EVENTS_REVIEW)],
)
def close_gap(
    device_id: UUID, sent: CloseGapRequest, writes: SignedInWrites, partners: Partners
) -> Any:
    """Gives up on numbers that will never come, so the events behind them are judged. It cannot
    be undone: a missing event that arrives later is only kept for review."""

    def close(uow: UnitOfWork) -> dict[str, Any]:
        support_commands(uow, partners).close_gap(
            CloseGap(device_id, sent.first_missing, sent.last_missing, sent.reason)
        )
        return {
            "device_id": device_id,
            "first_missing": sent.first_missing,
            "last_missing": sent.last_missing,
        }

    return writes.run(
        close,
        permit=lambda uow: support_commands(uow, partners).permit_closing_gaps(),
        view=GapClosed,
    )


class ExceptionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    kind: ExceptionKind
    status: ExceptionStatus
    parcel_id: UUID | None
    device_id: UUID | None
    first_missing: int | None
    last_missing: int | None
    detail: str | None = Field(description="The rule that refused the event.")
    reviewer_id: UUID | None
    reviewer_name: str | None = Field(description="Who is on it.")
    ruling: Ruling | None
    resolution: str | None
    resolved_by: UUID | None
    resolved_by_name: str | None
    resolved_at: datetime | None
    due_at: datetime | None = Field(description="By when somebody has to decide.")
    person_id: UUID | None = Field(
        description="Whom it is about: hear them, fetch what they have, or find them. What they"
        " have by the record is in `GET /parcels?held_by_rider=`."
    )
    answer: Answer | None = Field(description="What whoever objected was told.")
    created_at: datetime


class ReportedEventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    device_id: UUID
    sequence: int | None
    kind: str | None
    state: AppliedState
    reason: str | None
    flags: list[ServerFlag]
    occurred_at: datetime | None = Field(description="The device's clock, which may be wrong.")
    received_at: datetime
    facts: dict[str, Any] | None


class NamedHolderView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: str
    id: UUID
    name: str | None = Field(description="Null for a recipient and for a rider.")
    area: str | None


class NoteView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: NoteKind
    text: str
    by_name: str | None
    to_name: str | None
    created_at: datetime


class ExceptionView(ExceptionItem, ReadView):
    events: list[ReportedEventView]
    holders: list[NamedHolderView] = Field(
        description="Everyone the events name as giver or taker, once each, to show by name."
    )
    notes: list[NoteView] = Field(description="What one person left for the next, oldest first.")


class ExceptionPageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[ExceptionItem]
    next_cursor: str | None


class TaskCountView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: ExceptionStatus
    kind: ExceptionKind
    count: int
    overdue: int = Field(description="Their last moment has passed.")
    mine: int
    nobody_on_it: int
    oldest_at: datetime
    next_due_at: datetime | None


class TaskCountsView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[TaskCountView] = Field(
        description="A line for each kind in each status that is not over. None is left out."
    )


class ColleagueView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    tasks: int = Field(description="How many they are on now.")


class ColleaguesView(ReadView):
    items: list[ColleagueView]


READS = [requires(Permission.CUSTODY_EXCEPTIONS_READ)]
RESOLVES = [requires(Permission.CUSTODY_EXCEPTIONS_RESOLVE)]


@router.get("/custody-exceptions", response_model=ExceptionPageView, dependencies=READS)
def list_exceptions(
    reads: SignedInReads,
    partners: Partners,
    paging: Paging,
    status: ExceptionStatus | None = None,
    kind: ExceptionKind | None = None,
    device_id: UUID | None = None,
    parcel_id: UUID | None = None,
    reviewer_id: UUID | None = None,
    nobody_on_it: bool = False,
    sort: ExceptionOrder = ExceptionOrder.NEWEST,
) -> Any:
    """`sort=oldest` starts with what waits longest, and `sort=due` with what has to be decided
    first. There a task without a last moment stands as if it had a day. A `next_cursor`
    belongs to the order it was given in."""
    actor, now = reads.context.actor, reads.context.now()
    wanted = ExceptionFilter(status, kind, device_id, parcel_id, sort, reviewer_id, nobody_on_it)
    return reads.run(
        lambda db: exception_queries(db, partners, now, reads.names_of).page(actor, wanted, paging),
        view=ExceptionPageView,
    )


@router.get("/custody-exceptions/counts", response_model=TaskCountsView, dependencies=READS)
def count_exceptions(reads: SignedInReads, partners: Partners) -> Any:
    """For the start of a day, however many there are."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: {"items": exception_queries(db, partners, now).counts(actor, now)},
        view=TaskCountsView,
    )


@router.get("/custody-exceptions/people", response_model=ColleaguesView, dependencies=READS)
def list_who_can_take_a_task(reads: SignedInReads, partners: Partners) -> Any:
    actor, now = reads.context.actor, reads.context.now()

    def load(db: Any) -> dict[str, Any]:
        who_decide = partners.colleagues(db).who_decide()
        return {"items": exception_queries(db, partners, now).colleagues(actor, who_decide)}

    return reads.run(load, view=ColleaguesView)


@router.get("/custody-exceptions/{exception_id}", response_model=ExceptionView, dependencies=READS)
def read_exception(exception_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: exception_queries(db, partners, now, reads.names_of).one(actor, exception_id),
        view=ExceptionView,
    )


class ExceptionStep(RequestModel):
    version: Version


class PutDown(ExceptionStep):
    note: Reason = Field(description="What was done, and what comes next. No numbers or codes.")


class HandedOver(PutDown):
    to_person: UUID


class Resolution(ExceptionStep):
    ruling: Annotated[
        Ruling,
        Field(
            description="accepted applies the refused event now, rejected leaves the chain as it "
            "is. resumed lets goods that were put back be handed over again, and sent_back sends "
            "them to their seller. noted ends anything else, such as a quarantined event. settled "
            "is what the server writes when nothing is left to decide."
        ),
    ]
    resolution: Reason
    approval_id: UUID | None = Field(
        default=None,
        description="For a hand-over without a code that was checked: the approval of this"
        " exception.",
    )
    answer: Answer | None = Field(
        default=None,
        description="For an objection, with `noted`: what whoever objected is told, by SMS and on"
        " their page. `our_mistake` and `found_elsewhere` are refused with `record_unchanged`"
        " until the record says so as well.",
    )


@router.post(
    "/custody-exceptions/{exception_id}/review", response_model=ExceptionView, dependencies=RESOLVES
)
def review_exception(
    exception_id: UUID, sent: ExceptionStep, writes: SignedInWrites, partners: Partners
) -> Any:
    return _decide(exception_id, writes, partners, lambda it: it.review(exception_id, sent.version))


def _pass_on(exception_id: UUID, writes: Writes, partners: CustodyPartners, step: Any) -> Any:
    actor, now = writes.context.actor, writes.context.now()

    def work(uow: UnitOfWork) -> Any:
        step(handing_over(uow, partners))
        return exception_queries(uow.session, partners, now, writes.names_of).one(
            actor, exception_id
        )

    return writes.run(
        work,
        permit=lambda uow: handing_over(uow, partners).permit(),
        view=ExceptionView,
        latest=Latest(
            Subject("custody_exception", exception_id),
            lambda db: exception_queries(db, partners, now, writes.names_of).one(
                actor, exception_id
            ),
        ),
    )


@router.post(
    "/custody-exceptions/{exception_id}/hand-over",
    response_model=ExceptionView,
    dependencies=RESOLVES,
)
def hand_over_exception(
    exception_id: UUID, sent: HandedOver, writes: SignedInWrites, partners: Partners
) -> Any:
    """To a colleague from `GET /custody-exceptions/people`, or to yourself. Also what nobody took,
    what was passed up, and what a colleague who is away had."""
    return _pass_on(
        exception_id,
        writes,
        partners,
        lambda it: it.give(exception_id, sent.version, sent.to_person, sent.note),
    )


@router.post(
    "/custody-exceptions/{exception_id}/put-down",
    response_model=ExceptionView,
    dependencies=RESOLVES,
)
def put_down_exception(
    exception_id: UUID, sent: PutDown, writes: SignedInWrites, partners: Partners
) -> Any:
    """Back to everybody, for whoever comes next."""
    return _pass_on(
        exception_id,
        writes,
        partners,
        lambda it: it.put_down(exception_id, sent.version, sent.note),
    )


@router.post(
    "/custody-exceptions/{exception_id}/escalate",
    response_model=ExceptionView,
    dependencies=RESOLVES,
)
def escalate_exception(
    exception_id: UUID, sent: ExceptionStep, writes: SignedInWrites, partners: Partners
) -> Any:
    return _decide(
        exception_id, writes, partners, lambda it: it.escalate(exception_id, sent.version)
    )


@router.post(
    "/custody-exceptions/{exception_id}/resolve",
    response_model=ExceptionView,
    dependencies=RESOLVES,
)
def resolve_exception(
    exception_id: UUID, sent: Resolution, writes: SignedInWrites, partners: Partners
) -> Any:
    """Final. The decision is added to the parcel's chain, and no earlier entry changes. To accept a
    hand-over without a code that was checked, a second person approves this exception first
    (`accept_hand_over`), else `approval_needed`. Goods that were put back are `resumed` or
    `sent_back`."""
    command = ResolveException(
        exception_id, sent.version, sent.ruling, sent.resolution, sent.approval_id, sent.answer
    )
    return _decide(exception_id, writes, partners, lambda it: it.resolve(command))


def _decide(exception_id: UUID, writes: Writes, partners: CustodyPartners, decide: Any) -> Any:
    actor, now = writes.context.actor, writes.context.now()

    def decided(uow: UnitOfWork) -> Any:
        commands: SupportCommands = support_commands(uow, partners)
        decide(commands)
        return exception_queries(uow.session, partners, uow.context.now(), writes.names_of).one(
            actor, exception_id
        )

    return writes.run(
        decided,
        permit=lambda uow: support_commands(uow, partners).permit_resolving(),
        view=ExceptionView,
        latest=Latest(
            Subject("custody_exception", exception_id),
            lambda db: exception_queries(db, partners, now, writes.names_of).one(
                actor, exception_id
            ),
        ),
    )


class HolderSent(RequestModel):
    kind: Literal["SELLER", "RIDER", "LOCATION", "RECIPIENT"]
    id: UUID = Field(description="The parcel's own id for a recipient.")


class NewCorrection(RequestModel):
    parcel_id: UUID
    to_holder: HolderSent = Field(description="Who really has the parcel now.")
    happened_at: AwareDatetime
    evidence: Reason = Field(description="What you saw or heard, and from whom. No codes.")
    recipient_agrees: bool = Field(
        default=False,
        description="Needed when the recipient has it: you asked them, and they said yes.",
    )
    corrects_last_handoff: bool = Field(
        default=False,
        description="Send true when the newest hand-off on record is itself wrong. Only then may"
        " `happened_at` be before it.",
    )


class CorrectionApplied(RequestModel):
    version: Version
    approval_id: UUID


class CorrectionView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    parcel_id: UUID
    from_kind: HolderKind
    from_id: UUID
    to_kind: HolderKind
    to_id: UUID
    happened_at: datetime
    evidence: str
    recipient_agrees: bool
    written_by: UUID
    created_at: datetime
    applied_at: datetime | None
    applied_by: UUID | None
    holders: list[NamedHolderView]
    taker_has_no_device: bool = Field(
        description="A warning: this rider has no work phone in use now, so they can neither show"
        " a code nor record what they do with the parcel."
    )


@router.post(
    "/custody-corrections", status_code=201, response_model=CorrectionView, dependencies=RESOLVES
)
def write_correction(sent: NewCorrection, writes: SignedInWrites, partners: Partners) -> Any:
    """Writes down who really has a parcel, when its record is lost or was refused for good. It
    changes nothing until a second person approved it (`correct_holder`, with its id) and it is
    applied."""
    actor = writes.context.actor
    command = WriteCorrection(
        sent.parcel_id,
        Holder(sent.to_holder.kind, str(sent.to_holder.id)),
        sent.happened_at,
        sent.evidence,
        sent.recipient_agrees,
        sent.corrects_last_handoff,
    )
    return writes.run(
        lambda uow: exception_queries(
            uow.session, partners, uow.context.now(), writes.names_of
        ).correction(actor, correcting(uow, partners).write(command)),
        permit=lambda uow: correcting(uow, partners).permit(),
        view=CorrectionView,
        status_code=201,
    )


@router.get(
    "/custody-corrections/{correction_id}", response_model=CorrectionView, dependencies=READS
)
def read_correction(correction_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    """Read it before you approve it."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: exception_queries(db, partners, now).correction(actor, correction_id),
        view=CorrectionView,
    )


@router.post(
    "/custody-corrections/{correction_id}/apply",
    response_model=CorrectionView,
    dependencies=RESOLVES,
)
def apply_correction(
    correction_id: UUID, sent: CorrectionApplied, writes: SignedInWrites, partners: Partners
) -> Any:
    """Moves the parcel by a new entry in its chain. Refused with `holder_moved_on` when the parcel
    went elsewhere since, and with `movement_refused` when a payment is still open."""
    actor, now = writes.context.actor, writes.context.now()
    command = ApplyCorrection(correction_id, sent.version, sent.approval_id)

    def work(uow: UnitOfWork) -> Any:
        correcting(uow, partners).apply(command)
        return exception_queries(
            uow.session, partners, uow.context.now(), writes.names_of
        ).correction(actor, correction_id)

    return writes.run(
        work,
        permit=lambda uow: correcting(uow, partners).permit(),
        view=CorrectionView,
        latest=Latest(
            Subject("custody_correction", correction_id),
            lambda db: exception_queries(db, partners, now).correction(actor, correction_id),
        ),
    )


class CallView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    who: Literal["RIDER", "NAMED_PERSON", "CARRIER", "EMERGENCY"]
    name: str | None
    phone: str | None = Field(description="Null when nobody gave one. Go on to the next.")


class CallsView(ReadView):
    calls: list[CallView]


@router.get(
    "/custody-exceptions/{exception_id}/calls", response_model=CallsView, dependencies=RESOLVES
)
def read_whom_to_call(exception_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    """For a rider who fell silent: whom to call, in this order, until somebody has heard of them.
    The person they named is for this and nothing else. Who read it is written down."""
    return reads.run_recorded(
        lambda uow: {"calls": whom_to_call(uow, partners, exception_id)}, view=CallsView
    )


class PutDownView(BaseModel):
    """`objection` is empty while nobody said that this is wrong. `resolved` means that somebody
    who had no part in it has looked at it."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    parcel_id: UUID
    parcel_ends_in: str = Field(
        description="The last five digits of its number, to hold against a label."
    )
    to_kind: HolderKind
    to_id: UUID
    happened_at: datetime
    applied_at: datetime
    objection: ExceptionStatus | None
    answer: Answer | None = Field(description="What came out, once somebody has looked at it.")


class PutDownPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[PutDownView]
    next_cursor: str | None


class ObjectionView(ReadView):
    correction_id: UUID
    objection: ExceptionStatus


@router.get(
    "/account/corrections", response_model=PutDownPage, dependencies=[for_anyone_signed_in()]
)
def read_what_was_put_down_to_me(reads: SignedInReads, paging: Paging, partners: Partners) -> Any:
    """For a rider, or somebody who works at a shop or for a seller: the parcels that our staff
    wrote down as theirs, newest first."""
    person_id = reads.context.actor.id
    if person_id is None:
        raise Unauthenticated
    return reads.run(
        lambda session: put_down_to_me(session, partners, person_id, paging), view=PutDownPage
    )


@router.post(
    "/custody-corrections/{correction_id}/objection",
    response_model=ObjectionView,
    dependencies=[for_anyone_signed_in()],
)
def say_it_was_never_with_me(
    correction_id: UUID, writes: SignedInWrites, partners: Partners
) -> Any:
    """For whoever is written down as having the parcel. Somebody who had no part in the
    correction looks at it, and until then nobody is charged for the parcel. Refused with
    `already_said` the second time."""

    def work(uow: UnitOfWork) -> Any:
        objecting(uow, partners).never_had_it(correction_id)
        return {"correction_id": correction_id, "objection": ExceptionStatus.OPEN}

    return writes.run(
        work,
        permit=lambda uow: objecting(uow, partners).permit(correction_id),
        view=ObjectionView,
    )


class DenialByCall(RequestModel):
    note: Reason


class DeniedView(ReadView):
    parcel_id: UUID
    objected_at: datetime


class WriterView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str | None


class OurWordView(BaseModel):
    """A delivery that no code and no device stands for."""

    model_config = ConfigDict(from_attributes=True)

    correction_id: UUID | None = Field(description="Null when a refused hand-over was accepted.")
    giver_kind: HolderKind
    giver_id: UUID = Field(description="Who had it before. It can only go back there.")
    people: list[WriterView] = Field(description="Who wrote it and agreed. They do not decide.")
    written_at: datetime
    object_until: datetime
    objected: Said | None
    objected_at: datetime | None
    undone_at: datetime | None
    answer: Answer | None


class OurWordOnParcelView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    word: OurWordView | None = Field(description="Null when a code or a device stands for it.")
    may_still_change: bool = Field(
        description="True until nobody can deny it any more. No claim ends and no money counts as"
        " settled before that."
    )


@router.get("/parcels/{parcel_id}/our-word", response_model=OurWordOnParcelView, dependencies=READS)
def read_our_word(parcel_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    """Whether the recipient has this parcel only because our staff wrote so."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: exception_queries(db, partners, now, reads.names_of).our_word(
            actor, parcel_id, now
        ),
        view=OurWordOnParcelView,
    )


@router.post("/parcels/{parcel_id}/not-received", response_model=DeniedView, dependencies=RESOLVES)
def recipient_calls_and_never_got_it(
    parcel_id: UUID, sent: DenialByCall, writes: SignedInWrites, partners: Partners
) -> Any:
    """For a recipient who calls: we wrote down that they have the parcel, and they do not. It
    changes nothing but that somebody without a part in it looks. It is never too late to call,
    though claims may have ended. 409 `not_by_our_word`, `already_said`."""

    def work(uow: UnitOfWork) -> Any:
        support_commands(uow, partners).permit_resolving()
        objecting(uow, partners).recipient_never_got_it(parcel_id, Said.BY_CALLING, sent.note)
        return {"parcel_id": parcel_id, "objected_at": uow.context.now()}

    return writes.run(
        work,
        permit=lambda uow: support_commands(uow, partners).permit_resolving(),
        view=DeniedView,
    )
