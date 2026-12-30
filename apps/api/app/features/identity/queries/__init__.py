from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy import ColumnElement, Select, and_, func, or_, select, true
from sqlalchemy.orm import Session as Database

from app.features.identity.domain.membership import MemberStatus
from app.features.identity.domain.organisation import (
    Decision,
    Organisation,
    OrganisationStatus,
)
from app.features.identity.domain.roles import RULES, OrganisationKind, Role, access_of, in_order
from app.features.identity.domain.session import Method
from app.features.identity.domain.session_length import length_for
from app.features.identity.domain.staff import STAFF_ROLES, roles_in_force
from app.features.identity.domain.user import UserStatus
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import Organisations, TaxIds, Tokens
from app.features.identity.queries.invitations import Invitations
from app.features.identity.tables import (
    DocumentRow,
    EmergencyContactRow,
    MemberRow,
    OrganisationDecisionRow,
    OrganisationRow,
    RoleRow,
    SessionRow,
    UserRow,
)
from app.shared.access import Permission
from app.shared.errors import NotFound, Unauthenticated
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.scope import Scope
from app.shared.secret import Secret
from app.shared.tenancy import Reach, within
from easylocker_rules import normalise_phone

MOST_SHOWN = 50
Owned = TypeVar("Owned", DocumentRow, OrganisationDecisionRow)


@dataclass(frozen=True)
class PersonDetails:
    id: UUID
    full_name: str
    phone: str | None
    email: str | None
    has_password: bool


@dataclass(frozen=True)
class OrganisationHeld:
    id: UUID
    name: str
    kind: str
    status: str
    roles: list[str]


@dataclass(frozen=True)
class Invitation:
    id: UUID
    organisation_id: UUID
    organisation_name: str
    role: str


@dataclass(frozen=True)
class SessionDetails:
    person: PersonDetails
    active_organisation_id: UUID | None
    organisations: list[OrganisationHeld]
    invitations: list[Invitation]
    permissions: list[str]
    expires_at: datetime


@dataclass(frozen=True)
class OrganisationDetails:
    id: UUID
    kind: str
    code: str
    legal_type: str
    name: str
    tax_id_masked: str | None
    country: str
    phone: str
    email: str | None
    address: str | None
    status: str
    kyc_level: int
    version: int
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class SellerDetails(OrganisationDetails):
    """What the operations team sees when it decides about a seller. The newest documents and
    decisions, up to MOST_SHOWN of each."""

    documents: list[DocumentRow]
    decisions: list[OrganisationDecisionRow]


@dataclass(frozen=True)
class MemberDetails:
    id: UUID
    user_id: UUID
    full_name: str
    phone: str | None
    role: str
    status: str
    version: int
    created_at: datetime
    invitation_ends_at: datetime | None


@dataclass(frozen=True)
class MemberPage:
    items: list[MemberDetails]
    next_cursor: str | None


def _fresh(statement: Select[Any]) -> Select[Any]:
    """Reads the rows again when this transaction has just changed them."""
    return statement.execution_options(populate_existing=True)


