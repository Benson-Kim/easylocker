from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.features.identity.commands.staff_requests import AskForStaff, StaffDecision
from app.features.identity.domain.membership import MemberStatus
from app.features.identity.domain.organisation import OrganisationStatus
from app.features.identity.domain.roles import OrganisationKind, Role
from app.features.identity.domain.staff_notice import StaffNoticeKind
from app.features.identity.domain.staff_request import (
    NewColleague,
    PresentRole,
    StaffRequestStatus,
)
from app.features.identity.domain.teams import Team
from app.features.identity.queries.staff import StaffSearch, StaffState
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

router = APIRouter(tags=["members"])

ASKS = [requires(Permission.STAFF_MANAGE)]
AGREES = [requires(Permission.STAFF_APPROVE)]


class TeamView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    team: Team
    people: int
    needed: int
    is_enough: bool


class TeamsView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[TeamView]


class StaffRoleItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    member_id: UUID
    version: int
    role: Role
    status: MemberStatus
    since: datetime = Field(description="When it got this status.")
    invitation_ends_at: datetime | None = Field(
        description="Until when an invited person can accept. In the past it has ended: ask again."
    )


class StaffPersonItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str = Field(description="For an invited person, the name the inviter typed.")
    phone: str | None
    state: StaffState
    roles: list[StaffRoleItem] = Field(description="Those that ended too.")
    last_sign_in_at: datetime | None = Field(description="Null for an invited person.")


class StaffPersonView(StaffPersonItem, ReadView):
    pass


class StaffPageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[StaffPersonItem]
    next_cursor: str | None


class StaffStepItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    happened_at: datetime
    action: str = Field(examples=["member.invited", "member.role_changed", "member.removed"])
    role: Role
    reason: str | None
    by_id: UUID | None = Field(description="Null when it was done on the server itself.")
    by_name: str | None
    by_role: Role | None


class StaffHistoryView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[StaffStepItem]
    next_cursor: str | None


class OrganisationBesides(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    kind: OrganisationKind
    status: OrganisationStatus
    roles: list[Role]
    has_administrator: bool = Field(
        description="When not, staff remove its people, with a reason. Else its administrator does."
    )
    only_administrator: bool = Field(
        description="This person is. Somebody else needs that role before they can leave."
    )


class StaffConflictItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    staff_roles: list[StaffRoleItem]
    organisations: list[OrganisationBesides]


class StaffConflictPageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[StaffConflictItem]
    next_cursor: str | None


@router.get("/staff", response_model=StaffPageView, dependencies=AGREES)
def list_staff(
    reads: SignedInReads,
    paging: Paging,
    identity: CurrentIdentity,
    search: Annotated[str | None, Query(min_length=2, max_length=80)] = None,
    role: Role | None = None,
    state: StaffState | None = None,
) -> Any:
    """Everyone who works for the platform or is invited to, one item for each person. `search`
    looks at the name, and at the phone from four digits on. `state=left` lists those who have no
    staff role any more."""
    actor, wanted = reads.context.actor, StaffSearch(search, role, state)
    return reads.run(
        lambda db: identity.staff_queries(db, reads.context.now()).page(actor, wanted, paging),
        view=StaffPageView,
    )


@router.get("/staff/{person_id}", response_model=StaffPersonView, dependencies=AGREES)
def read_staff(person_id: UUID, reads: SignedInReads, identity: CurrentIdentity) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.staff_queries(db, reads.context.now()).one(actor, person_id),
        view=StaffPersonView,
    )


@router.get("/staff/{person_id}/history", response_model=StaffHistoryView, dependencies=AGREES)
def read_staff_history(
    person_id: UUID, reads: SignedInReads, paging: Paging, identity: CurrentIdentity
) -> Any:
    """Who gave, changed or took away their roles, newest first. Who asked is in
    `GET /staff-requests`."""
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.staff_queries(db, reads.context.now()).history(
            actor, person_id, paging
        ),
        view=StaffHistoryView,
    )


@router.get("/staff-conflicts", response_model=StaffConflictPageView, dependencies=ASKS)
def list_staff_conflicts(reads: SignedInReads, paging: Paging, identity: CurrentIdentity) -> Any:
    """Staff who also belong to a seller, carrier or host, listed in `organisations`, and those
    who are both administrator and operations. Neither can begin any more, and nobody loses a role
    by themselves. End one of the two: take away a staff role, or have the organisation's
    administrator remove them."""
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.staff_queries(db, reads.context.now()).conflicts(actor, paging),
        view=StaffConflictPageView,
    )


