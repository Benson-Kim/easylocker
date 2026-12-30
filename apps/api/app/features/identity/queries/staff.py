"""What administrators and operations see of the people who work for the platform."""

from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Generic, TypeVar
from uuid import UUID

from sqlalchemy import ColumnElement, Select, and_, func, not_, or_, select, true
from sqlalchemy.orm import Session as Database

from app.features.identity.domain.membership import MemberStatus
from app.features.identity.domain.organisation import OrganisationStatus
from app.features.identity.domain.roles import ADMINISTRATORS, OrganisationKind, Role, in_order
from app.features.identity.domain.staff import KEPT_APART, STAFF_ROLES
from app.features.identity.domain.staff_request import StaffRequestStatus
from app.features.identity.domain.teams import ROLE_OF, TeamSize
from app.features.identity.policy import IdentityPolicy
from app.features.identity.queries.invitations import Invitations
from app.features.identity.tables import (
    MemberRow,
    OrganisationRow,
    RoleRow,
    StaffNoticeRow,
    StaffRequestRow,
    UserRow,
    took_part,
)
from app.shared.audit import AuditEntryRow
from app.shared.errors import NotFound
from app.shared.pagination import Page, PageRequest, fetch_page
from app.shared.request_context import Actor
from app.shared.tenancy import within

OPERATOR = OrganisationKind.OPERATOR.value
ACTIVE = MemberStatus.ACTIVE.value
INVITED = MemberStatus.INVITED.value
REMOVED = MemberStatus.REMOVED.value
DIGITS_OF_A_PHONE = 4
MOST_COUNTED = 100
DIGITS_OF_A_WHOLE_NUMBER = 9
"""Written at home it starts with a 0 that the stored number does not have."""


T = TypeVar("T")


@dataclass(frozen=True)
class Listing(Generic[T]):
    items: list[T]
    next_cursor: str | None


class StaffState(str, Enum):
    ACTIVE = "active"
    INVITED = "invited"
    LEFT = "left"


@dataclass(frozen=True)
class StaffRole:
    """One membership. since is when it got the status it has. invitation_ends_at is set while the
    person has not accepted, also when that moment has passed."""

    member_id: UUID
    version: int
    role: str
    status: str
    since: datetime
    invitation_ends_at: datetime | None


@dataclass(frozen=True)
class StaffPerson:
    """Somebody who has not accepted is shown as the inviter typed them, not as we know them."""

    id: UUID
    full_name: str
    phone: str | None
    state: str
    roles: list[StaffRole]
    last_sign_in_at: datetime | None


@dataclass(frozen=True)
class StaffSearch:
    text: str | None = None
    role: Role | None = None
    state: StaffState | None = None


@dataclass(frozen=True)
class StaffStep:
    """One thing that happened to a role of somebody, and who did it."""

    id: UUID
    happened_at: datetime
    action: str
    role: str
    reason: str | None = field(repr=False)
    by_id: UUID | None
    by_name: str | None
    by_role: str | None


@dataclass(frozen=True)
class StaffRequestCard:
    """present_roles are those the person has with the platform now."""

    id: UUID
    version: int
    full_name: str
    phone: str | None
    member_id: UUID | None
    present_roles: list[str]
    role: str
    reason: str = field(repr=False)
    status: str
    requested_by: UUID | None
    requested_by_name: str | None
    created_at: datetime
    expires_at: datetime
    decided_by: UUID | None
    decided_by_name: str | None
    decided_at: datetime | None


@dataclass(frozen=True)
class OrganisationBesides:
    id: UUID
    name: str
    kind: str
    status: str
    roles: list[str]
    has_administrator: bool
    only_administrator: bool


@dataclass(frozen=True)
class StaffConflict:
    """Somebody who is staff and also belongs to an organisation that staff decide about, or who
    has two roles that are kept apart."""

    id: UUID
    full_name: str
    staff_roles: list[StaffRole]
    organisations: list[OrganisationBesides]


@dataclass(frozen=True)
class StaffNoticeCard:
    """request_id leads to who was given which role, and why."""

    id: UUID
    version: int
    kind: str
    person_id: UUID
    person_name: str
    request_id: UUID | None
    created_at: datetime
    seen_by: UUID | None
    seen_by_name: str | None
    seen_at: datetime | None
    can_put_away: bool


