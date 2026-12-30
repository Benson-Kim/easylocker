from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4

from app.features.identity.commands.throttle import Quota
from app.features.identity.domain.limits import CODE_REQUESTS_WITH_PASSWORD
from app.features.identity.domain.login_code import COUNTED_FOR, LoginCode, may_still_guess
from app.features.identity.domain.session import Method, Session
from app.features.identity.domain.session_length import length_for
from app.features.identity.domain.user import User
from app.features.identity.events import SIGN_IN_CODE_REQUESTED
from app.features.identity.ports import (
    Codes,
    LoginCodes,
    Memberships,
    Passwords,
    Sessions,
    SignInLog,
    SignInLookups,
    Tokens,
    Users,
)
from app.shared.errors import Conflict, Unauthenticated
from app.shared.outcomes import Refused
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


@dataclass(frozen=True)
class PasswordProof:
    """The result of the slow hash, and the stored hash it was compared with."""

    right: bool
    seen: str | None = field(repr=False)
    stronger: str | None = field(repr=False)


class PasswordCheck:
    """Runs the slow hash before the sign-in's transaction opens, so that tries on one account do
    not queue behind each other and show that it exists. An unknown email costs the same hash."""

    def __init__(self, lookups: SignInLookups, passwords: Passwords) -> None:
        self._lookups = lookups
        self._passwords = passwords

    def check(self, email: str, password: Secret) -> PasswordProof:
        seen = self._lookups.password_hash(email)
        right = self._passwords.matches(seen, password)
        outdated = right and seen is not None and self._passwords.is_outdated(seen)
        return PasswordProof(right, seen, self._passwords.hash(password) if outdated else None)


@dataclass(frozen=True)
class PasswordSignIn:
    email: str
    password: Secret
    proof: PasswordProof
    code: Secret | None
    address: str | None


@dataclass(frozen=True)
class CodeSignIn:
    phone: str
    code: Secret
    address: str | None
    known_place: bool


@dataclass(frozen=True)
class SignedIn:
    sign_in_id: UUID
    token: Secret
    expires_at: datetime


def refused_sign_in() -> Refused:
    """One answer for a wrong secret, an unknown account and a disabled one."""
    return Refused(
        Unauthenticated(
            "That did not work. Check what you typed, or ask for a new code.",
            code="sign_in_failed",
        )
    )


