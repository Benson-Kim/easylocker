from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.features.identity.commands.account import SetPasswordSignIn
from app.features.identity.domain.contact import email_address
from app.features.identity.domain.emergency import NamedPerson
from app.features.identity.domain.organisation import OrganisationStatus
from app.features.identity.domain.roles import OrganisationKind, Role
from app.features.identity.router.members import MemberView
from app.features.identity.router.shared import (
    CurrentIdentity,
    Email,
    OwnToken,
    Password,
    Throttle,
    kept_id,
)
from app.features.identity.wiring import Identity
from app.shared.access import Permission
from app.shared.http.access import for_anyone_signed_in
from app.shared.http.dependencies import RequestModel
from app.shared.http.reads import SignedInReads
from app.shared.http.views import ReadView
from app.shared.http.writes import Replay, SignedInWrites, Writes, replays
from app.shared.outcomes import Refused
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork

router = APIRouter(tags=["account"], dependencies=[for_anyone_signed_in()])


class _Part(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PersonView(_Part):
    id: UUID
    full_name: str
    phone: str | None
    email: str | None
    has_password: bool


class HeldOrganisationView(_Part):
    id: UUID
    name: str
    kind: OrganisationKind
    status: OrganisationStatus
    roles: list[Role] = Field(description="Every role the person holds there.")


class InvitationView(_Part):
    id: UUID
    organisation_id: UUID
    organisation_name: str
    role: Role


class SessionView(ReadView):
    model_config = ConfigDict(from_attributes=True)

    person: PersonView
    active_organisation_id: UUID | None
    organisations: list[HeldOrganisationView]
    invitations: list[InvitationView]
    permissions: list[Permission] = Field(
        description="What the person may do in the active organisation. Build menus from this."
    )
    expires_at: datetime


class OrganisationChoice(RequestModel):
    organisation_id: UUID


class NewPasswordSignIn(RequestModel):
    email: Email
    new_password: Password
    current_password: Password | None = Field(
        None,
        description=(
            "Not needed within 15 minutes of signing in with a code. Platform staff always need it."
        ),
    )


class SignInsEnded(BaseModel):
    sign_ins_ended: int


def _permit(identity: Identity) -> Any:
    return lambda uow: identity.account(uow).permit()


@router.get("/session", response_model=SessionView)
def read_session(reads: SignedInReads, identity: CurrentIdentity, token: OwnToken) -> Any:
    actor = reads.context.actor
    return reads.run(
        lambda db: identity.queries(db, reads.context.now()).session(actor, token), view=SessionView
    )


@router.put("/session/organisation", response_model=SessionView)
@replays(Replay.rebuilt(lambda _: {}))
def switch_organisation(
    sent: OrganisationChoice, writes: SignedInWrites, identity: CurrentIdentity, token: OwnToken
) -> Any:
    def now_shown(uow: UnitOfWork) -> Any:
        return identity.queries(uow.session, uow.context.now()).session(uow.context.actor, token)

    def work(uow: UnitOfWork) -> Any:
        identity.account(uow).switch_organisation(token, sent.organisation_id)
        return now_shown(uow)

    return writes.run(
        work,
        permit=_permit(identity),
        view=SessionView,
        reload=lambda uow, _: now_shown(uow),
    )


@router.post("/session/sign-out", response_model=SignInsEnded)
def sign_out(writes: SignedInWrites, identity: CurrentIdentity, token: OwnToken) -> Any:
    return writes.run(
        lambda uow: {"sign_ins_ended": identity.account(uow).sign_out(token)},
        permit=_permit(identity),
        view=SignInsEnded,
    )


@router.post("/session/sign-out-everywhere", response_model=SignInsEnded)
def sign_out_everywhere(writes: SignedInWrites, identity: CurrentIdentity) -> Any:
    return writes.run(
        lambda uow: {"sign_ins_ended": identity.account(uow).sign_out_everywhere()},
        permit=_permit(identity),
        view=SignInsEnded,
    )


@router.put("/account/password-sign-in", response_model=SignInsEnded)
def set_password_sign_in(
    sent: NewPasswordSignIn,
    writes: SignedInWrites,
    identity: CurrentIdentity,
    token: OwnToken,
    throttle: Throttle,
) -> Any:
    """Every sign-in ends, this one included. Sign in again with the new password. The answer is
    the same when the email belongs to another account: a message to the person's phone tells."""
    current = sent.current_password
    throttle.password_change(str(writes.context.actor.id))
    command = SetPasswordSignIn(
        email_address(sent.email),
        Secret(sent.new_password.get_secret_value()),
        Secret(current.get_secret_value()) if current is not None else None,
    )

    def work(uow: UnitOfWork) -> Any:
        ended = identity.account(uow).set_password_sign_in(token, command)
        return ended if isinstance(ended, Refused) else {"sign_ins_ended": ended}

    return writes.run(work, permit=_permit(identity), view=SignInsEnded)


@router.post("/invitations/{invitation_id}/accept", response_model=MemberView)
@replays(Replay.rebuilt(kept_id))
def accept_invitation(
    invitation_id: UUID, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    return _answer(invitation_id, writes, identity, accepted=True)


@router.post("/invitations/{invitation_id}/decline", response_model=MemberView)
@replays(Replay.rebuilt(kept_id))
def decline_invitation(
    invitation_id: UUID, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    return _answer(invitation_id, writes, identity, accepted=False)


def _answer(member_id: UUID, writes: Writes, identity: Identity, *, accepted: bool) -> Any:
    def shown(uow: UnitOfWork) -> Any:
        return identity.queries(uow.session, uow.context.now()).own_membership(
            uow.context.actor, member_id
        )

    def work(uow: UnitOfWork) -> Any:
        identity.members(uow).answer_invitation(member_id, accepted=accepted)
        return shown(uow)

    return writes.run(
        work,
        permit=lambda uow: identity.members(uow).permit_answering(),
        view=MemberView,
        reload=lambda uow, _: shown(uow),
    )


class EmergencyContact(RequestModel):
    name: Annotated[str, Field(min_length=1, max_length=120)]
    phone: Annotated[str, Field(min_length=1, max_length=30)]


class EmergencyContactChange(RequestModel):
    contact: EmergencyContact | None = Field(description="Null takes it back.")


class EmergencyContactView(ReadView):
    """What the person typed about somebody else. Nobody but them sees it here."""

    name: str | None
    phone: str | None


def _contact(found: Any) -> dict[str, Any]:
    return {"name": found.name if found else None, "phone": found.phone if found else None}


@router.get("/account/emergency-contact", response_model=EmergencyContactView)
def read_emergency_contact(reads: SignedInReads, identity: CurrentIdentity) -> Any:
    return reads.run_recorded(
        lambda uow: _contact(identity.naming_somebody(uow).own()), view=EmergencyContactView
    )


@router.put("/account/emergency-contact", response_model=EmergencyContactView)
@replays(Replay.rebuilt(lambda _: {}))
def set_emergency_contact(
    sent: EmergencyContactChange, writes: SignedInWrites, identity: CurrentIdentity
) -> Any:
    """Whom we call when you fall silent at work and do not answer. It is used for nothing else,
    and only shown to who looks for you then. Tell them that you named them."""
    contact = NamedPerson(sent.contact.name, sent.contact.phone) if sent.contact else None

    def work(uow: UnitOfWork) -> Any:
        naming = identity.naming_somebody(uow)
        naming.name(contact)
        return _contact(naming.own())

    return writes.run(
        work,
        permit=lambda uow: identity.naming_somebody(uow).permit(),
        view=EmergencyContactView,
        reload=lambda uow, _: _contact(identity.naming_somebody(uow).own()),
    )
