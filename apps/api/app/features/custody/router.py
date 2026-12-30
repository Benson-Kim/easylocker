import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError

from app.features.custody.commands.correcting import ApplyCorrection, WriteCorrection
from app.features.custody.commands.support import CloseGap, ResolveException, SupportCommands
from app.features.custody.domain.exception import ExceptionKind, ExceptionStatus, Ruling
from app.features.custody.domain.log import Entry, from_ms, to_ms
from app.features.custody.domain.outcome import Became, WhyNotDone
from app.features.custody.domain.payloads import ACCEPTS, NewerForm
from app.features.custody.domain.positions import Ambiguous, read_beside
from app.features.custody.queries import ExceptionFilter, ExceptionOrder, GivenOutHow
from app.features.custody.wiring import (
    CustodyPartners,
    correcting,
    exception_queries,
    objecting,
    put_down_to_me,
    support_commands,
    sync,
    what_became,
    whom_to_call,
)
from app.features.devices.commands import Purpose
from app.features.devices.queries import DeviceSignatures
from app.shared.access import Permission
from app.shared.errors import Unauthenticated, ValidationFailed
from app.shared.http.access import for_anyone_signed_in, requires, signed_by_a_device
from app.shared.http.dependencies import CurrentKernel, Paging, RawBody, RequestModel
from app.shared.http.kernel import Kernel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import (
    EventIntake,
    Latest,
    SignedInWrites,
    Writes,
    event_intake_from,
)
from app.shared.limits import RateLimiter
from app.shared.ports import Subject
from app.shared.request_context import Actor
from app.shared.uow import UnitOfWork
from easylocker_rules import Holder
from easylocker_rules.custody import DeviceStatus

router = APIRouter(tags=["custody"])

MOST_EVENTS = 100
LAST_MOMENT_MS = to_ms(datetime(9000, 1, 1, tzinfo=timezone.utc))
Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Number = Annotated[int, Field(ge=1, le=2**53 - 1, strict=True)]
Reason = Annotated[str, Field(min_length=3, max_length=1000, pattern=r"\S")]


def get_partners(request: Request) -> CustodyPartners:
    partners: CustodyPartners = request.app.state.custody_partners
    return partners


Partners = Annotated[CustodyPartners, Depends(get_partners)]


def get_limiter(request: Request) -> RateLimiter:
    limiter: RateLimiter = request.app.state.rate_limiter
    return limiter


Limiter = Annotated[RateLimiter, Depends(get_limiter)]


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
    positions: Annotated[
        list[Any],
        Field(
            max_length=MOST_EVENTS,
            description="Where the device was at events that hold a `position_hash`: `lat_e7`,"
            " `lon_e7`, `accuracy_m` and `salt`, as packages/rules/vectors/position fixes them."
            " Kept apart from the events, and deleted after `custody.position_days`. Only for a"
            " server that names `position_hash` in `accepts`.",
        ),
    ] = Field(default_factory=list, repr=False)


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
    return _proved(kernel, device_id, Purpose.SYNC, body, device_signature)


def _proved(
    kernel: Kernel, device_id: UUID | None, purpose: Purpose, body: bytes, signature: str | None
) -> Actor:
    if device_id is not None and signature is not None:
        sender = kernel.read(
            lambda db: DeviceSignatures(db).sender(device_id, purpose, body, signature)
        )
        if sender is not None:
            return sender
    raise Unauthenticated("This request is not signed by a known device.")


def received_batch(body: RawBody, sender: Annotated[Actor, Depends(sending_device)]) -> Batch:
    try:
        envelope = Envelope.model_validate(_read_body(body))
    except ValidationError:
        raise ValidationFailed(
            f"A batch has an id, a device, a time and at most {MOST_EVENTS} events.",
            code="bad_batch",
        ) from None
    beside = read_beside(envelope.positions)
    return Batch(envelope, [Entry.of(entry, beside) for entry in envelope.events])


class SentEventResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sequence: int | None = Field(validation_alias="number")
    outcome: Became = Field(
        description="DUPLICATE for an event the server had already: `POST /device-outcomes` says"
        " what became of it."
    )
    reason: WhyNotDone | None = Field(validation_alias="refused")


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
    device_status: DeviceStatus
    server_time_ms: int
    results: list[SentEventResult]
    accepts: list[NewerForm] = Field(
        description="Newer forms this server can read. A device sends one only after it was told"
        " so here, and until then the older form."
    )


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
            "accepts": ACCEPTS,
        },
        view=BatchAnswer,
    )


class OutcomesAsked(BaseModel):
    """`changed_since_ms` is the `through_ms` of the last answer that was read to its end, and
    null before the first. `after` is the number below the oldest record the device still keeps,
    and for the next page the `next_after` of the one before."""

    model_config = ConfigDict(extra="forbid")

    device_id: UUID
    log_of: UUID = Field(
        description="Whose records: its own, or those of a phone whose place it took."
    )
    changed_since_ms: Annotated[int, Field(ge=0, le=LAST_MOMENT_MS, strict=True)] | None
    after: Annotated[int, Field(ge=0, le=2**53 - 1, strict=True)]