class SignInCommands:
    """Sign-in for people who are not signed in yet. Staff need their password and a code together.

    A code for an account that does not exist is tried on a decoy that goes through the same
    steps, so neither the answer nor the time it takes gives it away."""

    def __init__(
        self,
        context: RequestContext,
        users: Users,
        sessions: Sessions,
        login_codes: LoginCodes,
        memberships: Memberships,
        passwords: Passwords,
        tokens: Tokens,
        codes: Codes,
        audit: AuditTrail,
        outbox: Outbox,
        quota: Quota,
        log: SignInLog,
    ) -> None:
        self._context = context
        self._users = users
        self._sessions = sessions
        self._login_codes = login_codes
        self._memberships = memberships
        self._passwords = passwords
        self._tokens = tokens
        self._codes = codes
        self._audit = audit
        self._outbox = outbox
        self._quota = quota
        self._log = log

    def request_code(self, phone: str) -> None:
        """Queues the same event for any number. The worker sends nothing for an unknown one."""
        self._queue_code(self._users.id_of_phone(phone) or uuid4())

    def _queue_code(self, user_id: UUID) -> None:
        self._outbox.enqueue(
            SIGN_IN_CODE_REQUESTED,
            {"requested_at": self._context.now().isoformat()},
            subject=Subject("user", user_id),
        )

    def with_password(self, command: PasswordSignIn) -> SignedIn | Refused:
        if not command.proof.right:
            return self._refuse(Method.PASSWORD, "wrong_password")
        user = self._users.by_email_locked(command.email)
        if user is None or not self._is_still_right(user, command):
            return self._refuse(Method.PASSWORD, "password_just_changed")
        if not user.may_sign_in:
            return self._refuse(Method.PASSWORD, "disabled", user.id)
        if command.proof.stronger is not None:
            user.strengthen_hash(command.proof.stronger)
        if command.code is not None:
            if not self._spend_code(user, command.code, trusted=True):
                return self._refuse(Method.PASSWORD_AND_CODE, "wrong_code", user.id)
            return self._open(user, Method.PASSWORD_AND_CODE, command.address)
        if self._memberships.is_staff(user.id):
            return self._ask_for_code(user)
        return self._open(user, Method.PASSWORD, command.address)

    def _is_still_right(self, user: User, command: PasswordSignIn) -> bool:
        """The stored hash may have been replaced since the check: by a new password, or by a
        stronger hash of the same one."""
        return user.password_hash == command.proof.seen or self._passwords.matches(
            user.password_hash, command.password
        )

    def _ask_for_code(self, user: User) -> Refused:
        """Sent to whoever knows the password, so strangers asking for codes cannot use up this
        person's turn."""
        if self._quota.spend_if_left(str(user.id), *CODE_REQUESTS_WITH_PASSWORD):
            self._queue_code(user.id)
        return Refused(
            Unauthenticated(
                "We sent a code to your phone. Enter it together with your password.",
                code="code_needed",
            )
        )

    def with_code(self, command: CodeSignIn) -> SignedIn | Refused:
        now = self._context.now()
        self._login_codes.queue_for(command.phone)
        known = self._users.by_phone_locked(command.phone)
        user = known or User.decoy(uuid4(), now)
        if not self._spend_code(user, command.code, trusted=command.known_place):
            return self._refuse(Method.CODE, "wrong_code", known.id if known else None)
        if not user.may_sign_in:
            return self._refuse(Method.CODE, "disabled", user.id)
        if self._memberships.is_staff(user.id):
            return Refused(
                Unauthenticated(
                    "Sign in with your email and password. We then send you a new code.",
                    code="password_needed",
                )
            )
        return self._open(user, Method.CODE, command.address)

    def _spend_code(self, user: User, sent: Secret, *, trusted: bool) -> bool:
        now = self._context.now()
        code = self._login_codes.live_locked(user.id) or LoginCode.decoy(uuid4(), user.id, now)
        wrong_today = self._login_codes.wrong_tries_since(user.id, now - COUNTED_FOR)
        matches = self._codes.matches(code, sent)
        right = may_still_guess(wrong_today, trusted=trusted) and code.try_with(matches, now)
        self._login_codes.save(code)
        return right

    def _refuse(self, method: Method, cause: str, user_id: UUID | None = None) -> Refused:
        self._log.refused(method.value, cause, user_id)
        return refused_sign_in()

    def _open(self, user: User, method: Method, address: str | None) -> SignedIn:
        now = self._context.now()
        user.record_sign_in(now)
        self._users.save_sign_in(user)
        token, token_hash = self._tokens.new()
        session = Session.open(
            uuid4(),
            user.id,
            token_hash,
            method,
            now,
            lasts=length_for(self._memberships.roles_of(user.id)),
            organisation_id=self._memberships.first_organisation_of(user.id),
            created_ip=address,
        )
        self._sessions.add(session)
        self._record(
            "user.signed_in", user.id, {"method": method.value, "sign_in_id": str(session.id)}
        )
        return SignedIn(session.id, token, session.expires_at)

    def resume(self, sign_in_id: UUID) -> SignedIn:
        """Answers a repeated sign-in whose first answer was lost, with a new token."""
        session = self._sessions.by_id_locked(sign_in_id)
        if session is None:
            raise Conflict("Sign in again to continue.", code="sign_in_again")
        token, token_hash = self._tokens.new()
        session.reissue(token_hash, self._context.now())
        self._sessions.save(session)
        self._record("user.sign_in_resumed", session.user_id, {"sign_in_id": str(session.id)})
        return SignedIn(session.id, token, session.expires_at)

    def _record(self, action: str, user_id: UUID, snapshot: dict[str, str]) -> None:
        self._audit.record(AuditRecord(action, Subject("user", user_id), snapshot))
