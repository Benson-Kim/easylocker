from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.features.approvals.commands import ApprovalDecision, AskApproval
from app.features.approvals.domain import ApprovalKind, ApprovalStatus
from app.features.approvals.wiring import approval_commands, approval_queries
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, SignedInWrites
from app.shared.ports import Subject
from app.shared.standing import NamesOf
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/approvals", tags=["approvals"])


class NewApproval(RequestModel):
    kind: ApprovalKind
    subject_id: UUID = Field(
        description="The code that is replaced, for `extra_code`. The parcel, for `take_custody`."
        " The custody exception, for `accept_hand_over`. The correction, for `correct_holder`."
        " The change, for `change_recipient_phone`."
    )
    reason: Annotated[str, Field(min_length=1, max_length=1000)]


class ApprovalVersion(RequestModel):
    version: Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]


class ApprovalItem(BaseModel):
    """Two people agreed once `status` is `approved`: `requested_by` and `decided_by`."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    kind: ApprovalKind
    subject_id: UUID
    reason: str
    status: ApprovalStatus
    requested_by: UUID
    requested_by_name: str | None
    created_at: datetime
    expires_at: datetime
    decided_by: UUID | None
    decided_by_name: str | None
    decided_at: datetime | None
    used_at: datetime | None


class ApprovalView(ApprovalItem, ReadView):
    pass


class ApprovalPage(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[ApprovalItem]
    next_cursor: str | None


def _stored(uow: UnitOfWork, approval_id: UUID, names_of: NamesOf) -> Any:
    context = uow.context
    return approval_queries(uow.session, names_of).one(context.actor, approval_id, context.now())


def _latest(writes: SignedInWrites, approval_id: UUID) -> Latest:
    actor, now = writes.context.actor, writes.context.now()
    return Latest(
        Subject("approval", approval_id),
        lambda session: approval_queries(session, writes.names_of).one(actor, approval_id, now),
    )


@router.post(
    "",
    status_code=201,
    response_model=ApprovalView,
    dependencies=[requires(Permission.APPROVALS_DECIDE)],
)
def ask(sent: NewApproval, writes: SignedInWrites) -> Any:
    """The person who asks is the first of the two. Someone else has to approve it."""
    command = AskApproval(sent.kind, sent.subject_id, sent.reason)
    return writes.run(
        lambda uow: _stored(
            uow, approval_commands(uow, writes.is_own).ask(command).id, writes.names_of
        ),
        permit=lambda uow: approval_commands(uow, writes.is_own).permit_ask(sent.kind),
        view=ApprovalView,
        status_code=201,
    )


@router.get("", response_model=ApprovalPage, dependencies=[requires(Permission.APPROVALS_DECIDE)])
def list_approvals(
    reads: SignedInReads,
    paging: Paging,
    status: ApprovalStatus | None = None,
    kind: ApprovalKind | None = None,
) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: approval_queries(session, reads.names_of).page(
            actor, status, kind, paging, now
        ),
        view=ApprovalPage,
    )


@router.get(
    "/{approval_id}",
    response_model=ApprovalView,
    dependencies=[requires(Permission.APPROVALS_DECIDE)],
)
def read_approval(approval_id: UUID, reads: SignedInReads) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda session: approval_queries(session, reads.names_of).one(actor, approval_id, now),
        view=ApprovalView,
    )


@router.post(
    "/{approval_id}/approve",
    response_model=ApprovalView,
    dependencies=[requires(Permission.APPROVALS_DECIDE)],
)
def approve(approval_id: UUID, sent: ApprovalVersion, writes: SignedInWrites) -> Any:
    """Refused for the person who asked."""
    command = ApprovalDecision(approval_id, sent.version)
    return writes.run(
        lambda uow: _stored(
            uow, approval_commands(uow, writes.is_own).approve(command).id, writes.names_of
        ),
        permit=lambda uow: approval_commands(uow, writes.is_own).permit_decide(approval_id),
        view=ApprovalView,
        latest=_latest(writes, approval_id),
    )


@router.post(
    "/{approval_id}/decline",
    response_model=ApprovalView,
    dependencies=[requires(Permission.APPROVALS_DECIDE)],
)
def decline(approval_id: UUID, sent: ApprovalVersion, writes: SignedInWrites) -> Any:
    command = ApprovalDecision(approval_id, sent.version)
    return writes.run(
        lambda uow: _stored(
            uow, approval_commands(uow, writes.is_own).decline(command).id, writes.names_of
        ),
        permit=lambda uow: approval_commands(uow, writes.is_own).permit_decide(approval_id),
        view=ApprovalView,
        latest=_latest(writes, approval_id),
    )
