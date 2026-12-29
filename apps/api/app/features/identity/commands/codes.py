from datetime import datetime
from uuid import UUID, uuid4

from app.features.identity.domain.login_code import VALID_FOR, LoginCode
from app.features.identity.ports import Codes, LoginCodes, SignInCode, Users
from app.shared.ports import AuditRecord, AuditTrail, Subject
from app.shared.request_context import RequestContext
from app.shared.secret import Secret


class CodeCommands:
    """Makes a code at the moment it is sent, so that nothing in between ever holds it."""

    def __init__(
        self,
        context: RequestContext,
        users: Users,
        login_codes: LoginCodes,
        codes: Codes,
        audit: AuditTrail,
    ) -> None:
        self._context = context
        self._users = users
        self._login_codes = login_codes
        self._codes = codes
        self._audit = audit

    def issue(self, user_id: UUID, requested_at: datetime) -> SignInCode | None:
        """A new code that replaces any earlier one. None when there is nobody to send it to, or
        the request is so old that the person has stopped waiting."""
        now = self._context.now()
        user = self._users.by_id_locked(user_id)
        if user is None or user.phone is None or not user.may_sign_in:
            return None
        if now - requested_at >= VALID_FOR:
            return None
        earlier = self._login_codes.live_locked(user.id)
        if earlier is not None:
            earlier.retire(now)
            self._login_codes.save(earlier)
        code_id = uuid4()
        code = self._codes.new(code_id, user.id)
        signed = self._codes.sign(code_id, user.id, code)
        self._login_codes.add(LoginCode.issue(code_id, user.id, signed, now))
        self._audit.record(AuditRecord("user.code_issued", Subject("user", user.id), {}))
        return SignInCode(code_id, Secret(user.phone), code, VALID_FOR)

    def again(self, user_id: UUID, code_id: UUID) -> SignInCode | None:
        """The same code, for another provider to send. None once it was used, replaced or has
        expired."""
        user = self._users.by_id_locked(user_id)
        live = self._login_codes.live_locked(user_id)
        if user is None or user.phone is None or live is None or live.id != code_id:
            return None
        code = self._codes.new(live.id, user_id)
        if self._context.now() >= live.expires_at or not self._codes.matches(live, code):
            return None
        return SignInCode(live.id, Secret(user.phone), code, VALID_FOR)
