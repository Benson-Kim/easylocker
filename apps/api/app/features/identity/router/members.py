from collections.abc import Callable
from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.features.identity.commands.members import ChangeRole, InviteMember, RemoveMember
from app.features.identity.domain.membership import MemberStatus
from app.features.identity.domain.roles import Role
from app.features.identity.router.shared import (
    CurrentIdentity,
    Name,
    Phone,
    Reason,
    Version,
    kept_id,
)
from app.features.identity.wiring import Identity
from app.shared.access import Permission
from app.shared.http.access import requires
from app.shared.http.dependencies import Paging, RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Latest, Replay, SignedInWrites, Writes, replays
from app.shared.ports import Subject
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/organisations/{organisation_id}/members", tags=["members"])

MANAGES = [requires(Permission.USERS_MANAGE)]


class NewMember(RequestModel):
    full_name: Name
    phone: Phone
    role: Role
    reason: Reason | None = None


class RoleChange(RequestModel):
    version: Version
    role: Role
    reason: Reason | None = None


class Removal(RequestModel):
    version: Version
    reason: Reason | None = None


class MemberItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    full_name: str = Field(description="For an invited person, the name the inviter typed.")
    phone: str | None
    role: Role
    status: MemberStatus
    version: int
    created_at: datetime
    invitation_ends_at: datetime | None = Field(
        description="Until when an invited person can accept. In the past it has ended: ask again."
    )


class MemberView(MemberItem, ReadView):
    pass


class MemberPageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[MemberItem]
    next_cursor: str | None


@router.get("", response_model=MemberPageView, dependencies=[requires(Permission.USERS_READ)])
def list_members(
    organisation_id: UUID, reads: SignedInReads, paging: Paging, identity: CurrentIdentity
) -> Any:
    """One item for each role a person holds here."""
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.queries(db, reads.context.now()).members(
            actor, organisation_id, paging
        ),
        view=MemberPageView,
    )


@router.post("", status_code=201, response_model=MemberView, dependencies=MANAGES)
@replays(Replay.rebuilt(kept_id))
def invite_member(
    organisation_id: UUID, sent: NewMember, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    """Someone new to the organisation must accept. The answer does not say whether the number
    already had an account."""
    command = InviteMember(organisation_id, sent.full_name, sent.phone, sent.role, sent.reason)
    return _change(
        organisation_id,
        writes,
        identity,
        lambda uow: identity.members(uow).invite(command).id,
        status_code=201,
    )


@router.put("/{member_id}/role", response_model=MemberView, dependencies=MANAGES)
@replays(Replay.rebuilt(kept_id))
def change_member_role(
    organisation_id: UUID,
    member_id: UUID,
    sent: RoleChange,
    writes: SignedInWrites,
    identity: CurrentIdentity,
) -> Any:
    """The answer can carry another id, when the person held the new role here before."""
    command = ChangeRole(organisation_id, member_id, sent.version, sent.role, sent.reason)
    return _change(
        organisation_id,
        writes,
        identity,
        lambda uow: identity.members(uow).change_role(command).id,
        member_id=member_id,
    )


@router.post("/{member_id}/remove", response_model=MemberView, dependencies=MANAGES)
@replays(Replay.rebuilt(kept_id))
def remove_member(
    organisation_id: UUID,
    member_id: UUID,
    sent: Removal,
    writes: SignedInWrites,
    identity: CurrentIdentity,
) -> Any:
    command = RemoveMember(organisation_id, member_id, sent.version, sent.reason)
    return _change(
        organisation_id,
        writes,
        identity,
        lambda uow: identity.members(uow).remove(command).id,
        member_id=member_id,
    )


def _change(
    organisation_id: UUID,
    writes: Writes,
    identity: Identity,
    change: Callable[[UnitOfWork], UUID],
    *,
    member_id: UUID | None = None,
    status_code: int = 200,
) -> Any:
    actor = writes.context.actor

    def shown(uow: UnitOfWork, changed: UUID) -> Any:
        return identity.queries(uow.session, uow.context.now()).member(
            actor, organisation_id, changed
        )

    latest = None
    if member_id is not None:
        latest = Latest(
            Subject("organisation_member", member_id),
            lambda db: identity.queries(db, writes.context.now()).member(
                actor, organisation_id, member_id
            ),
        )
    return writes.run(
        lambda uow: shown(uow, change(uow)),
        permit=lambda uow: identity.members(uow).permit(organisation_id),
        view=MemberView,
        status_code=status_code,
        latest=latest,
        reload=lambda uow, kept: shown(uow, UUID(kept["id"])),
    )