class PresentMember(RequestModel):
    id: UUID
    version: Version


class NewStaffRequest(RequestModel):
    """Either `full_name` and `phone`, for somebody who gets a role, or `member`, for one whose
    role changes."""

    organisation_id: UUID
    full_name: Name | None = None
    phone: Phone | None = None
    member: PresentMember | None = None
    role: Role
    reason: Reason

    @model_validator(mode="after")
    def name_one_person(self) -> "NewStaffRequest":
        named = self.full_name is not None and self.phone is not None
        half = (self.full_name is None) != (self.phone is None)
        if half or named == (self.member is not None):
            raise ValueError("give a name and a phone, or a member")
        return self

    @property
    def about(self) -> NewColleague | PresentRole:
        if self.member is not None:
            return PresentRole(self.member.id, self.member.version)
        return NewColleague(self.full_name or "", self.phone or "")


class StaffDecisionBody(RequestModel):
    version: Version


class StaffRequestItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    full_name: str
    phone: str | None
    member_id: UUID | None
    present_roles: list[Role] = Field(description="What the person has with the platform now.")
    role: Role
    reason: str
    status: StaffRequestStatus = Field(
        description="`alone` and `emergency` are records of a role that nobody else agreed to."
    )
    requested_by: UUID | None
    requested_by_name: str | None
    created_at: datetime
    expires_at: datetime
    decided_by: UUID | None
    decided_by_name: str | None
    decided_at: datetime | None


class StaffRequestView(StaffRequestItem, ReadView):
    pass


class StaffRequestPageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    items: list[StaffRequestItem]
    next_cursor: str | None


@router.post("/staff-requests", status_code=201, response_model=StaffRequestView, dependencies=ASKS)
@replays(Replay.rebuilt(kept_id))
def ask_for_staff(sent: NewStaffRequest, writes: SignedInWrites, identity: CurrentIdentity) -> Any:
    """Asks for a staff role. Somebody else has to agree, who may be of operations or another
    administrator. Needs a sign-in of the last minutes, else `proof_needed`. Nobody asks for
    themselves (`not_for_yourself`)."""
    command = AskForStaff(sent.organisation_id, sent.about, sent.role, sent.reason)
    return _written(
        writes,
        identity,
        lambda uow: identity.staff_requests(uow).ask(command).id,
        lambda uow: identity.staff_requests(uow).permit_asking(),
        status_code=201,
    )