class LaterEventResult(BaseModel):
    sequence: int
    outcome: Became
    reason: WhyNotDone | None = Field(
        description="With RESOLVED it still says what the problem was."
    )
    awaits_other_side: bool = Field(
        description="It counts, and the one who gave stays liable until the other side says so too."
    )
    corrected_at_ms: int | None = Field(
        description="When a person at the platform last wrote down that the parcel is with someone"
        " else than the devices had said."
    )
    with_you: bool | None = Field(
        description="Whether the parcel is on record with the holder this device speaks for, now."
        " Null for an event about no parcel, and while nothing has moved it."
    )
    left_while_stopped: bool = Field(
        description="We had stopped the parcel when this was recorded, which a phone without"
        " network cannot know. The record stands. Whoever gave it out calls us, until a person"
        " settled it. It is never said why a parcel was stopped."
    )


class LaterResults(ReadView):
    log_of: UUID
    through_ms: int = Field(description="Send it as `changed_since_ms` next time.")
    next_after: int | None = Field(description="Null when there is no more.")
    results: list[LaterEventResult]


def outcomes_device(
    kernel: CurrentKernel,
    body: RawBody,
    device_signature: Annotated[
        str | None,
        Header(
            description="Over 'easylocker/device-request/v1', a new line, 'outcomes', a new line "
            "and the body as it is sent, with the device's key, in lower-case hexadecimal."
        ),
    ] = None,
) -> Actor:
    """An unknown device, a wrong signature and an unreadable request get the same answer."""
    try:
        device_id = OutcomesAsked.model_validate_json(body).device_id
    except ValidationError:
        device_id = None
    return _proved(kernel, device_id, Purpose.OUTCOMES, body, device_signature)


@router.post(
    "/device-outcomes",
    response_model=LaterResults,
    dependencies=[signed_by_a_device()],
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": OutcomesAsked.model_json_schema()}},
        }
    },
)
def tell_what_became(
    intake: Annotated[EventIntake, Depends(event_intake_from(outcomes_device))],
    body: RawBody,
    limiter: Limiter,
) -> Any:
    """What became of records the server has already, for those where something changed: one that
    waited was settled, the other side confirmed it, a person decided, or the parcel moved on. In
    the order of the device's log. The same record may be told twice. A phone on hold and one that
    was replaced or revoked are answered too: the records still say what they answer for."""
    asked = OutcomesAsked.model_validate_json(body)
    since = None if asked.changed_since_ms is None else from_ms(asked.changed_since_ms)
    told = intake.apply(
        lambda uow: what_became(uow, limiter, asked.device_id, asked.log_of, since, asked.after)
    )
    return intake.answer(
        {
            "log_of": asked.log_of,
            "through_ms": to_ms(told.through),
            "next_after": told.next_after,
            "results": [
                {
                    "sequence": one.sequence,
                    "outcome": one.outcome,
                    "reason": one.reason,
                    "awaits_other_side": one.awaits_other_side,
                    "corrected_at_ms": to_ms(one.corrected_at) if one.corrected_at else None,
                    "with_you": one.with_device,
                    "left_while_stopped": one.left_while_stopped,
                }
                for one in told.results
            ],
        },
        view=LaterResults,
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
    ruling: Ruling | None
    resolution: str | None
    resolved_by: UUID | None
    resolved_at: datetime | None
    due_at: datetime | None = Field(description="By when somebody has to decide.")
    person_id: UUID | None = Field(
        description="Whom it is about: hear them, fetch what they have, or find them. What they"
        " have by the record is in `GET /parcels?held_by_rider=`."
    )
    created_at: datetime


class ReportedEventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    device_id: UUID
    sequence: int | None
    kind: str | None
    state: str
    reason: str | None
    flags: list[str]
    occurred_at: datetime | None = Field(description="The device's clock, which may be wrong.")
    received_at: datetime
    facts: dict[str, Any] | None = Field(
        description="What the device said. `position` is there for as long as it is kept."
    )
    position_is_gone: bool = Field(
        description="The device said where it was, and the exact position is deleted by now or"
        " never came."
    )


class NamedHolderView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: str
    id: UUID
    name: str | None = Field(description="Null for a recipient and for a rider.")
    area: str | None


class ExceptionView(ExceptionItem, ReadView):
    events: list[ReportedEventView]
    holders: list[NamedHolderView] = Field(
        description="Everyone the events name as giver or taker, once each, to show by name."
    )


class ExceptionPageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[ExceptionItem]
    next_cursor: str | None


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
    sort: ExceptionOrder = ExceptionOrder.NEWEST,
) -> Any:
    """`sort=oldest` starts with what waits longest. A `next_cursor` belongs to the order it was
    given in."""
    actor, now = reads.context.actor, reads.context.now()
    wanted = ExceptionFilter(status, kind, device_id, parcel_id, sort)
    return reads.run(
        lambda db: exception_queries(db, partners, now).page(actor, wanted, paging),
        view=ExceptionPageView,
    )


