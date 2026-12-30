from datetime import timedelta

from app.shared.errors import Forbidden
from app.shared.request_context import RequestContext


def require_fresh_sign_in(context: RequestContext, within: timedelta) -> None:
    """For a step that a stolen or forgotten sign-in must not be enough for."""
    signed_in_at = context.actor.signed_in_at
    if signed_in_at is None or context.now() - signed_in_at >= within:
        raise Forbidden("Sign in again, then do this right away.", code="proof_needed")