@dataclass(frozen=True)
class StaffNoticePage:
    """waiting counts what nobody has seen yet, up to MOST_COUNTED."""

    waiting: int
    items: list[StaffNoticeCard]
    next_cursor: str | None


def _memberships(*conditions: ColumnElement[bool]) -> Select[tuple[UUID]]:
    """The people behind them, to use inside another query."""
    return (
        select(MemberRow.user_id)
        .join(RoleRow, RoleRow.id == MemberRow.role_id)
        .where(MemberRow.organisation_kind == OPERATOR, *conditions)
    )


def _is_staff_role(role: Role | None = None) -> ColumnElement[bool]:
    wanted = [role] if role else STAFF_ROLES
    return RoleRow.key.in_(one.value for one in wanted)


WAS_HERE = and_(MemberRow.status == REMOVED, MemberRow.invited_name.is_(None))


class StaffQueries:
    def __init__(
        self, database: Database, policy: IdentityPolicy, invitations: Invitations
    ) -> None:
        self._database = database
        self._policy = policy
        self._invitations = invitations

    def page(self, actor: Actor, wanted: StaffSearch, request: PageRequest) -> Listing[StaffPerson]:
        """Newest account first. Without a state, everyone who works here or is invited to."""
        reach = self._policy.approve_staff(actor)
        role = _is_staff_role(wanted.role)
        here = UserRow.id.in_(_memberships(role, MemberRow.status == ACTIVE))
        invited = UserRow.id.in_(_memberships(role, MemberRow.status == INVITED))
        anywhere = UserRow.id.in_(_memberships(_is_staff_role(), MemberRow.status != REMOVED))
        left = and_(UserRow.id.in_(_memberships(role, WAS_HERE)), not_(anywhere))
        shown = {
            None: or_(here, invited),
            StaffState.ACTIVE: here,
            StaffState.INVITED: and_(invited, not_(here)),
            StaffState.LEFT: left,
        }[wanted.state]
        statement = select(UserRow).where(shown)
        if wanted.text:
            statement = statement.where(_named(wanted.text))
        for table in (UserRow, MemberRow):
            statement = within(statement, table, reach)
        found = fetch_page(
            self._database,
            statement,
            request,
            created_at=UserRow.created_at,
            row_id=UserRow.id,
        )
        rows = self._rows_of([person.id for person in found.items])
        people = [_person(person, rows[person.id]) for person in found.items]
        return Listing(people, found.next_cursor)

    def teams(self, actor: Actor) -> list[TeamSize]:
        """Whoever accepted and works here now. A person with two roles counts in both teams."""
        self._policy.approve_staff(actor)
        return [TeamSize(team, self._count_with(role)) for team, role in ROLE_OF.items()]

    def _count_with(self, role: Role) -> int:
        members = _memberships(_is_staff_role(role), MemberRow.status == ACTIVE).distinct()
        everywhere = within(members, MemberRow, true())
        counted = select(func.count()).select_from(everywhere.subquery())
        return self._database.scalar(counted) or 0

    def one(self, actor: Actor, user_id: UUID) -> StaffPerson:
        self._policy.approve_staff(actor)
        return self._one(user_id)

    def _one(self, user_id: UUID) -> StaffPerson:
        rows = self._rows_of([user_id])[user_id]
        statement = within(select(UserRow), UserRow, UserRow.id == user_id)
        person = self._database.scalars(statement).one_or_none()
        if person is None or not rows:
            raise NotFound("Nobody of the staff was found.")
        return _person(person, rows)

    def history(self, actor: Actor, user_id: UUID, request: PageRequest) -> Listing[StaffStep]:
        """What happened to every role they had with the platform, newest first."""
        roles = self.one(actor, user_id).roles
        statement = select(AuditEntryRow).where(
            AuditEntryRow.subject_kind == "organisation_member",
            AuditEntryRow.subject_id.in_([role.member_id for role in roles]),
        )
        found = fetch_page(
            self._database,
            statement,
            request,
            created_at=AuditEntryRow.occurred_at,
            row_id=AuditEntryRow.id,
        )
        names = self._names({entry.actor_id for entry in found.items})
        return Listing([_step(entry, names) for entry in found.items], found.next_cursor)

    def request(self, actor: Actor, request_id: UUID, now: datetime) -> StaffRequestCard:
        reach = self._policy.approve_staff(actor)
        statement = select(StaffRequestRow).where(StaffRequestRow.id == request_id)
        row = self._database.scalars(
            within(statement, StaffRequestRow, reach).execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise NotFound("Request not found.")
        return self._cards([row], now)[0]

    def requests(
        self, actor: Actor, status: StaffRequestStatus | None, request: PageRequest, now: datetime
    ) -> Page[StaffRequestCard]:
        """How every staff role came about, newest first. Filtered by the status as stored."""
        reach = self._policy.approve_staff(actor)
        statement = select(StaffRequestRow)
        if status is not None:
            statement = statement.where(StaffRequestRow.status == status.value)
        found = fetch_page(
            self._database,
            within(statement, StaffRequestRow, reach),
            request,
            created_at=StaffRequestRow.created_at,
            row_id=StaffRequestRow.id,
        )
        return Page(self._cards(found.items, now), found.next_cursor)

    def _cards(self, rows: Sequence[StaffRequestRow], now: datetime) -> list[StaffRequestCard]:
        names = self._names({row.requested_by for row in rows} | {row.decided_by for row in rows})
        members = {row.member_id for row in rows if row.member_id is not None}
        phones = {row.phone for row in rows if row.phone is not None}
        about = or_(
            UserRow.phone.in_(phones),
            UserRow.id.in_(_memberships(MemberRow.id.in_(members))),
        )
        people = self._database.scalars(
            within(within(select(UserRow), UserRow, about), MemberRow, about)
        ).all()
        held = self._rows_of([person.id for person in people])
        by_phone = {person.phone: person for person in people if person.phone}
        by_member = {role.member_id: person for person in people for role, _ in held[person.id]}
        cards = []
        for row in rows:
            person = (
                by_phone.get(row.phone)
                if row.phone is not None
                else by_member.get(row.member_id)
                if row.member_id is not None
                else None
            )
            shown = _person(person, held[person.id]) if person and held[person.id] else None
            cards.append(_card(row, shown, names, now))
        return cards

    def notices(self, actor: Actor, seen: bool | None, request: PageRequest) -> StaffNoticePage:
        """Newest first. Nobody is shown what is about themselves."""
        self._policy.approve_staff(actor)
        row, others = StaffNoticeRow, StaffNoticeRow.person_id != actor.id
        statement = select(row)
        if seen is not None:
            statement = statement.where(row.seen_at.is_not(None) if seen else row.seen_at.is_(None))
        found = fetch_page(
            self._database,
            within(statement, row, others),
            request,
            created_at=row.created_at,
            row_id=row.id,
        )
        unseen = select(row.id).where(row.seen_at.is_(None)).limit(MOST_COUNTED)
        waiting = len(self._database.scalars(within(unseen, row, others)).all())
        return StaffNoticePage(waiting, self._notice_cards(found.items, actor), found.next_cursor)

    def notice(self, actor: Actor, notice_id: UUID) -> StaffNoticeCard:
        self._policy.approve_staff(actor)
        mine = and_(StaffNoticeRow.id == notice_id, StaffNoticeRow.person_id != actor.id)
        statement = within(select(StaffNoticeRow), StaffNoticeRow, mine)
        row = self._database.scalars(
            statement.execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            raise NotFound("Notice not found.")
        return self._notice_cards([row], actor)[0]

    def _notice_cards(self, rows: Sequence[StaffNoticeRow], actor: Actor) -> list[StaffNoticeCard]:
        part = took_part(self._database, [row.request_id for row in rows])
        names = self._names({row.person_id for row in rows} | {row.seen_by for row in rows})
        return [
            StaffNoticeCard(
                id=row.id,
                version=row.version,
                kind=row.kind,
                person_id=row.person_id,
                person_name=names[row.person_id],
                request_id=row.request_id,
                created_at=row.created_at,
                seen_by=row.seen_by,
                seen_by_name=names.get(row.seen_by) if row.seen_by else None,
                seen_at=row.seen_at,
                can_put_away=row.seen_at is None and actor.id not in part[row.request_id],
            )
            for row in rows
        ]

    def conflicts(self, actor: Actor, request: PageRequest) -> Listing[StaffConflict]:
        """Neither can begin any more. Those who had both before keep them until somebody ends
        one."""
        scope = self._policy.review_staff(actor)
        active = MemberRow.status == ACTIVE
        elsewhere = (
            select(MemberRow.user_id)
            .join(OrganisationRow, OrganisationRow.id == MemberRow.organisation_id)
            .where(
                active,
                OrganisationRow.kind != OPERATOR,
                OrganisationRow.status != OrganisationStatus.CLOSED.value,
            )
        )
        outsiders = and_(
            UserRow.id.in_(_memberships(_is_staff_role(), active)), UserRow.id.in_(elsewhere)
        )
        apart = [
            and_(*(UserRow.id.in_(_memberships(_is_staff_role(role), active)) for role in roles))
            for roles in KEPT_APART
        ]
        statement = select(UserRow).where(or_(outsiders, *apart))
        for table in (UserRow, MemberRow, OrganisationRow):
            statement = within(statement, table, scope)
        found = fetch_page(
            self._database,
            statement,
            request,
            created_at=UserRow.created_at,
            row_id=UserRow.id,
            oldest_first=True,
        )
        ids = [person.id for person in found.items]
        rows, besides = self._rows_of(ids), self._besides(ids)
        return Listing(
            [
                StaffConflict(
                    person.id,
                    person.full_name,
                    [role for role, _ in rows[person.id] if role.status == ACTIVE],
                    besides[person.id],
                )
                for person in found.items
            ],
            found.next_cursor,
        )

    def _rows_of(
        self, people: Collection[UUID]
    ) -> Mapping[UUID, list[tuple[StaffRole, MemberRow]]]:
        """Their staff roles with the platform, those that ended too."""
        theirs = MemberRow.user_id.in_(people)
        statement = (
            select(MemberRow, RoleRow.key)
            .join(RoleRow, RoleRow.id == MemberRow.role_id)
            .where(MemberRow.organisation_kind == OPERATOR, _is_staff_role())
            .order_by(MemberRow.created_at, MemberRow.id)
            .execution_options(populate_existing=True)
        )
        found: dict[UUID, list[tuple[StaffRole, MemberRow]]] = defaultdict(list)
        for row, key in self._database.execute(within(statement, MemberRow, theirs)):
            ends_at = self._invitations.end_of(row)
            role = StaffRole(row.id, row.version, key, row.status, row.updated_at, ends_at)
            found[row.user_id].append((role, row))
        return found

    def _besides(self, people: Collection[UUID]) -> Mapping[UUID, list[OrganisationBesides]]:
        theirs = MemberRow.user_id.in_(people)
        statement = (
            select(MemberRow.user_id, RoleRow.key, OrganisationRow)
            .join(RoleRow, RoleRow.id == MemberRow.role_id)
            .join(OrganisationRow, OrganisationRow.id == MemberRow.organisation_id)
            .where(
                MemberRow.status == ACTIVE,
                OrganisationRow.kind != OPERATOR,
                OrganisationRow.status != OrganisationStatus.CLOSED.value,
            )
            .order_by(OrganisationRow.name, OrganisationRow.id)
        )
        held: dict[tuple[UUID, UUID], list[Role]] = defaultdict(list)
        organisations: dict[UUID, OrganisationRow] = {}
        rows = self._database.execute(
            within(within(statement, MemberRow, theirs), OrganisationRow, theirs)
        )
        for user_id, key, organisation in rows:
            organisations[organisation.id] = organisation
            held[user_id, organisation.id].append(Role(key))
        rulers = self._administrators(organisations)
        found: dict[UUID, list[OrganisationBesides]] = defaultdict(list)
        for (user_id, organisation_id), roles in held.items():
            organisation = organisations[organisation_id]
            found[user_id].append(
                OrganisationBesides(
                    organisation.id,
                    organisation.name,
                    organisation.kind,
                    organisation.status,
                    [role.value for role in in_order(roles)],
                    has_administrator=bool(rulers[organisation_id]),
                    only_administrator=rulers[organisation_id] == {user_id},
                )
            )
        return found

    def _administrators(self, organisations: Collection[UUID]) -> Mapping[UUID, set[UUID]]:
        ruling = [role.value for role in ADMINISTRATORS.values()]
        there = MemberRow.organisation_id.in_(organisations)
        statement = (
            select(MemberRow.organisation_id, MemberRow.user_id)
            .join(RoleRow, RoleRow.id == MemberRow.role_id)
            .where(MemberRow.status == ACTIVE, RoleRow.key.in_(ruling))
        )
        found: dict[UUID, set[UUID]] = defaultdict(set)
        for organisation_id, user_id in self._database.execute(within(statement, MemberRow, there)):
            found[organisation_id].add(user_id)
        return found

    def _names(self, people: Collection[UUID | None]) -> dict[UUID, str]:
        wanted = UserRow.id.in_([person for person in people if person is not None])
        statement = within(select(UserRow.id, UserRow.full_name), UserRow, wanted)
        return {found: name for found, name in self._database.execute(statement)}


def _named(text: str) -> ColumnElement[bool]:
    """By a part of the name, or of the number. An invited person is found by what was typed."""
    digits = "".join(sign for sign in text if sign.isdigit())
    typed = MemberRow.invited_name.icontains(text, autoescape=True)
    found = [
        UserRow.full_name.icontains(text, autoescape=True),
        UserRow.id.in_(_memberships(typed, MemberRow.status == INVITED)),
    ]
    if len(digits) >= DIGITS_OF_A_PHONE:
        whole = digits.startswith("0") and len(digits) >= DIGITS_OF_A_WHOLE_NUMBER
        found.append(UserRow.phone.contains(digits[1:] if whole else digits))
    return or_(*found)


def _person(person: UserRow, rows: Sequence[tuple[StaffRole, MemberRow]]) -> StaffPerson:
    known = [row for _, row in rows if row.invited_name is None]
    states = {role.status for role, _ in rows}
    state = (
        StaffState.ACTIVE
        if ACTIVE in states
        else StaffState.INVITED
        if INVITED in states
        else StaffState.LEFT
    )
    typed = rows[-1][1]
    return StaffPerson(
        id=person.id,
        full_name=person.full_name if known else typed.invited_name or "",
        phone=person.phone if known else typed.invited_phone,
        state=state.value,
        roles=[role for role, _ in rows],
        last_sign_in_at=person.last_login_at if known else None,
    )


def _step(entry: AuditEntryRow, names: Mapping[UUID, str]) -> StaffStep:
    kept: Mapping[str, Any] = entry.snapshot
    return StaffStep(
        id=entry.id,
        happened_at=entry.occurred_at,
        action=entry.action,
        role=kept.get("role", ""),
        reason=kept.get("reason"),
        by_id=entry.actor_id,
        by_name=names.get(entry.actor_id) if entry.actor_id else None,
        by_role=entry.actor_role,
    )


def _card(
    row: StaffRequestRow, person: StaffPerson | None, names: Mapping[UUID, str], now: datetime
) -> StaffRequestCard:
    """One that nobody decided in time is shown as lapsed, also before it is asked for again."""
    overdue = row.status == StaffRequestStatus.OPEN.value and row.expires_at <= now
    present = [role.role for role in person.roles if role.status == ACTIVE] if person else []
    return StaffRequestCard(
        id=row.id,
        version=row.version,
        full_name=row.full_name or (person.full_name if person else ""),
        phone=row.phone or (person.phone if person else None),
        member_id=row.member_id,
        present_roles=present,
        role=row.role,
        reason=row.reason,
        status=StaffRequestStatus.LAPSED.value if overdue else row.status,
        requested_by=row.requested_by,
        requested_by_name=names.get(row.requested_by) if row.requested_by else None,
        created_at=row.created_at,
        expires_at=row.expires_at,
        decided_by=row.decided_by,
        decided_by_name=names.get(row.decided_by) if row.decided_by else None,
        decided_at=row.decided_at,
    )
