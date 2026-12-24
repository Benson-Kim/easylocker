import json
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.features.custody.commands.support import CloseGap, ResolveException, SupportCommands
from app.features.custody.domain.exception import ExceptionKind, ExceptionStatus, Ruling
from app.features.custody.domain.log import Ambiguous, Entry, to_ms
from app.features.custody.queries import ExceptionFilter
from app.features.custody.wiring import (
    CustodyPartners,
    exception_queries,
    support_commands,
    sync,
)
from app.features.devices.commands import Purpose
from app.features.devices.queries import DeviceSignatures
from app.shared.access import Permission
from app.shared.errors import Unauthenticated, ValidationFailed
from app.shared.http.access import requires, signed_by_a_device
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
    ruling: Ruling | None
    resolution: str | None
    resolved_by: UUID | None
    resolved_at: datetime | None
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
    facts: dict[str, Any] | None


class ExceptionView(ExceptionItem, ReadView):
    events: list[ReportedEventView]


class ExceptionPageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[ExceptionItem]
    next_cursor: str | None


READS = [requires(Permission.CUSTODY_EXCEPTIONS_READ)]
RESOLVES = [requires(Permission.CUSTODY_EXCEPTIONS_RESOLVE)]


@router.get("/custody-exceptions", response_model=ExceptionPageView, dependencies=READS)
def list_exceptions(
    reads: SignedInReads,
    paging: Paging,
    status: ExceptionStatus | None = None,
    kind: ExceptionKind | None = None,
    device_id: UUID | None = None,
    parcel_id: UUID | None = None,
) -> Any:
    actor = reads.context.actor
    wanted = ExceptionFilter(status, kind, device_id, parcel_id)
    return reads.run(
        lambda db: exception_queries(db).page(actor, wanted, paging), view=ExceptionPageView
    )


@router.get("/custody-exceptions/{exception_id}", response_model=ExceptionView, dependencies=READS)
def read_exception(exception_id: UUID, reads: SignedInReads) -> Any:
    actor = reads.context.actor
    return reads.run(lambda db: exception_queries(db).one(actor, exception_id), view=ExceptionView)


class ExceptionStep(RequestModel):
    version: Version


class Resolution(ExceptionStep):
    ruling: Annotated[
        Ruling,
        Field(
            description="accepted applies the refused event now, rejected leaves the chain as it "
            "is, and noted ends anything else, such as a quarantined event."
        ),
    ]
    resolution: Reason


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
    """Final. The decision is added to the parcel's chain, and no earlier entry changes."""
    command = ResolveException(exception_id, sent.version, sent.ruling, sent.resolution)
    return _decide(exception_id, writes, partners, lambda it: it.resolve(command))


def _decide(exception_id: UUID, writes: Writes, partners: CustodyPartners, decide: Any) -> Any:
    actor = writes.context.actor

    def decided(uow: UnitOfWork) -> Any:
        commands: SupportCommands = support_commands(uow, partners)
        decide(commands)
        return exception_queries(uow.session).one(actor, exception_id)

    return writes.run(
        decided,
        permit=lambda uow: support_commands(uow, partners).permit_resolving(),
        view=ExceptionView,
        latest=Latest(
            Subject("custody_exception", exception_id),
            lambda db: exception_queries(db).one(actor, exception_id),
        ),
    )