class IdentityQueries:
    def __init__(
        self,
        database: Database,
        organisations: Organisations,
        tax_ids: TaxIds,
        tokens: Tokens,
        policy: IdentityPolicy,
        invitations: Invitations,
    ) -> None:
        self._database = database
        self._invitations = invitations
        self._organisations = organisations
        self._tax_ids = tax_ids
        self._tokens = tokens
        self._policy = policy

    def session(self, actor: Actor, token: Secret) -> SessionDetails:
        """Reads the session's own organisation again, because this also answers a switch, which
        the actor of the request does not show yet."""
        mine = SessionRow.token_hash == self._tokens.hash(token)
        session = self._database.scalars(
            _fresh(within(select(SessionRow), SessionRow, mine))
        ).one_or_none()
        if session is None or session.user_id != actor.id:
            raise Unauthenticated
        person = self._database.scalars(
            _fresh(within(select(UserRow), UserRow, UserRow.id == session.user_id))
        ).one()
        held, invitations = self._belongings(session.user_id)
        active = next((item for item in held if item.id == session.organisation_id), None)
        return SessionDetails(
            person=PersonDetails(
                person.id,
                person.full_name,
                person.phone,
                person.email,
                person.password_hash is not None,
            ),
            active_organisation_id=active.id if active else None,
            organisations=held,
            invitations=invitations,
            permissions=sorted(_permissions(active, Method(session.method))),
            expires_at=min(
                session.expires_at,
                session.created_at + length_for(_roles(active, Method(session.method))),
            ),
        )

    def _belongings(self, user_id: UUID) -> tuple[list[OrganisationHeld], list[Invitation]]:
        mine = MemberRow.user_id == user_id
        statement = (
            select(MemberRow.id, MemberRow.status, RoleRow.key, OrganisationRow)
            .join(RoleRow, RoleRow.id == MemberRow.role_id)
            .join(OrganisationRow, OrganisationRow.id == MemberRow.organisation_id)
            .where(
                or_(
                    MemberRow.status == MemberStatus.ACTIVE.value,
                    and_(
                        MemberRow.status == MemberStatus.INVITED.value,
                        MemberRow.updated_at > self._invitations.given_after,
                    ),
                ),
                OrganisationRow.status != OrganisationStatus.CLOSED.value,
            )
            .order_by(OrganisationRow.name, OrganisationRow.id)
        )
        rows = self._database.execute(
            within(within(statement, MemberRow, mine), OrganisationRow, mine)
        ).all()
        organisations: dict[UUID, OrganisationRow] = {}
        roles: dict[UUID, set[Role]] = {}
        invitations = []
        for member_id, status, role, organisation in rows:
            if status == MemberStatus.INVITED.value:
                invitations.append(Invitation(member_id, organisation.id, organisation.name, role))
                continue
            organisations[organisation.id] = organisation
            roles.setdefault(organisation.id, set()).add(Role(role))
        held = [
            OrganisationHeld(
                item.id,
                item.name,
                item.kind,
                item.status,
                [role.value for role in in_order(roles[item.id])],
            )
            for item in organisations.values()
        ]
        return held, invitations

    def organisation(self, actor: Actor, organisation_id: UUID) -> OrganisationDetails:
        return self._described(self._policy.read_organisation(actor), organisation_id)

    def organisation_registered_by(
        self, actor: Actor, organisation_id: UUID
    ) -> OrganisationDetails:
        """For the answer to registering, whose sender may not act for the organisation yet."""
        if not self._policy.registers_for_others(actor):
            self._refuse_unless_member(actor, organisation_id)
        return self._described(Scope.organisation(organisation_id), organisation_id)

    def _refuse_unless_member(self, actor: Actor, organisation_id: UUID) -> None:
        mine = (MemberRow.user_id == actor.id) & (MemberRow.status == MemberStatus.ACTIVE.value)
        statement = within(select(MemberRow.id), MemberRow, mine)
        found = statement.where(MemberRow.organisation_id == organisation_id).limit(1)
        if self._database.scalar(found) is None:
            raise NotFound("Organisation not found.")

    def _described(self, scope: Scope, organisation_id: UUID) -> OrganisationDetails:
        found = self._organisations.find(scope, organisation_id)
        if found is None:
            raise NotFound("Organisation not found.")
        return self._details(found)

    def _details(self, found: Organisation) -> OrganisationDetails:
        masked = self._tax_ids.masked(found.id, found.tax_id) if found.tax_id else None
        return OrganisationDetails(
            id=found.id,
            kind=found.kind.value,
            code=found.code,
            legal_type=found.legal_type.value,
            name=found.name,
            tax_id_masked=masked,
            country=found.country,
            phone=found.phone,
            email=found.email,
            address=found.address,
            status=found.status.value,
            kyc_level=found.kyc_level,
            version=found.version,
            created_at=found.created_at,
            updated_at=found.updated_at,
        )

    def sellers(
        self, actor: Actor, status: OrganisationStatus, request: PageRequest
    ) -> Page[OrganisationRow]:
        """Oldest first, so that whoever has waited longest is seen first."""
        scope = self._policy.review_sellers(actor)
        statement = select(OrganisationRow).where(
            OrganisationRow.kind == OrganisationKind.SELLER.value,
            OrganisationRow.status == status.value,
        )
        return fetch_page(
            self._database,
            within(statement, OrganisationRow, scope),
            request,
            created_at=OrganisationRow.created_at,
            row_id=OrganisationRow.id,
            oldest_first=True,
        )

    def seller(self, actor: Actor, organisation_id: UUID) -> SellerDetails:
        found = self._organisations.find(self._policy.review_sellers(actor), organisation_id)
        if found is None or found.kind is not OrganisationKind.SELLER:
            raise NotFound("Seller not found.")
        return SellerDetails(
            **vars(self._details(found)),
            documents=self._newest_of(DocumentRow, organisation_id),
            decisions=self._newest_of(OrganisationDecisionRow, organisation_id),
        )

    def document(self, actor: Actor, organisation_id: UUID, document_id: UUID) -> DocumentRow:
        self._policy.review_sellers(actor)
        found = select(DocumentRow).where(DocumentRow.id == document_id)
        mine = within(found, DocumentRow, Scope.organisation(organisation_id))
        row: DocumentRow | None = self._database.scalars(_fresh(mine)).one_or_none()
        if row is None:
            raise NotFound("Document not found.")
        return row

    def _newest_of(self, table: type[Owned], organisation_id: UUID) -> list[Owned]:
        mine = within(select(table), table, Scope.organisation(organisation_id))
        newest = mine.order_by(table.created_at.desc(), table.id.desc()).limit(MOST_SHOWN)
        return list(self._database.scalars(_fresh(newest)))

    def members(self, actor: Actor, organisation_id: UUID, request: PageRequest) -> MemberPage:
        scope = self._policy.read_members(actor)
        if self._organisations.find(scope, organisation_id) is None:
            raise NotFound("Organisation not found.")
        page = fetch_page(
            self._database,
            within(
                select(MemberRow).where(
                    MemberRow.organisation_id == organisation_id,
                    MemberRow.status != MemberStatus.REMOVED.value,
                ),
                MemberRow,
                scope,
            ),
            request,
            created_at=MemberRow.created_at,
            row_id=MemberRow.id,
        )
        return MemberPage(self._described_members(page.items), page.next_cursor)

    def member(self, actor: Actor, organisation_id: UUID, member_id: UUID) -> MemberDetails:
        return self._one_member(self._policy.read_members(actor), organisation_id, member_id)

    def own_membership(self, actor: Actor, member_id: UUID) -> MemberDetails:
        return self._one_member(MemberRow.user_id == actor.id, None, member_id)

    def _one_member(
        self, reach: Reach, organisation_id: UUID | None, member_id: UUID
    ) -> MemberDetails:
        statement = within(select(MemberRow).where(MemberRow.id == member_id), MemberRow, reach)
        if organisation_id is not None:
            statement = statement.where(MemberRow.organisation_id == organisation_id)
        row = self._database.scalars(_fresh(statement)).one_or_none()
        if row is None:
            raise NotFound("Member not found.")
        return self._described_members([row])[0]

    def _described_members(self, rows: Sequence[MemberRow]) -> list[MemberDetails]:
        """Someone who has not accepted is shown as the inviter typed them, not as we know them."""
        roles = {row.id: row.key for row in self._database.scalars(select(RoleRow))}
        wanted = {row.user_id for row in rows if row.invited_name is None}
        people = {
            user.id: user
            for user in self._database.scalars(
                within(select(UserRow), UserRow, UserRow.id.in_(wanted))
            )
        }
        described = []
        for row in rows:
            person = people.get(row.user_id)
            described.append(
                MemberDetails(
                    id=row.id,
                    user_id=row.user_id,
                    full_name=person.full_name if person else row.invited_name or "",
                    phone=person.phone if person else row.invited_phone,
                    role=roles[row.role_id],
                    status=row.status,
                    version=row.version,
                    created_at=row.created_at,
                    invitation_ends_at=self._invitations.end_of(row),
                )
            )
        return described


