from dataclasses import dataclass
from uuid import UUID

from app.features.identity.commands.sign_in import refused_sign_in
from app.features.identity.domain.notices import Notice
from app.features.identity.domain.session import Session
from app.features.identity.domain.user import check_new_password
from app.features.identity.events import NOTICE_DUE
from app.features.identity.policy import IdentityPolicy
from app.features.identity.ports import Memberships, Passwords, Sessions, Tokens, Users
from app.shared.errors import Forbidden, NotFound, Unauthenticated
from app.shared.outcomes import Refused
from app.shared.ports import AuditRecord, AuditTrail, Outbox, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


@dataclass(frozen=True)
class SetPasswordSignIn:
    email: str
    new_password: Secret
    current_password: Secret | None


class AccountCommands:
    """What a signed-in person does to their own account. token is the one they signed in with."""

    def __init__(
        self,
        context: RequestContext,
        users: Users,
        sessions: Sessions,
        memberships: Memberships,
        passwords: Passwords,
        tokens: Tokens,
        audit: AuditTrail,
        outbox: Outbox,
        policy: IdentityPolicy,
    ) -> None:
        self._context = context
        self._users = users
        self._sessions = sessions
        self._memberships = memberships
        self._passwords = passwords
        self._tokens = tokens
        self._audit = audit
        self._outbox = outbox
        self._policy = policy

    def permit(self) -> None:
        self._policy.own_account(self._context.actor)

    def switch_organisation(self, token: Secret, organisation_id: UUID) -> None:
        session = self._session(token)
        if not self._memberships.is_active_in(session.user_id, organisation_id):
            raise NotFound("You do not belong to this organisation.", code="not_a_member")
        session.act_for(organisation_id, self._context.now())
        self._sessions.save(session)

    def sign_out(self, token: Secret) -> int:
        session = self._session(token)
        session.revoke(self._context.now())
        self._sessions.save(session)
        self._record("user.signed_out", session.user_id, {"sign_in_id": str(session.id)})
        return 1

    def sign_out_everywhere(self) -> int:
        user_id = self._own_id()
        ended = self._sessions.revoke_all(user_id, self._context.now())
        self._record("user.signed_out_everywhere", user_id, {"ended": ended})
        return ended

    def set_password_sign_in(self, token: Secret, command: SetPasswordSignIn) -> int | Refused:
        """Sets the email and password. It takes the current password, or a sign-in by phone code
        in the last few minutes, which is also how a forgotten password is replaced. Staff always
        need the current password, or their phone alone would be enough. Every session ends, this
        one too, so a stolen one does not outlive the change.

        The answer is the same when the email belongs to another account. Then nothing is changed,
        and only a message to the person's own phone says so."""
        now = self._context.now()
        user = self._users.by_id_locked(self._own_id())
        if user is None:
            raise Unauthenticated
        check_new_password(command.new_password, command.email)
        if command.current_password is not None:
            right = self._passwords.matches(user.password_hash, command.current_password)
            if not (right and user.may_sign_in):
                return refused_sign_in()
        elif self._memberships.is_staff(user.id) or not self._session(token).proves_phone(now):
            raise Forbidden(
                "Enter your current password, or sign in again with a code to your phone.",
                code="proof_needed",
            )
        before = user.version
        user.replace_password_sign_in(
            command.email, self._passwords.hash(command.new_password), now
        )
        changed = self._users.save_unless_email_taken(user, before)
        ended = self._sessions.revoke_all(user.id, now)
        subject = Subject("user", user.id)
        self._audit.record(
            AuditRecord(
                "user.credentials_changed" if changed else "user.credentials_not_changed",
                subject,
                {"ended": ended},
                version=user.version if changed else None,
            )
        )
        notice = Notice.PASSWORD_CHANGED if changed else Notice.EMAIL_NOT_ACCEPTED
        self._outbox.enqueue(NOTICE_DUE, {"notice": notice.value}, subject=subject)
        return ended

    def _own_id(self) -> UUID:
        user_id = self._context.actor.id
        if user_id is None:
            raise Unauthenticated
        return user_id

    def _session(self, token: Secret) -> Session:
        session = self._sessions.by_token_locked(self._tokens.hash(token))
        if session is None or not session.is_live(self._context.now()):
            raise Unauthenticated
        return session

    def _record(self, action: str, user_id: UUID, snapshot: dict[str, object]) -> None:
        self._audit.record(AuditRecord(action, Subject("user", user_id), snapshot))
