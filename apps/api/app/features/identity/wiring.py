from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session as Database

from app.features.identity.adapters.authentication import SessionAuthenticator
from app.features.identity.adapters.documents import SqlDecisionLog, SqlDocuments
from app.features.identity.adapters.lookups import SqlSignInLookups
from app.features.identity.adapters.repositories import (
    SqlEmergencyContacts,
    SqlLoginCodes,
    SqlMemberships,
    SqlOrganisations,
    SqlSessions,
    SqlUsers,
)
from app.features.identity.adapters.secrets import (
    Argon2Passwords,
    EncryptedTaxIds,
    KeyedCodes,
    RandomOrganisationCodes,
    RandomTokens,
)
from app.features.identity.adapters.sign_in_log import LoggedRefusals
from app.features.identity.adapters.staff_notices import SqlStaffNotices
from app.features.identity.adapters.staff_requests import (
    SqlStaffRequests,
    StaffRulesFromSettings,
)
from app.features.identity.commands.account import AccountCommands
from app.features.identity.commands.codes import CodeCommands
from app.features.identity.commands.documents import DocumentCommands
from app.features.identity.commands.emergency import NamingSomebody
from app.features.identity.commands.emergency_admin import EmergencyAdminCommands
from app.features.identity.commands.first_admin import FirstAdminCommands
from app.features.identity.commands.looks import LookRule, LookRules, Looks, ManyLooks
from app.features.identity.commands.members import MemberCommands
from app.features.identity.commands.organisations import OrganisationCommands
from app.features.identity.commands.review import SellerReviews
from app.features.identity.commands.sign_in import PasswordCheck, SignInCommands
from app.features.identity.commands.staff_notices import StaffNoticeCommands
from app.features.identity.commands.staff_requests import StaffRequestCommands
from app.features.identity.commands.throttle import Quota, SignInThrottle
from app.features.identity.domain.emergency import NamedPerson
from app.features.identity.domain.notices import Notice
from app.features.identity.domain.roles import ADMINISTRATORS, OrganisationKind, Role
from app.features.identity.domain.staff import APPROVERS
from app.features.identity.events import NOTICE_DUE
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import Codes, DocumentStore, Passwords, TaxIds, Tokens
from app.features.identity.queries import (
    IdentityQueries,
    administrators_of_sellers,
    holders_of_staff_role,
    staff_hold,
)
from app.features.identity.queries.invitations import Invitations
from app.features.identity.queries.staff import StaffQueries
from app.features.settings.queries import (
    INVITATIONS_VALID_DAYS,
    STAFF_DAY_LOOKS_AT_MOST,
    STAFF_DAY_LOOKS_TOLD_AFTER,
    STAFF_IDLE_MINUTES,
    STAFF_LOOKS_AT_MOST,
    STAFF_LOOKS_TOLD_AFTER,
    SqlSettingValues,
)
from app.shared.access import Permission
from app.shared.clock import Clock
from app.shared.keys import KeyRing
from app.shared.limits import RateLimiter
from app.shared.ports import Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret
from app.shared.settings import Settings
from app.shared.uow import Transactions, UnitOfWork


def _staff_rules(uow: UnitOfWork) -> StaffRulesFromSettings:
    def still_holds(person_id: UUID, permission: Permission) -> bool:
        return staff_hold(uow.session, [person_id], permission)

    return StaffRulesFromSettings(uow.session, still_holds)


def _invitations(database: Database, now: datetime) -> Invitations:
    days = SqlSettingValues(database).value(INVITATIONS_VALID_DAYS, now)
    return Invitations(timedelta(days=days), now)


def rest_of_staff(database: Database, now: datetime) -> timedelta:
    return timedelta(minutes=SqlSettingValues(database).value(STAFF_IDLE_MINUTES, now))