def _roles(active: OrganisationHeld | None, method: Method) -> frozenset[Role]:
    return roles_in_force([Role(role) for role in active.roles] if active else [], method)


def _permissions(active: OrganisationHeld | None, method: Method) -> set[Permission]:
    if active is None:
        return set()
    return set(access_of(_roles(active, method), OrganisationKind(active.kind)).permissions)


def organisation_names(database: Database, organisations: Collection[UUID]) -> dict[UUID, str]:
    wanted = OrganisationRow.id.in_(organisations)
    statement = within(select(OrganisationRow.id, OrganisationRow.name), OrganisationRow, wanted)
    return {found: name for found, name in database.execute(statement)}


def staff_hold(database: Database, people: Collection[UUID], permission: Permission) -> bool:
    """Whether every one of these people is staff of the platform now and has the permission. For
    work that goes on after they signed in and out again."""
    roles = [role.value for role in STAFF_ROLES if permission in RULES[role].permissions]
    here = and_(MemberRow.user_id.in_(people), MemberRow.status == MemberStatus.ACTIVE.value)
    statement = (
        select(func.count(func.distinct(MemberRow.user_id)))
        .join(RoleRow, RoleRow.id == MemberRow.role_id)
        .join(UserRow, UserRow.id == MemberRow.user_id)
        .where(RoleRow.key.in_(roles), UserRow.status != UserStatus.DISABLED.value)
    )
    held: int | None = database.scalar(within(within(statement, MemberRow, here), UserRow, here))
    return held == len(set(people))


