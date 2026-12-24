from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from app.features.identity.domain.login_code import LoginCode
from app.features.identity.domain.session import Method, Session
from app.features.identity.domain.user import User
from app.features.identity.events import SIGN_IN_CODE_REQUESTED
from app.features.identity.ports import (
    Codes,
    LoginCodes,
    Memberships,
    Passwords,
    Sessions,
    Tokens,
    Users,
)
from app.shared.errors import Conflict, Unauthenticated
from app.shared.outcomes import Refused
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


@dataclass(frozen=True)
class PasswordSignIn:
    email: str
    password: Secret
    address: str | None


@dataclass(frozen=True)
class CodeSignIn:
    phone: str
    code: Secret
    address: str | None


@dataclass(frozen=True)
class SignedIn:
    sign_in_id: UUID
    token: Secret
    expires_at: datetime


def refused_sign_in() -> Refused:
    """One answer for a wrong secret, an unknown account, a locked one and a disabled one."""
    return Refused(
        Unauthenticated(
            "That did not work. Check what you typed. After several wrong tries, wait 15 minutes.",
            code="sign_in_failed",
        )
    )


class SignInCommands:
    """Sign-in for people who are not signed in yet.

    An account that does not exist is replaced by a decoy that goes through the same steps, the
    slow password hash included, so neither the answer nor the time it takes gives it away."""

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

    def request_code(self, phone: str) -> None:
        """Queues the same event for any number. The worker sends nothing for an unknown one."""
        user_id = self._users.id_of_phone(phone) or uuid4()
        self._outbox.enqueue(
            SIGN_IN_CODE_REQUESTED,
            {"requested_at": self._context.now().isoformat()},
            subject=Subject("user", user_id),
        )

    def with_password(self, command: PasswordSignIn) -> SignedIn | Refused:
        now = self._context.now()
        user = self._users.by_email_locked(command.email) or User.decoy(uuid4(), now)
        right = self._passwords.matches(user.password_hash, command.password)
        if right and user.password_hash and self._passwords.is_outdated(user.password_hash):
            user.strengthen_hash(self._passwords.hash(command.password))
        return self._finish(user, right, Method.PASSWORD, command.address)

    def with_code(self, command: CodeSignIn) -> SignedIn | Refused:
        now = self._context.now()
        user = self._users.by_phone_locked(command.phone) or User.decoy(uuid4(), now)
        code = self._login_codes.live_locked(user.id) or LoginCode.decoy(uuid4(), user.id, now)
        right = code.try_with(self._codes.matches(code, command.code), now)
        self._login_codes.save(code)
        return self._finish(user, right, Method.CODE, command.address)

    def _finish(
        self, user: User, right: bool, method: Method, address: str | None
    ) -> SignedIn | Refused:
        now = self._context.now()
        if not (right and user.may_sign_in(now)):
            locked = user.record_failure(now)
            self._users.save_sign_in(user)
            if locked:
                self._record("user.locked", user.id, {"method": method.value})
            return refused_sign_in()
        user.record_sign_in(now)
        self._users.save_sign_in(user)
        token, token_hash = self._tokens.new()
        session = Session.open(
            uuid4(),
            user.id,
            token_hash,
            method,
            now,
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
