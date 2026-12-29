from collections.abc import Collection, Sequence
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import ColumnElement, Select, and_, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as Database

from app.features.identity.domain.emergency import NamedPerson
from app.features.identity.domain.login_code import LoginCode
from app.features.identity.domain.membership import Invitee, Membership, MemberStatus
from app.features.identity.domain.organisation import (
    LegalType,
    Organisation,
    OrganisationStatus,
    SealedTaxId,
)
from app.features.identity.domain.roles import OrganisationKind, Role
from app.features.identity.domain.session import Method, Session
from app.features.identity.domain.staff import APPROVERS, STAFF_ROLES
from app.features.identity.domain.user import User, UserStatus
from app.features.identity.tables import (
    EmergencyContactRow,
    LoginCodeRow,
    MemberRow,
    OrganisationRow,
    RoleRow,
    SessionRow,
    UserRow,
)
from app.shared.scope import Scope
from app.shared.tenancy import Reach, within
from app.shared.versioning import update_versioned


def reach_of_organisations(scope: Scope) -> Reach:
    return scope if scope.everything else OrganisationRow.id == scope.organisation_id


def _locked(statement: Select[Any]) -> Select[Any]:
    return statement.with_for_update().execution_options(populate_existing=True)


def _to_user(row: UserRow) -> User:
    return User(
        id=row.id,
        phone=row.phone,
        email=row.email,
        password_hash=row.password_hash,
        full_name=row.full_name,
        status=UserStatus(row.status),
        last_login_at=row.last_login_at,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _user_values(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "phone": user.phone,
        "email": user.email,
        "password_hash": user.password_hash,
        "full_name": user.full_name,
        "status": user.status.value,
        "last_login_at": user.last_login_at,
        "version": user.version,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }


_SIGN_IN_FIELDS = ("password_hash", "status", "last_login_at", "updated_at")
_NO_LOCK = {"failed_logins": 0, "locked_until": None}
"""The previous release still locks accounts. Its locks end at the next sign-in or change."""


class SqlEmergencyContacts:
    def __init__(self, database: Database) -> None:
        self._database = database

    def set(self, user_id: UUID, contact: NamedPerson | None, now: datetime) -> None:
        """Holds the person's row, so two changes at once follow each other."""
        whose = within(select(UserRow.id), UserRow, UserRow.id == user_id)
        self._database.execute(whose.with_for_update())
        mine = EmergencyContactRow.user_id == user_id
        row = self._database.scalars(
            within(select(EmergencyContactRow), EmergencyContactRow, mine)
        ).one_or_none()
        if row is None:
            row = EmergencyContactRow(id=uuid4(), user_id=user_id, created_at=now)
            self._database.add(row)
        row.name, row.phone = (contact.name, contact.phone) if contact else (None, None)
        row.updated_at = now
        self._database.flush()

    def of(self, user_id: UUID) -> NamedPerson | None:
        row = EmergencyContactRow
        found = self._database.execute(
            within(select(row.name, row.phone), row, row.user_id == user_id)
        ).one_or_none()
        return NamedPerson(found.name, found.phone) if found and found.phone else None


class SqlUsers:
    def __init__(self, database: Database) -> None:
        self._database = database

    def by_id_locked(self, user_id: UUID) -> User | None:
        return self._one(UserRow.id == user_id)

    def hold(self, user_id: UUID) -> None:
        statement = within(select(UserRow.id), UserRow, UserRow.id == user_id)
        self._database.execute(statement.with_for_update(key_share=True))

    def by_email_locked(self, email: str) -> User | None:
        return self._one(UserRow.email == email)

    def by_phone_locked(self, phone: str) -> User | None:
        return self._one(UserRow.phone == phone)

    def id_of_phone(self, phone: str) -> UUID | None:
        found: UUID | None = self._database.scalar(
            within(select(UserRow.id), UserRow, UserRow.phone == phone)
        )
        return found

    def _one(self, condition: ColumnElement[bool]) -> User | None:
        row = self._database.scalars(
            _locked(within(select(UserRow), UserRow, condition))
        ).one_or_none()
        return _to_user(row) if row else None

    def add(self, user: User) -> None:
        self._database.add(UserRow(**_user_values(user)))
        self._database.flush()

    def add_unless_phone_known(self, user: User) -> UUID:
        """Two people may invite the same new number at once. The later one gets the account the
        earlier one made."""
        phone = user.phone or ""
        known = self.id_of_phone(phone)
        if known is not None:
            return known
        try:
            with self._database.begin_nested():
                self.add(user)
        except IntegrityError:
            made = self.id_of_phone(phone)
            if made is None:
                raise
            return made
        return user.id

    def save_sign_in(self, user: User) -> None:
        values = _user_values(user)
        statement = within(update(UserRow), UserRow, UserRow.id == user.id)
        self._database.execute(
            statement.values(
                {name: values[name] for name in _SIGN_IN_FIELDS} | _NO_LOCK
            ).execution_options(synchronize_session=False)
        )

    def has_password(self, user_id: UUID) -> bool:
        statement = select(UserRow.id).where(UserRow.password_hash.is_not(None))
        return self._database.scalar(within(statement, UserRow, UserRow.id == user_id)) is not None

    def save_unless_email_taken(self, user: User, expected_version: int) -> bool:
        if self._email_is_taken(user):
            return False
        try:
            with self._database.begin_nested():
                self._save(user, expected_version)
        except IntegrityError:
            if self._email_is_taken(user):
                return False
            raise
        return True

    def _email_is_taken(self, user: User) -> bool:
        others = (UserRow.email == user.email) & (UserRow.id != user.id)
        return self._database.scalar(within(select(UserRow.id), UserRow, others)) is not None

    def _save(self, user: User, expected_version: int) -> None:
        values = _user_values(user) | _NO_LOCK
        del values["id"], values["created_at"], values["version"]
        update_versioned(
            self._database,
            UserRow,
            user.id,
            expected_version=expected_version,
            new_version=user.version,
            values=values,
            reach=UserRow.id == user.id,
        )


def _to_session(row: SessionRow) -> Session:
    return Session(
        id=row.id,
        user_id=row.user_id,
        token_hash=row.token_hash,
        method=Method(row.method),
        organisation_id=row.organisation_id,
        created_ip=str(row.created_ip) if row.created_ip else None,
        expires_at=row.expires_at,
        first_used_at=row.first_used_at,
        revoked_at=row.revoked_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class SqlSessions:
    def __init__(self, database: Database) -> None:
        self._database = database

    def add(self, session: Session) -> None:
        self._database.add(
            SessionRow(
                id=session.id,
                user_id=session.user_id,
                token_hash=session.token_hash,
                method=session.method.value,
                organisation_id=session.organisation_id,
                created_ip=session.created_ip,
                expires_at=session.expires_at,
                first_used_at=session.first_used_at,
                revoked_at=session.revoked_at,
                created_at=session.created_at,
                updated_at=session.updated_at,
            )
        )
        self._database.flush()

    def by_id_locked(self, session_id: UUID) -> Session | None:
        return self._one(SessionRow.id == session_id)

    def by_token_locked(self, token_hash: bytes) -> Session | None:
        return self._one(SessionRow.token_hash == token_hash)

    def _one(self, condition: ColumnElement[bool]) -> Session | None:
        row = self._database.scalars(
            _locked(within(select(SessionRow), SessionRow, condition))
        ).one_or_none()
        return _to_session(row) if row else None

    def save(self, session: Session) -> None:
        statement = within(update(SessionRow), SessionRow, SessionRow.id == session.id)
        self._database.execute(
            statement.values(
                token_hash=session.token_hash,
                organisation_id=session.organisation_id,
                revoked_at=session.revoked_at,
                updated_at=session.updated_at,
            ).execution_options(synchronize_session=False)
        )

    def revoke_all(self, user_id: UUID, now: datetime) -> int:
        live = (SessionRow.revoked_at.is_(None)) & (SessionRow.expires_at > now)
        statement = within(update(SessionRow), SessionRow, SessionRow.user_id == user_id)
        ended = self._database.scalars(
            statement.where(live)
            .values(revoked_at=now, updated_at=now)
            .returning(SessionRow.id)
            .execution_options(synchronize_session=False)
        )
        return len(ended.all())


class SqlLoginCodes:
    def __init__(self, database: Database) -> None:
        self._database = database

    def live_locked(self, user_id: UUID) -> LoginCode | None:
        statement = within(select(LoginCodeRow), LoginCodeRow, LoginCodeRow.user_id == user_id)
        row = self._database.scalars(
            _locked(statement.where(LoginCodeRow.consumed_at.is_(None)))
        ).one_or_none()
        if row is None:
            return None
        return LoginCode(
            id=row.id,
            user_id=row.user_id,
            code_hmac=row.code_hmac,
            expires_at=row.expires_at,
            attempts=row.attempts,
            consumed_at=row.consumed_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def queue_for(self, phone: str) -> None:
        name = func.hashtextextended(f"sign_in_code:{phone}", 0)
        self._database.execute(select(func.pg_advisory_xact_lock(name)))

    def wrong_tries_since(self, user_id: UUID, moment: datetime) -> int:
        statement = select(func.coalesce(func.sum(LoginCodeRow.attempts), 0)).where(
            LoginCodeRow.created_at > moment
        )
        mine = LoginCodeRow.user_id == user_id
        return self._database.scalar(within(statement, LoginCodeRow, mine)) or 0

    def add(self, code: LoginCode) -> None:
        self._database.add(
            LoginCodeRow(
                id=code.id,
                user_id=code.user_id,
                code_hmac=code.code_hmac,
                expires_at=code.expires_at,
                attempts=code.attempts,
                consumed_at=code.consumed_at,
                created_at=code.created_at,
                updated_at=code.updated_at,
            )
        )
        self._database.flush()

    def save(self, code: LoginCode) -> None:
        statement = within(update(LoginCodeRow), LoginCodeRow, LoginCodeRow.id == code.id)
        self._database.execute(
            statement.values(
                attempts=code.attempts, consumed_at=code.consumed_at, updated_at=code.updated_at
            ).execution_options(synchronize_session=False)
        )


def _to_organisation(row: OrganisationRow) -> Organisation:
    sealed = None
    if row.tax_id_ciphertext is not None and row.tax_id_blind_index is not None:
        sealed = SealedTaxId(row.tax_id_ciphertext, row.tax_id_blind_index)
    return Organisation(
        id=row.id,
        kind=OrganisationKind(row.kind),
        code=row.code,
        legal_type=LegalType(row.legal_type),
        name=row.name,
        tax_id=sealed,
        country=row.country,
        phone=row.phone,
        email=row.email,
        address=row.address,
        status=OrganisationStatus(row.status),
        kyc_level=row.kyc_level,
        limits=row.limits,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
        registered_by=row.registered_by_id,
    )


def _editable_values(organisation: Organisation) -> dict[str, Any]:
    sealed = organisation.tax_id
    return {
        "name": organisation.name,
        "phone": organisation.phone,
        "email": organisation.email,
        "address": organisation.address,
        "tax_id_ciphertext": sealed.ciphertext if sealed else None,
        "tax_id_blind_index": sealed.blind_index if sealed else None,
        "status": organisation.status.value,
        "updated_at": organisation.updated_at,
    }


class SqlOrganisations:
    def __init__(self, database: Database) -> None:
        self._database = database

    def has_operator(self) -> bool:
        operator = OrganisationRow.kind == OrganisationKind.OPERATOR.value
        statement = within(select(OrganisationRow.id), OrganisationRow, operator)
        return self._database.scalar(statement) is not None

    def operator_locked(self) -> Organisation | None:
        operator = OrganisationRow.kind == OrganisationKind.OPERATOR.value
        return self._load(_locked(within(select(OrganisationRow), OrganisationRow, operator)))

    def add(self, organisation: Organisation) -> None:
        self._database.add(
            OrganisationRow(
                id=organisation.id,
                kind=organisation.kind.value,
                code=organisation.code,
                legal_type=organisation.legal_type.value,
                country=organisation.country,
                kyc_level=organisation.kyc_level,
                limits=dict(organisation.limits),
                version=organisation.version,
                created_at=organisation.created_at,
                registered_by_id=organisation.registered_by,
                **_editable_values(organisation),
            )
        )
        self._database.flush()

    def find(self, scope: Scope, organisation_id: UUID) -> Organisation | None:
        statement = self._statement(scope, organisation_id)
        return self._load(statement.execution_options(populate_existing=True))

    def find_locked(self, scope: Scope, organisation_id: UUID) -> Organisation | None:
        return self._load(_locked(self._statement(scope, organisation_id)))

    def _statement(self, scope: Scope, organisation_id: UUID) -> Select[Any]:
        statement = select(OrganisationRow).where(OrganisationRow.id == organisation_id)
        return within(statement, OrganisationRow, reach_of_organisations(scope))

    def _load(self, statement: Select[Any]) -> Organisation | None:
        row = self._database.scalars(statement).one_or_none()
        return _to_organisation(row) if row else None

    def save(self, scope: Scope, organisation: Organisation, expected_version: int) -> None:
        update_versioned(
            self._database,
            OrganisationRow,
            organisation.id,
            expected_version=expected_version,
            new_version=organisation.version,
            values=_editable_values(organisation) | {"kyc_level": organisation.kyc_level},
            reach=reach_of_organisations(scope),
        )

    def save_unless_tax_id_held(
        self, scope: Scope, organisation: Organisation, expected_version: int
    ) -> bool:
        try:
            with self._database.begin_nested():
                self.save(scope, organisation, expected_version)
        except IntegrityError:
            if self._shares_tax_id(organisation, OrganisationRow.kyc_level > 0):
                return False
            raise
        return True

    def tax_id_is_claimed_elsewhere(self, organisation: Organisation) -> bool:
        return self._shares_tax_id(
            organisation, OrganisationRow.status != OrganisationStatus.CLOSED.value
        )

    def _shares_tax_id(self, organisation: Organisation, state: ColumnElement[bool]) -> bool:
        if organisation.tax_id is None:
            return False
        claim = and_(
            OrganisationRow.tax_id_blind_index == organisation.tax_id.blind_index,
            OrganisationRow.kind == organisation.kind.value,
            OrganisationRow.legal_type == organisation.legal_type.value,
            OrganisationRow.country == organisation.country,
            state,
            OrganisationRow.id != organisation.id,
        )
        found = within(select(OrganisationRow.id), OrganisationRow, claim).limit(1)
        return self._database.scalar(found) is not None


def _to_membership(row: MemberRow, role: str) -> Membership:
    invitee = None
    if row.invited_name is not None and row.invited_phone is not None:
        invitee = Invitee(row.invited_name, row.invited_phone)
    return Membership(
        id=row.id,
        organisation_id=row.organisation_id,
        organisation_kind=OrganisationKind(row.organisation_kind),
        user_id=row.user_id,
        role=Role(role),
        status=MemberStatus(row.status),
        invitee=invitee,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class SqlMemberships:
    def __init__(self, database: Database) -> None:
        self._database = database

    def _role_id(self, role: Role) -> UUID:
        return self._database.scalars(select(RoleRow.id).where(RoleRow.key == role.value)).one()

    def add(self, membership: Membership) -> None:
        self._database.add(
            MemberRow(
                id=membership.id,
                organisation_id=membership.organisation_id,
                organisation_kind=membership.organisation_kind.value,
                user_id=membership.user_id,
                version=membership.version,
                created_at=membership.created_at,
                **self._changing_values(membership),
            )
        )
        self._database.flush()

    def _changing_values(self, membership: Membership) -> dict[str, Any]:
        return {
            "role_id": self._role_id(membership.role),
            "status": membership.status.value,
            "invited_name": membership.invitee.name if membership.invitee else None,
            "invited_phone": membership.invitee.phone if membership.invitee else None,
            "updated_at": membership.updated_at,
        }

    def find_locked(
        self, scope: Scope, organisation_id: UUID, member_id: UUID
    ) -> Membership | None:
        found = self._load(
            scope, MemberRow.id == member_id, MemberRow.organisation_id == organisation_id
        )
        return found[0] if found else None

    def of_person(self, organisation_id: UUID, user_id: UUID) -> list[Membership]:
        return self._load(Scope.organisation(organisation_id), MemberRow.user_id == user_id)

    def invitation_locked(self, user_id: UUID, member_id: UUID) -> Membership | None:
        found = self._load(MemberRow.user_id == user_id, MemberRow.id == member_id)
        return found[0] if found else None

    def _load(self, reach: Reach, *conditions: ColumnElement[bool]) -> list[Membership]:
        statement = select(MemberRow, RoleRow.key).join(RoleRow, RoleRow.id == MemberRow.role_id)
        statement = within(statement.where(*conditions), MemberRow, reach)
        locked = statement.with_for_update(of=MemberRow).execution_options(populate_existing=True)
        return [_to_membership(row, role) for row, role in self._database.execute(locked)]

    def first_organisation_of(self, user_id: UUID) -> UUID | None:
        first: UUID | None = self._database.scalar(
            self._active(MemberRow.organisation_id, user_id)
            .order_by(MemberRow.created_at, MemberRow.id)
            .limit(1)
        )
        return first

    def is_active_in(self, user_id: UUID, organisation_id: UUID) -> bool:
        found = self._active(MemberRow.id, user_id).where(
            MemberRow.organisation_id == organisation_id
        )
        return self._database.scalar(found.limit(1)) is not None

    def _active(self, column: Any, user_id: UUID) -> Select[Any]:
        statement = (
            select(column)
            .select_from(MemberRow)
            .join(OrganisationRow, OrganisationRow.id == MemberRow.organisation_id)
            .where(
                MemberRow.status == MemberStatus.ACTIVE.value,
                OrganisationRow.status != OrganisationStatus.CLOSED.value,
            )
        )
        mine = MemberRow.user_id == user_id
        return within(within(statement, MemberRow, mine), OrganisationRow, mine)

    def roles_of(self, user_id: UUID) -> Collection[Role]:
        held = self._active(MemberRow.role_id, user_id)
        keys = self._database.scalars(select(RoleRow.key).where(RoleRow.id.in_(held)))
        return {Role(key) for key in keys}

    def is_staff(self, user_id: UUID) -> bool:
        statement = (
            select(MemberRow.id)
            .join(RoleRow, RoleRow.id == MemberRow.role_id)
            .where(
                RoleRow.key.in_(role.value for role in STAFF_ROLES),
                MemberRow.status == MemberStatus.ACTIVE.value,
            )
        )
        mine = MemberRow.user_id == user_id
        return self._database.scalar(within(statement, MemberRow, mine).limit(1)) is not None

    def names_outside(self, user_id: UUID) -> Sequence[str]:
        outside = OrganisationRow.kind != OrganisationKind.OPERATOR.value
        names = self._active(OrganisationRow.name, user_id).where(outside).distinct()
        return self._database.scalars(names.order_by(OrganisationRow.name)).all()

    def person_of(self, scope: Scope, organisation_id: UUID, member_id: UUID) -> UUID | None:
        statement = select(MemberRow.user_id).where(
            MemberRow.id == member_id, MemberRow.organisation_id == organisation_id
        )
        found: UUID | None = self._database.scalar(within(statement, MemberRow, scope))
        return found

    def had_another_approver(self, organisation_id: UUID, besides: UUID) -> bool:
        statement = (
            select(MemberRow.id)
            .join(RoleRow, RoleRow.id == MemberRow.role_id)
            .where(
                RoleRow.key.in_(role.value for role in APPROVERS),
                MemberRow.user_id != besides,
                or_(
                    MemberRow.status != MemberStatus.REMOVED.value,
                    MemberRow.invited_name.is_(None),
                ),
            )
        )
        here = within(statement, MemberRow, Scope.organisation(organisation_id))
        return self._database.scalar(here.limit(1)) is not None

    def holders_of(self, organisation_id: UUID, role: Role, *, besides: UUID | None = None) -> int:
        statement = (
            select(func.count(func.distinct(MemberRow.user_id)))
            .join(RoleRow, RoleRow.id == MemberRow.role_id)
            .where(
                RoleRow.key == role.value,
                MemberRow.status == MemberStatus.ACTIVE.value,
            )
        )
        if besides is not None:
            statement = statement.where(MemberRow.user_id != besides)
        scoped = within(statement, MemberRow, Scope.organisation(organisation_id))
        return self._database.scalar(scoped) or 0

    def active_holders(self, organisation_id: UUID, role: Role) -> Sequence[UUID]:
        statement = (
            select(MemberRow.user_id)
            .join(RoleRow, RoleRow.id == MemberRow.role_id)
            .where(RoleRow.key == role.value, MemberRow.status == MemberStatus.ACTIVE.value)
            .order_by(MemberRow.user_id)
        )
        scoped = within(statement, MemberRow, Scope.organisation(organisation_id))
        return self._database.scalars(scoped).all()

    def save(self, membership: Membership, expected_version: int) -> None:
        update_versioned(
            self._database,
            MemberRow,
            membership.id,
            expected_version=expected_version,
            new_version=membership.version,
            values=self._changing_values(membership),
            reach=Scope.organisation(membership.organisation_id),
        )