@router.get("/staff-requests", response_model=StaffRequestPageView, dependencies=AGREES)
def list_staff_requests(
    reads: SignedInReads,
    paging: Paging,
    identity: CurrentIdentity,
    status: StaffRequestStatus | None = None,
) -> Any:
    """How every staff role came about, newest first."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: identity.staff_queries(db, reads.context.now()).requests(
            actor, status, paging, now
        ),
        view=StaffRequestPageView,
    )


@router.get("/staff-requests/{request_id}", response_model=StaffRequestView, dependencies=AGREES)
def read_staff_request(request_id: UUID, reads: SignedInReads, identity: CurrentIdentity) -> Any:
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: identity.staff_queries(db, reads.context.now()).request(actor, request_id, now),
        view=StaffRequestView,
    )


@router.post(
    "/staff-requests/{request_id}/approve", response_model=StaffRequestView, dependencies=AGREES
)
@replays(Replay.rebuilt(kept_id))
def approve_staff(
    request_id: UUID, sent: StaffDecisionBody, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    """Gives the role at once to somebody who works here, and invites anybody else. Refused for
    whoever asked (`second_person_needed`) or is to get the role (`not_for_yourself`), and once the
    first person has left (`asker_left`)."""
    command = StaffDecision(request_id, sent.version)
    return _written(
        writes,
        identity,
        lambda uow: identity.staff_requests(uow).approve(command).id,
        lambda uow: identity.staff_requests(uow).permit_deciding(),
        request_id=request_id,
    )


@router.post(
    "/staff-requests/{request_id}/decline", response_model=StaffRequestView, dependencies=AGREES
)
@replays(Replay.rebuilt(kept_id))
def decline_staff(
    request_id: UUID, sent: StaffDecisionBody, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    """Whoever asked may take it back this way."""
    command = StaffDecision(request_id, sent.version)
    return _written(
        writes,
        identity,
        lambda uow: identity.staff_requests(uow).decline(command).id,
        lambda uow: identity.staff_requests(uow).permit_deciding(),
        request_id=request_id,
    )


def _written(
    writes: Writes,
    identity: Identity,
    change: Callable[[UnitOfWork], UUID],
    permit: Callable[[UnitOfWork], None],
    *,
    request_id: UUID | None = None,
    status_code: int = 200,
) -> Any:
    actor, now = writes.context.actor, writes.context.now()

    def shown(uow: UnitOfWork, changed: UUID) -> Any:
        return identity.staff_queries(uow.session, uow.context.now()).request(actor, changed, now)

    latest = None
    if request_id is not None:
        latest = Latest(
            Subject("staff_request", request_id),
            lambda db: identity.staff_queries(db, writes.context.now()).request(
                actor, request_id, now
            ),
        )
    return writes.run(
        lambda uow: shown(uow, change(uow)),
        permit=permit,
        view=StaffRequestView,
        status_code=status_code,
        latest=latest,
        reload=lambda uow, kept: shown(uow, UUID(kept["id"])),
    )


class StaffNoticeItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    kind: StaffNoticeKind = Field(
        description="`emergency_admin`: somebody on the server made this person an administrator."
        " `first_colleague`: this person brought in the first colleague alone. `many_parcels` and"
        " `many_parcels_in_a_day`: this person saw far more buyers in an hour, or in 24 hours,"
        " than the work needs. `new_approver`: two people gave this person the role of"
        " administrator or operations."
    )
    person_id: UUID
    person_name: str
    request_id: UUID | None = Field(description="In `GET /staff-requests/{id}`: who, and why.")
    created_at: datetime
    seen_by: UUID | None
    seen_by_name: str | None
    seen_at: datetime | None
    can_put_away: bool = Field(
        description="False for whoever took part in it: somebody else has to see it. Then it stays"
        " until there is a third person."
    )


class StaffNoticeView(StaffNoticeItem, ReadView):
    pass


class StaffNoticePageView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    waiting: int = Field(description="How many nobody has seen yet, up to 100, for a home page.")
    items: list[StaffNoticeItem]
    next_cursor: str | None


@router.get("/staff-teams", response_model=TeamsView, dependencies=AGREES)
def how_many_people_there_are(reads: SignedInReads, identity: CurrentIdentity) -> Any:
    """Whether each team has enough people to start with real parcels. With fewer, what two of them
    stopped or wrote down can wait for somebody who does not exist."""
    actor, now = reads.context.actor, reads.context.now()
    return reads.run(
        lambda db: {"items": identity.staff_queries(db, now).teams(actor)}, view=TeamsView
    )


@router.get("/staff-notices", response_model=StaffNoticePageView, dependencies=AGREES)
def list_staff_notices(
    reads: SignedInReads, paging: Paging, identity: CurrentIdentity, seen: bool | None = None
) -> Any:
    """What somebody else has to know, newest first. Nobody is shown what is about themselves."""
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.staff_queries(db, reads.context.now()).notices(actor, seen, paging),
        view=StaffNoticePageView,
    )


@router.post("/staff-notices/{notice_id}/seen", response_model=StaffNoticeView, dependencies=AGREES)
@replays(Replay.rebuilt(kept_id))
def see_staff_notice(
    notice_id: UUID, sent: StaffDecisionBody, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    """Puts it away for everybody, and keeps who did. `already_seen` when a colleague was first,
    `about_yourself` for whoever took part in it."""
    actor = writes.context.actor

    def shown(uow: UnitOfWork, changed: UUID) -> Any:
        return identity.staff_queries(uow.session, uow.context.now()).notice(actor, changed)

    return writes.run(
        lambda uow: shown(uow, identity.staff_notices(uow).see(notice_id, sent.version).id),
        permit=lambda uow: identity.staff_notices(uow).permit(),
        view=StaffNoticeView,
        latest=Latest(
            Subject("staff_notice", notice_id),
            lambda db: identity.staff_queries(db, writes.context.now()).notice(actor, notice_id),
        ),
        reload=lambda uow, kept: shown(uow, UUID(kept["id"])),
    )
