from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import and_, select, update
from sqlalchemy.orm import Session as Database

from app.features.identity.domain.membership import MemberStatus
from app.features.identity.domain.organisation import OrganisationStatus
from app.features.identity.domain.roles import OrganisationKind, Role, access_of, in_order
from app.features.identity.domain.session import Method
from app.features.identity.domain.session_length import length_for
from app.features.identity.domain.staff import STAFF_ROLES, roles_in_force
from app.features.identity.domain.user import UserStatus
from app.features.identity.ports import Tokens
from app.features.identity.tables import MemberRow, OrganisationRow, RoleRow, SessionRow, UserRow
from app.shared.clock import Clock
from app.shared.errors import Unauthenticated
from app.shared.request_context import Actor
from app.shared.secret import Secret
from app.shared.tenancy import within
from app.shared.uow import Transactions

SEEN_EVERY = timedelta(minutes=1)
"""How often the last use is written down. A session may end this much early, and never late."""


@dataclass(frozen=True)
class _Found:
    session_id: UUID
    user_id: UUID
    organisation_id: UUID | None
    kind: str | None
    unused: bool
    to_mark: bool
    roles: frozenset[Role]
    signed_in_at: datetime


class SessionAuthenticator:
    """Reads the session, the person and their roles on every request, so a revoked session or a
    removed role stops working at once. A role given since the sign-in can end it earlier.

    A session with a staff role also ends when nobody used it for a while. Riders and shops work
    without network for days, and sellers keep theirs."""

    def __init__(
        self,
        transactions: Transactions,
        clock: Clock,
        tokens: Tokens,
        rest: Callable[[Database, datetime], timedelta],
    ) -> None:
        self._transactions = transactions
        self._clock = clock
        self._tokens = tokens
        self._rest = rest

    def __call__(self, token: Secret | None) -> Actor:
        if token is None:
            raise Unauthenticated
        token_hash = self._tokens.hash(token)
        with self._transactions.sessions() as database:
            found = self._find(database, token_hash)
        if found is None:
            raise Unauthenticated
        if found.to_mark:
            self._mark_used(found, token_hash)
        return _actor(found)

    def _find(self, database: Database, token_hash: bytes) -> _Found | None:
        """One row for each role held in the active organisation, or one row without a role."""
        held = and_(
            MemberRow.organisation_id == SessionRow.organisation_id,
            MemberRow.user_id == SessionRow.user_id,
            MemberRow.status == MemberStatus.ACTIVE.value,
        )
        open_one = and_(
            OrganisationRow.id == MemberRow.organisation_id,
            OrganisationRow.status != OrganisationStatus.CLOSED.value,
        )
        statement = (
            select(
                SessionRow.id,
                SessionRow.user_id,
                SessionRow.first_used_at,
                OrganisationRow.id,
                OrganisationRow.kind,
                RoleRow.key,
                SessionRow.method,
                SessionRow.created_at,
                SessionRow.last_used_at,
            )
            .join(UserRow, UserRow.id == SessionRow.user_id)
            .outerjoin(MemberRow, held)
            .outerjoin(OrganisationRow, open_one)
            .outerjoin(RoleRow, RoleRow.id == MemberRow.role_id)
            .where(
                SessionRow.revoked_at.is_(None),
                SessionRow.expires_at > self._clock.now(),
                UserRow.status != UserStatus.DISABLED.value,
            )
        )
        mine = SessionRow.token_hash == token_hash
        for table in (SessionRow, UserRow, MemberRow, OrganisationRow):
            statement = within(statement, table, mine)
        rows = database.execute(statement).all()
        if not rows:
            return None
        (
            session_id,
            user_id,
            first_used_at,
            organisation_id,
            kind,
            _,
            method,
            opened_at,
            last_used_at,
        ) = rows[0]
        given = [Role(row[5]) for row in rows if row[3] is not None]
        roles = roles_in_force(given, Method(method))
        now, unused = self._clock.now(), first_used_at is None
        if now >= opened_at + length_for(roles):
            return None
        to_mark = unused
        if roles & STAFF_ROLES:
            seen = opened_at if unused else last_used_at
            if seen is not None and now >= seen + self._rest(database, now):
                return None
            to_mark = unused or seen is None or now >= seen + SEEN_EVERY
        return _Found(session_id, user_id, organisation_id, kind, unused, to_mark, roles, opened_at)

    def _mark_used(self, found: _Found, token_hash: bytes) -> None:
        """A used token is never replaced by a repeated sign-in. If a repeat replaced it since we
        read it, this token no longer works."""
        now = self._clock.now()
        with self._transactions.sessions.begin() as database:
            mine = and_(SessionRow.id == found.session_id, SessionRow.token_hash == token_hash)
            first = {"first_used_at": now} if found.unused else {}
            marked = database.scalars(
                within(update(SessionRow), SessionRow, mine)
                .values(**first, last_used_at=now, updated_at=now)
                .returning(SessionRow.id)
                .execution_options(synchronize_session=False)
            ).one_or_none()
        if marked is None:
            raise Unauthenticated


def _actor(found: _Found) -> Actor:
    if found.organisation_id is None or found.kind is None or not found.roles:
        return Actor.person(found.user_id, None)
    roles = in_order(found.roles)
    return Actor.person(
        found.user_id,
        found.organisation_id,
        role=roles[0].value,
        access=access_of(roles, OrganisationKind(found.kind)),
        signed_in_at=found.signed_in_at,
    )
