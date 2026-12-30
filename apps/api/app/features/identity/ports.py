from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.features.identity.domain.document import Document, StoredObject
from app.features.identity.domain.emergency import NamedPerson
from app.features.identity.domain.login_code import LoginCode
from app.features.identity.domain.membership import Membership
from app.features.identity.domain.notices import Notice
from app.features.identity.domain.organisation import Decision, Organisation, SealedTaxId
from app.features.identity.domain.roles import Role
from app.features.identity.domain.session import Session
from app.features.identity.domain.staff_notice import StaffNotice, StaffNoticeKind
from app.features.identity.domain.staff_request import (
    NewColleague,
    PresentRole,
    StaffRequest,
)
from app.features.identity.domain.user import User
from app.shared.scope import Scope
from app.shared.secret import Secret


class EmergencyContacts(Protocol):
    def set(self, user_id: UUID, contact: NamedPerson | None, now: datetime) -> None: ...

    def of(self, user_id: UUID) -> NamedPerson | None: ...


class Users(Protocol):
    def by_id_locked(self, user_id: UUID) -> User | None: ...

    def hold(self, user_id: UUID) -> None:
        """Lets one change to where this person belongs run at a time. Take it before the lock of
        an organisation or a membership, as signing in does."""

    def by_email_locked(self, email: str) -> User | None: ...

    def by_phone_locked(self, phone: str) -> User | None: ...

    def id_of_phone(self, phone: str) -> UUID | None: ...

    def add(self, user: User) -> None: ...

    def add_unless_phone_known(self, user: User) -> UUID:
        """The id of the account with this phone: the given one, or the one that was there."""

    def has_password(self, user_id: UUID) -> bool: ...

    def save_sign_in(self, user: User) -> None:
        """Saves the time and hash. Hold the row's lock. It does not move the version: these are
        not edits, and must not make someone's open form stale."""

    def save_unless_email_taken(self, user: User, expected_version: int) -> bool:
        """Saves nothing, and says so, when another account has the email."""


class SignInLookups(Protocol):
    """Short reads made before a sign-in's transaction opens. They hold no lock."""

    def password_hash(self, email: str) -> str | None: ...

    def signed_in_before(self, contact: str, neighbourhood: str) -> bool:
        """Whether the account with this email or phone signed in from here in recent months."""


class Sessions(Protocol):
    def add(self, session: Session) -> None: ...

    def by_id_locked(self, session_id: UUID) -> Session | None: ...

    def by_token_locked(self, token_hash: bytes) -> Session | None: ...

    def save(self, session: Session) -> None: ...

    def revoke_all(self, user_id: UUID, now: datetime) -> int: ...


class LoginCodes(Protocol):
    def live_locked(self, user_id: UUID) -> LoginCode | None:
        """The one code that was not used or replaced. It may have expired."""

    def queue_for(self, phone: str) -> None:
        """Lets one try for a number run at a time, whether or not the number has an account."""

    def wrong_tries_since(self, user_id: UUID, moment: datetime) -> int: ...

    def add(self, code: LoginCode) -> None: ...

    def save(self, code: LoginCode) -> None: ...


class Organisations(Protocol):
    def has_operator(self) -> bool: ...

    def operator_locked(self) -> Organisation | None: ...

    def add(self, organisation: Organisation) -> None: ...

    def find(self, scope: Scope, organisation_id: UUID) -> Organisation | None: ...

    def find_locked(self, scope: Scope, organisation_id: UUID) -> Organisation | None: ...

    def save(self, scope: Scope, organisation: Organisation, expected_version: int) -> None: ...

    def save_unless_tax_id_held(
        self, scope: Scope, organisation: Organisation, expected_version: int
    ) -> bool:
        """False, with nothing changed, when another checked organisation of the same kind, legal
        type and country has this tax number."""

    def tax_id_is_claimed_elsewhere(self, organisation: Organisation) -> bool:
        """Whether an organisation of the same kind, legal type and country gave this number."""


@dataclass(frozen=True)
class RecordedDecision:
    id: UUID
    organisation_id: UUID
    organisation_version: int
    decision: Decision
    reason: str = field(repr=False)
    decided_by: UUID
    created_at: datetime


class DecisionLog(Protocol):
    def add(self, decision: RecordedDecision) -> None:
        """The rows can never be changed or removed."""


class Documents(Protocol):
    def add(self, document: Document) -> None: ...

    def find_locked(self, organisation_id: UUID, document_id: UUID) -> Document | None: ...

    def save(self, document: Document, expected_version: int) -> None: ...


class DocumentStore(Protocol):
    """Where the files are. The adapter needs a timeout; a store that is down raises
    Unavailable."""

    def describe(self, object_key: str) -> StoredObject | None:
        """What was received under this key. None when nothing was."""