def sellers_and_numbers_of(
    database: Database, people: Collection[UUID]
) -> tuple[frozenset[UUID], frozenset[str]]:
    """The sellers they work or worked for, and every number we know them by, also the one of
    whoever they asked us to call for them."""
    member, theirs = MemberRow, MemberRow.user_id.in_(people)
    memberships = database.execute(
        within(
            select(member.organisation_id, member.organisation_kind, member.invited_phone),
            member,
            theirs,
        )
    ).all()
    own = UserRow.id.in_(people)
    numbers = set(database.scalars(within(select(UserRow.phone), UserRow, own)))
    contact = EmergencyContactRow
    asked = contact.user_id.in_(people)
    numbers |= set(database.scalars(within(select(contact.phone), contact, asked)))
    numbers |= {phone for _, _, phone in memberships}
    sellers = {
        organisation_id
        for organisation_id, kind, _ in memberships
        if kind == OrganisationKind.SELLER.value
    }
    return frozenset(sellers), frozenset(number for number in numbers if number)


AT_A_PLACE = (Role.POINT_STAFF,)
AT_A_SELLER = (Role.SELLER_ADMIN, Role.SELLER_STAFF)


def staff_of_place(database: Database, organisations: Collection[UUID]) -> list[UUID]:
    """Everybody who works at the shops of these hosts."""
    theirs = MemberRow.organisation_id.in_(organisations)
    return _working(database, MemberRow.user_id, theirs, AT_A_PLACE)


def staff_of_seller(database: Database, organisation_id: UUID) -> list[UUID]:
    """Everybody who books for this seller."""
    theirs = MemberRow.organisation_id == organisation_id
    return _working(database, MemberRow.user_id, theirs, AT_A_SELLER)


def works_at_places_of(database: Database, person_id: UUID) -> list[UUID]:
    """The hosts whose shops this person works at."""
    theirs = MemberRow.user_id == person_id
    return _working(database, MemberRow.organisation_id, theirs, AT_A_PLACE)


def works_for_sellers(database: Database, person_id: UUID) -> list[UUID]:
    """The sellers this person books for."""
    theirs = MemberRow.user_id == person_id
    return _working(database, MemberRow.organisation_id, theirs, AT_A_SELLER)