@dataclass(frozen=True)
class Identity:
    """The feature's long-lived tools, built once when the application starts."""

    passwords: Passwords
    tokens: Tokens
    codes: Codes
    tax_ids: TaxIds
    limiter: RateLimiter
    policy: IdentityPolicy
    rest: Callable[[Database, datetime], timedelta] = rest_of_staff

    @property
    def quota(self) -> Quota:
        return Quota(self.limiter)

    def throttle(self, transactions: Transactions, clock: Clock) -> SignInThrottle:
        return SignInThrottle(self.quota, SqlSignInLookups(transactions, clock))

    def password_check(self, transactions: Transactions, clock: Clock) -> PasswordCheck:
        return PasswordCheck(SqlSignInLookups(transactions, clock), self.passwords)

    def authenticator(self, transactions: Transactions, clock: Clock) -> SessionAuthenticator:
        return SessionAuthenticator(transactions, clock, self.tokens, self.rest)

    def sign_in(self, uow: UnitOfWork) -> SignInCommands:
        return SignInCommands(
            uow.context,
            SqlUsers(uow.session),
            SqlSessions(uow.session),
            SqlLoginCodes(uow.session),
            SqlMemberships(uow.session),
            self.passwords,
            self.tokens,
            self.codes,
            uow.audit,
            uow.outbox,
            self.quota,
            LoggedRefusals(),
        )

    def account(self, uow: UnitOfWork) -> AccountCommands:
        return AccountCommands(
            uow.context,
            SqlUsers(uow.session),
            SqlSessions(uow.session),
            SqlMemberships(uow.session),
            self.passwords,
            self.tokens,
            uow.audit,
            uow.outbox,
            self.policy,
        )

    def organisations(self, uow: UnitOfWork) -> OrganisationCommands:
        return OrganisationCommands(
            uow.context,
            SqlUsers(uow.session),
            SqlOrganisations(uow.session),
            SqlMemberships(uow.session),
            self.tax_ids,
            RandomOrganisationCodes(),
            uow.audit,
            self.policy,
            self.quota,
        )

    def seller_reviews(self, uow: UnitOfWork) -> SellerReviews:
        return SellerReviews(
            uow.context,
            SqlOrganisations(uow.session),
            SqlMemberships(uow.session),
            SqlDocuments(uow.session),
            SqlDecisionLog(uow.session),
            uow.audit,
            self.policy,
        )

    def documents(self, uow: UnitOfWork, store: DocumentStore) -> DocumentCommands:
        return DocumentCommands(
            uow.context,
            SqlOrganisations(uow.session),
            SqlDocuments(uow.session),
            store,
            uow.audit,
            self.policy,
        )

    def first_admin(self, uow: UnitOfWork) -> FirstAdminCommands:
        return FirstAdminCommands(
            uow.context,
            SqlUsers(uow.session),
            SqlOrganisations(uow.session),
            SqlMemberships(uow.session),
            self.passwords,
            RandomOrganisationCodes(),
            uow.audit,
        )

    def members(self, uow: UnitOfWork) -> MemberCommands:
        return MemberCommands(
            uow.context,
            SqlUsers(uow.session),
            SqlOrganisations(uow.session),
            SqlMemberships(uow.session),
            uow.audit,
            uow.outbox,
            self.policy,
            self.quota,
            SqlStaffRequests(uow.session),
            SqlStaffNotices(uow.session),
            _staff_rules(uow),
        )

    def staff_requests(self, uow: UnitOfWork) -> StaffRequestCommands:
        return StaffRequestCommands(
            uow.context,
            SqlStaffRequests(uow.session),
            self.members(uow),
            _staff_rules(uow),
            SqlStaffNotices(uow.session),
            uow.audit,
            self.policy,
            lambda besides: _tell_approvers(uow, besides, Notice.NEW_APPROVER),
        )

    def looks(self, transactions: Transactions, limiter: RateLimiter) -> Looks:
        def rules(now: datetime) -> LookRules:
            with transactions.sessions() as session:
                keys = (
                    STAFF_LOOKS_TOLD_AFTER,
                    STAFF_LOOKS_AT_MOST,
                    STAFF_DAY_LOOKS_TOLD_AFTER,
                    STAFF_DAY_LOOKS_AT_MOST,
                )
                found = SqlSettingValues(session).values(keys, now)
            tell, most, tell_in_a_day, most_in_a_day = (found[key.name] for key in keys)
            return LookRules(LookRule(tell, most), LookRule(tell_in_a_day, most_in_a_day))

        def tell_others(
            context: RequestContext, person_id: UUID, looks: int, *, in_a_day: bool
        ) -> None:
            with transactions.begin(context) as uow:
                ManyLooks(
                    uow.context,
                    SqlUsers(uow.session),
                    SqlStaffNotices(uow.session),
                    uow.audit,
                    lambda about: _tell_approvers(uow, {about}, Notice.MANY_PARCELS),
                ).notice(person_id, looks, in_a_day=in_a_day)

        return Looks(limiter, rules, tell_others)

    def staff_notices(self, uow: UnitOfWork) -> StaffNoticeCommands:
        return StaffNoticeCommands(
            uow.context, SqlStaffNotices(uow.session), uow.audit, self.policy
        )

    def emergency_admin(self, uow: UnitOfWork) -> EmergencyAdminCommands:
        return EmergencyAdminCommands(
            uow.context,
            SqlUsers(uow.session),
            SqlSessions(uow.session),
            SqlOrganisations(uow.session),
            SqlMemberships(uow.session),
            SqlStaffRequests(uow.session),
            SqlStaffNotices(uow.session),
            self.passwords,
            uow.audit,
            uow.outbox,
            self.policy,
        )

    def naming_somebody(self, uow: UnitOfWork) -> NamingSomebody:
        contacts = SqlEmergencyContacts(uow.session)
        return NamingSomebody(uow.context, contacts, uow.audit, self.policy)

    def staff_queries(self, database: Database, now: datetime) -> StaffQueries:
        return StaffQueries(database, self.policy, _invitations(database, now))

    def queries(self, database: Database, now: datetime) -> IdentityQueries:
        return IdentityQueries(
            database,
            SqlOrganisations(database),
            self.tax_ids,
            self.tokens,
            self.policy,
            _invitations(database, now),
        )