class Memberships(Protocol):
    def add(self, membership: Membership) -> None: ...

    def find_locked(
        self, scope: Scope, organisation_id: UUID, member_id: UUID
    ) -> Membership | None: ...

    def of_person(self, organisation_id: UUID, user_id: UUID) -> list[Membership]: ...

    def invitation_locked(self, user_id: UUID, member_id: UUID) -> Membership | None: ...

    def first_organisation_of(self, user_id: UUID) -> UUID | None: ...

    def is_active_in(self, user_id: UUID, organisation_id: UUID) -> bool: ...

    def roles_of(self, user_id: UUID) -> Collection[Role]:
        """Every role the person holds now, in any organisation."""

    def is_staff(self, user_id: UUID) -> bool:
        """Whether the person holds a staff role of the operator."""

    def names_outside(self, user_id: UUID) -> Sequence[str]:
        """The organisations the person belongs to now, besides the operator."""

    def person_of(self, scope: Scope, organisation_id: UUID, member_id: UUID) -> UUID | None:
        """Whose membership it is. It takes no lock, so that the person can be locked first."""

    def had_another_approver(self, organisation_id: UUID, besides: UUID) -> bool:
        """Whether anybody else ever held, or is invited to, a role that can approve a colleague."""

    def holders_of(self, organisation_id: UUID, role: Role, *, besides: UUID | None = None) -> int:
        """How many people hold the role. The caller holds the organisation's lock."""

    def active_holders(self, organisation_id: UUID, role: Role) -> Sequence[UUID]:
        """Who they are."""

    def save(self, membership: Membership, expected_version: int) -> None: ...


class StaffRequests(Protocol):
    """Every read locks the row until the transaction ends."""

    def add(self, request: StaffRequest) -> None:
        """Raises Conflict when someone else just asked about the same person."""

    def find_locked(self, scope: Scope, request_id: UUID) -> StaffRequest | None: ...

    def open_about(
        self, organisation_id: UUID, about: NewColleague | PresentRole
    ) -> StaffRequest | None: ...

    def last_given(self, member_id: UUID, role: Role) -> StaffRequest | None:
        """How this role was given to this member the last time: by two people, or on record as
        given without a second."""

    def save(self, request: StaffRequest, expected_version: int) -> None: ...


class StaffNotices(Protocol):
    def add(self, notice: StaffNotice) -> None: ...

    def find_locked(self, notice_id: UUID) -> StaffNotice | None: ...

    def was_told(self, kind: StaffNoticeKind, person_id: UUID, since: datetime) -> bool:
        """Whether there was one of this kind about the person after that moment."""

    def save(self, notice: StaffNotice, expected_version: int) -> None: ...


class StaffRules(Protocol):
    def fresh_for(self, now: datetime) -> timedelta: ...

    def request_valid_for(self, now: datetime) -> timedelta: ...

    def still_manages(self, person_id: UUID) -> bool:
        """Whether this person may still ask for staff roles."""

    def still_approves(self, person_id: UUID) -> bool:
        """Whether this person may still be the second of two for a staff role."""

    def invitation_valid_for(self, now: datetime) -> timedelta: ...


class Passwords(Protocol):
    def hash(self, password: Secret) -> str: ...

    def matches(self, password_hash: str | None, password: Secret) -> bool:
        """Takes as long without a hash as with one."""

    def is_outdated(self, password_hash: str) -> bool: ...


class Tokens(Protocol):
    def new(self) -> tuple[Secret, bytes]:
        """A session token, and the hash to store."""

    def hash(self, token: Secret) -> bytes: ...


class Codes(Protocol):
    def new(self, code_id: UUID, user_id: UUID) -> Secret:
        """The digits follow from the key and from an id that nobody else knows, so the same code
        can be sent once more and is never stored."""

    def sign(self, code_id: UUID, user_id: UUID, code: Secret) -> bytes: ...

    def matches(self, stored: LoginCode, code: Secret) -> bool: ...


class OrganisationCodes(Protocol):
    def new(self) -> str: ...


@dataclass(frozen=True)
class TaxId:
    kind: str
    value: Secret


class TaxIds(Protocol):
    def seal(self, organisation_id: UUID, country: str, tax_id: TaxId) -> SealedTaxId: ...

    def masked(self, organisation_id: UUID, sealed: SealedTaxId) -> str: ...


class SignInLog(Protocol):
    def refused(self, method: str, cause: str, user_id: UUID | None = None) -> None:
        """For support. The person who tried is never told the cause."""


@dataclass(frozen=True)
class SignInCode:
    id: UUID
    phone: Secret
    code: Secret
    valid_for: timedelta


class CodeSender(Protocol):
    """Joins a transaction and sends after it. The code is made at the moment of sending, by
    whoever sends it."""

    def code_asked(self, user_id: UUID, requested_at: datetime, *, event_id: UUID) -> None: ...


class NoticeSender(Protocol):
    def notice_due(self, user_id: UUID, notice: Notice, *, event_id: UUID) -> None: ...