def _working(
    database: Database, wanted: Any, whose: ColumnElement[bool], roles: Collection[Role]
) -> list[UUID]:
    works_there = and_(
        whose,
        MemberRow.status == MemberStatus.ACTIVE.value,
        RoleRow.key.in_([role.value for role in roles]),
    )
    statement = select(wanted).distinct().join(RoleRow, RoleRow.id == MemberRow.role_id)
    return list(database.scalars(within(statement.where(works_there), MemberRow, whose)))


def staff_names(database: Database, people: Collection[UUID]) -> Mapping[UUID, str]:
    """For their colleagues, also of somebody who has left."""
    wanted = UserRow.id.in_(people)
    found = database.execute(within(select(UserRow.id, UserRow.full_name), UserRow, wanted))
    return {person_id: name for person_id, name in found}


def staff_who_may(database: Database, permission: Permission) -> dict[UUID, str]:
    """Our own people who have it now, with their names."""
    roles = [role.value for role in STAFF_ROLES if permission in RULES[role].permissions]
    statement = (
        select(MemberRow.user_id, UserRow.full_name)
        .join(UserRow, UserRow.id == MemberRow.user_id)
        .join(RoleRow, RoleRow.id == MemberRow.role_id)
        .where(RoleRow.key.in_(roles))
    )
    active = MemberRow.status == MemberStatus.ACTIVE.value
    found = database.execute(within(within(statement, MemberRow, active), UserRow, true()))
    return {person_id: name for person_id, name in found}


def holders_of_staff_role(database: Database, roles: Collection[Role]) -> list[UUID]:
    statement = (
        select(MemberRow.user_id)
        .join(RoleRow, RoleRow.id == MemberRow.role_id)
        .where(RoleRow.key.in_([role.value for role in roles]))
        .distinct()
    )
    active = MemberRow.status == MemberStatus.ACTIVE.value
    return list(database.scalars(within(statement, MemberRow, active)))


def holders_of(database: Database, organisation_id: UUID, permission: Permission) -> list[UUID]:
    """The people who have the permission through a role in this organisation now, the longest
    membership first."""
    roles = [role.value for role in Role if permission in RULES[role].permissions]
    statement = (
        select(MemberRow.user_id)
        .join(RoleRow, RoleRow.id == MemberRow.role_id)
        .where(RoleRow.key.in_(roles), MemberRow.status == MemberStatus.ACTIVE.value)
        .order_by(MemberRow.created_at, MemberRow.id)
    )
    found = database.scalars(within(statement, MemberRow, Scope.organisation(organisation_id)))
    return list(dict.fromkeys(found))


def phones_of_people(database: Database, people: Collection[UUID]) -> list[str]:
    row = UserRow
    found = within(select(row.phone), row, and_(row.id.in_(people), row.phone.is_not(None)))
    return [phone for phone in database.scalars(found) if phone is not None]


def works_with_parcels(database: Database, phone: str, seller_id: UUID) -> bool:
    """Whether the number is that of somebody who works for us, for a carrier or in a shop, or for
    this seller. The seller's own number counts as well."""
    others = OrganisationRow.kind != OrganisationKind.SELLER.value
    statement = (
        select(MemberRow.id)
        .join(UserRow, UserRow.id == MemberRow.user_id)
        .join(OrganisationRow, OrganisationRow.id == MemberRow.organisation_id)
        .where(MemberRow.status == MemberStatus.ACTIVE.value)
    )
    theirs = within(statement, UserRow, UserRow.phone == phone)
    reach = or_(others, OrganisationRow.id == seller_id)
    works = within(within(theirs, OrganisationRow, reach), MemberRow, true())
    if database.scalar(works.limit(1)) is not None:
        return True
    is_seller = and_(OrganisationRow.id == seller_id, OrganisationRow.phone == phone)
    own = within(select(OrganisationRow.id), OrganisationRow, is_seller)
    return database.scalar(own) is not None