@router.get("/custody-exceptions/{exception_id}", response_model=ExceptionView, dependencies=READS)
def read_exception(exception_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: exception_queries(db, partners, now).one(actor, exception_id), view=ExceptionView
    )


class ExceptionStep(RequestModel):
    version: Version


class Resolution(ExceptionStep):
    ruling: Annotated[
        Ruling,
        Field(
            description="accepted applies the refused event now, rejected leaves the chain as it "
            "is. resumed lets goods that were put back be handed over again, and sent_back sends "
            "them to their seller. A refusal in doubt is `resumed` when the recipient wants the "
            "parcel, and sent_back when it was true. noted ends anything else, such as a "
            "quarantined event. settled is what the server writes when nothing is left to decide."
        ),
    ]
    resolution: Reason
    approval_id: UUID | None = Field(
        default=None,
        description="For a hand-over without a code that was checked: the approval of this"
        " exception.",
    )


@router.post(
    "/custody-exceptions/{exception_id}/review", response_model=ExceptionView, dependencies=RESOLVES
)
def review_exception(
    exception_id: UUID, sent: ExceptionStep, writes: SignedInWrites, partners: Partners
) -> Any:
    return _decide(exception_id, writes, partners, lambda it: it.review(exception_id, sent.version))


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
        exception_id, sent.version, sent.ruling, sent.resolution, sent.approval_id
    )
    return _decide(exception_id, writes, partners, lambda it: it.resolve(command))


@router.post(
    "/parcels/{parcel_id}/refusal-denied", response_model=ExceptionView, dependencies=RESOLVES
)
def deny_refusal(parcel_id: UUID, writes: SignedInWrites, partners: Partners) -> Any:
    """The recipient says that they never refused the parcel. It goes nowhere until the task that
    this answers with is `resumed` or `sent_back`. When it is on its way back already the task is
    made all the same."""
    actor = writes.context.actor

    def deny(uow: UnitOfWork) -> Any:
        task_id = support_commands(uow, partners).refusal_denied(parcel_id)
        return exception_queries(uow.session, partners, uow.context.now()).one(actor, task_id)

    return writes.run(
        deny,
        permit=lambda uow: support_commands(uow, partners).permit_resolving(),
        view=ExceptionView,
    )


def _decide(exception_id: UUID, writes: Writes, partners: CustodyPartners, decide: Any) -> Any:
    actor, now = writes.context.actor, writes.context.now()

    def decided(uow: UnitOfWork) -> Any:
        commands: SupportCommands = support_commands(uow, partners)
        decide(commands)
        return exception_queries(uow.session, partners, uow.context.now()).one(actor, exception_id)

    return writes.run(
        decided,
        permit=lambda uow: support_commands(uow, partners).permit_resolving(),
        view=ExceptionView,
        latest=Latest(
            Subject("custody_exception", exception_id),
            lambda db: exception_queries(db, partners, now).one(actor, exception_id),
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
    from_kind: str
    from_id: UUID
    to_kind: str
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
        lambda uow: exception_queries(uow.session, partners, uow.context.now()).correction(
            actor, correcting(uow, partners).write(command)
        ),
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
        return exception_queries(uow.session, partners, uow.context.now()).correction(
            actor, correction_id
        )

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
    to_kind: str
    to_id: UUID
    happened_at: datetime
    applied_at: datetime
    objection: ExceptionStatus | None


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
    """For a rider, or somebody who works at a shop: the parcels that our staff wrote down as
    theirs, newest first."""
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


class ReceiptView(ReadView):
    """That a parcel was handed over, for a claim or a court. It does not say that the goods were
    right or whole."""

    model_config = ConfigDict(from_attributes=True)

    parcel_id: UUID
    to_kind: Literal["RECIPIENT", "SELLER"]
    from_kind: str
    from_id: UUID
    given_by: str | None = Field(description="The place. Empty for a rider, who is a person.")
    at: datetime
    recorded_at: datetime
    how: GivenOutHow
    clock_in_doubt: bool
    correction_id: UUID | None
    taken_by: Literal["RECIPIENT", "NAMED", "OTHER"] | None = Field(
        description="Who collected it, as the staff said. `NAMED` is whom the recipient let"
        " collect. Staff are asked only when somebody was named, so this is often empty. Empty is"
        " no answer: do not read it as the recipient."
    )
    id_seen: bool | None = Field(
        description="Whether they showed an ID. Empty when nobody was asked, which is not a no."
    )


@router.get("/parcels/{parcel_id}/receipt", response_model=ReceiptView, dependencies=READS)
def read_receipt(parcel_id: UUID, reads: SignedInReads, partners: Partners) -> Any:
    """`not_given_out` while we have the parcel, also after its goods were put back."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: exception_queries(session, partners, now).receipt(actor, parcel_id),
        view=ReceiptView,
    )