def build_identity(settings: Settings, limiter: RateLimiter) -> Identity:
    ring = settings.login_code_key_ring
    return Identity(
        passwords=Argon2Passwords(),
        tokens=RandomTokens(),
        codes=KeyedCodes(ring),
        tax_ids=EncryptedTaxIds(settings.tax_id_key_ring, settings.tax_id_index_secret),
        limiter=limiter,
        policy=IdentityPolicy(),
    )


def sign_in_codes(keys: KeyRing) -> Codes:
    return KeyedCodes(keys)


def code_commands(uow: UnitOfWork, codes: Codes) -> CodeCommands:
    return CodeCommands(
        uow.context, SqlUsers(uow.session), SqlLoginCodes(uow.session), codes, uow.audit
    )


def signed_in_recently(uow: UnitOfWork, token: Secret) -> bool:
    """For a change that a stolen or forgotten sign-in must not be enough for."""
    session = SqlSessions(uow.session).by_token_locked(RandomTokens().hash(token))
    return session is not None and session.is_fresh(uow.context.now())


def _tell_approvers(uow: UnitOfWork, besides: Collection[UUID], notice: Notice) -> None:
    """Everyone who can approve a colleague, but not those who know already."""
    for person_id in holders_of_staff_role(uow.session, APPROVERS):
        if person_id not in besides:
            payload = {"notice": notice.value}
            uow.outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", person_id))


def tell_staff_of_a_search(uow: UnitOfWork) -> None:
    """Whoever can do something about somebody who tries parcel numbers one after the other."""
    _tell_who_runs_the_platform(uow, Notice.WAY_IN_SEARCHED)


def tell_staff_of_many_phone_checks(uow: UnitOfWork) -> None:
    _tell_who_runs_the_platform(uow, Notice.MANY_PHONE_CHECKS)


def _tell_who_runs_the_platform(uow: UnitOfWork, notice: Notice) -> None:
    roles = (Role.SYSTEM_ADMIN, Role.OPERATIONS)
    for person_id in holders_of_staff_role(uow.session, roles):
        payload = {"notice": notice.value}
        uow.outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", person_id))


def tell_till_changed(uow: UnitOfWork, seller_id: UUID) -> int:
    """Every administrator of the seller, whoever made the change."""
    role = ADMINISTRATORS[OrganisationKind.SELLER]
    people = SqlMemberships(uow.session).active_holders(seller_id, role)
    for user_id in people:
        payload = {"notice": Notice.TILL_CHANGED.value}
        uow.outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", user_id))
    return len(people)


def tell_terms_change(uow: UnitOfWork, host_id: UUID) -> int:
    """Everybody who works at the shops of this host."""
    people = SqlMemberships(uow.session).active_holders(host_id, Role.POINT_STAFF)
    for user_id in people:
        payload = {"notice": Notice.TERMS_WILL_CHANGE.value}
        uow.outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", user_id))
    return len(people)


def tell_sellers_of_terms(uow: UnitOfWork, after: UUID | None, limit: int) -> UUID | None:
    """Every person who can bind an active seller, some at a time. The last one, or None."""
    people = administrators_of_sellers(uow.session, after, limit)
    for person_id in people:
        payload = {"notice": Notice.SELLER_TERMS.value}
        uow.outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", person_id))
    return people[-1] if people else None


class TellAboutClaims:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def tell_administrators(self) -> None:
        """The owner has to know of it."""
        self._tell(
            holders_of_staff_role(self._uow.session, [Role.SYSTEM_ADMIN]), Notice.GRAVE_CLAIM
        )

    def tell_who_decides(self) -> None:
        self._tell(holders_of_staff_role(self._uow.session, [Role.FINANCE]), Notice.CLAIMS_WAIT)

    def tell_seller(self, seller_id: UUID) -> None:
        role = ADMINISTRATORS[OrganisationKind.SELLER]
        people = SqlMemberships(self._uow.session).active_holders(seller_id, role)
        self._tell(people, Notice.CLAIM_ANSWERED)

    def _tell(self, people: Collection[UUID], notice: Notice) -> None:
        for person_id in people:
            payload = {"notice": notice.value}
            self._uow.outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", person_id))


def tell_hold_overdue(uow: UnitOfWork) -> None:
    for person_id in holders_of_staff_role(uow.session, [Role.OPERATIONS]):
        payload = {"notice": Notice.HOLD_OVERDUE.value}
        uow.outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", person_id))


def tell_phone_on_hold(uow: UnitOfWork, user_id: UUID) -> None:
    payload = {"notice": Notice.PHONE_ON_HOLD.value}
    uow.outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", user_id))


def tell_made_answerable(uow: UnitOfWork, people: Collection[UUID]) -> None:
    for person_id in people:
        payload = {"notice": Notice.MADE_ANSWERABLE.value}
        uow.outbox.enqueue(NOTICE_DUE, payload, subject=Subject("user", person_id))


def named_person_of(uow: UnitOfWork, user_id: UUID) -> NamedPerson | None:
    """Only for somebody who looks for a person that fell silent."""
    return SqlEmergencyContacts(uow.session).of(user_id)


def phone_of(uow: UnitOfWork, user_id: UUID) -> Secret | None:
    user = SqlUsers(uow.session).by_id_locked(user_id)
    return Secret(user.phone) if user and user.phone else None