def rides_for(database: Database, user_id: UUID) -> list[UUID]:
    """The active organisations where this person is a rider now, the longest membership first."""
    statement = (
        select(MemberRow.organisation_id)
        .join(OrganisationRow, OrganisationRow.id == MemberRow.organisation_id)
        .join(RoleRow, RoleRow.id == MemberRow.role_id)
        .where(RoleRow.key == Role.RIDER.value, MemberRow.status == MemberStatus.ACTIVE.value)
        .order_by(MemberRow.created_at, MemberRow.id)
    )
    active = OrganisationRow.status == OrganisationStatus.ACTIVE.value
    mine = within(statement, OrganisationRow, active)
    return list(database.scalars(within(mine, MemberRow, MemberRow.user_id == user_id)))


def organisation_status(database: Database, organisation_id: UUID) -> str | None:
    """Holds the organisation's row until the transaction ends, so a suspension either comes
    first and is seen here, or waits for this work to finish."""
    mine = OrganisationRow.id == organisation_id
    statement = within(select(OrganisationRow.status), OrganisationRow, mine)
    found: str | None = database.scalar(statement.with_for_update(read=True))
    return found


def stopped_organisations() -> Select[tuple[UUID]]:
    """The organisations that nothing new may be planned with, to use inside another query."""
    stopped = OrganisationRow.status.in_(
        [OrganisationStatus.SUSPENDED.value, OrganisationStatus.CLOSED.value]
    )
    return within(select(OrganisationRow.id), OrganisationRow, stopped)


@dataclass(frozen=True)
class SellerStanding:
    """active_since is when the seller was approved, or last reinstated. None unless it is
    active, and for one that was never decided on."""

    active_since: datetime | None


def seller_standing(database: Database, organisation_id: UUID) -> SellerStanding | None:
    mine = and_(
        OrganisationRow.id == organisation_id,
        OrganisationRow.kind == OrganisationKind.SELLER.value,
    )
    status = database.scalar(within(select(OrganisationRow.status), OrganisationRow, mine))
    if status is None:
        return None
    allowed = and_(
        OrganisationDecisionRow.organisation_id == organisation_id,
        OrganisationDecisionRow.decision.in_([Decision.APPROVED.value, Decision.REINSTATED.value]),
    )
    newest = select(func.max(OrganisationDecisionRow.created_at))
    since = database.scalar(within(newest, OrganisationDecisionRow, allowed))
    return SellerStanding(since if status == OrganisationStatus.ACTIVE.value else None)


@dataclass(frozen=True)
class ContactCard:
    name: str = field(repr=False)
    phone: str | None = field(repr=False)


def person_card(database: Database, user_id: UUID) -> ContactCard | None:
    found = database.execute(
        within(select(UserRow.full_name, UserRow.phone), UserRow, UserRow.id == user_id)
    ).one_or_none()
    return ContactCard(found.full_name, found.phone) if found else None


def organisation_card(database: Database, organisation_id: UUID) -> ContactCard | None:
    row = OrganisationRow
    found = database.execute(
        within(select(row.name, row.phone), row, row.id == organisation_id)
    ).one_or_none()
    return ContactCard(found.name, found.phone) if found else None


def rider_with_phone(
    database: Database, organisation_id: UUID, phone: str
) -> tuple[UUID, str] | None:
    """Only a rider who works for this organisation now."""
    number = normalise_phone(phone, "KE")
    if number is None:
        return None
    mine = within(select(UserRow.id, UserRow.full_name), UserRow, UserRow.phone == number)
    found = database.execute(mine).one_or_none()
    if found is None:
        return None
    riders = (
        select(MemberRow.id)
        .join(RoleRow, RoleRow.id == MemberRow.role_id)
        .where(
            RoleRow.key == Role.RIDER.value,
            MemberRow.status == MemberStatus.ACTIVE.value,
            MemberRow.user_id == found.id,
        )
    )
    works_here = within(riders, MemberRow, Scope.organisation(organisation_id))
    if database.scalar(works_here.limit(1)) is None:
        return None
    return found.id, found.full_name
