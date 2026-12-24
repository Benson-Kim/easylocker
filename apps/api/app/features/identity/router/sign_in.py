from collections.abc import Callable
from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.features.identity.commands.sign_in import CodeSignIn, PasswordSignIn, SignedIn
from app.features.identity.domain.contact import email_address, phone_number
from app.features.identity.domain.login_code import VALID_FOR
from app.features.identity.router.shared import Code, CurrentIdentity, Email, Password, Phone
from app.features.identity.wiring import Identity
from app.shared.http.access import open_to_everyone
from app.shared.http.client_address import CurrentAddress
from app.shared.http.dependencies import RequestModel
from app.shared.http.writes import AnonymousWrites, Reload, Replay, replays
from app.shared.outcomes import Refused
from app.shared.secret import Secret
from app.shared.uow import UnitOfWork

router = APIRouter(prefix="/sign-in", tags=["sign-in"], dependencies=[open_to_everyone()])


class SentPassword(RequestModel):
    email: Email
    password: Password


class SentPhone(RequestModel):
    phone: Phone


class SentCode(RequestModel):
    phone: Phone
    code: Code


class CodeRequestView(BaseModel):
    valid_for_seconds: int = Field(description="How long a code works, if one was sent.")


class SignInView(BaseModel):
    sign_in_id: UUID
    token: str = Field(description="Send it as a bearer token. It is shown only here.")
    expires_at: datetime


ONE_LIVE_TOKEN = Replay.rebuilt(lambda result: {"sign_in_id": str(result.sign_in_id)})


def _shown(result: SignedIn) -> SignInView:
    return SignInView(
        sign_in_id=result.sign_in_id, token=result.token.reveal(), expires_at=result.expires_at
    )


def _answered(
    attempt: Callable[[UnitOfWork], SignedIn | Refused],
) -> Callable[[UnitOfWork], SignInView | Refused]:
    def work(uow: UnitOfWork) -> SignInView | Refused:
        result = attempt(uow)
        return result if isinstance(result, Refused) else _shown(result)

    return work


def _resumed(identity: Identity) -> Reload:
    return lambda uow, kept: _shown(identity.sign_in(uow).resume(UUID(kept["sign_in_id"])))


@router.post("/password", response_model=SignInView)
@replays(ONE_LIVE_TOKEN)
def sign_in_with_password(
    sent: SentPassword, writes: AnonymousWrites, identity: CurrentIdentity, address: CurrentAddress
) -> Any:
    email = email_address(sent.email)
    identity.throttle.password(email, address.neighbourhood)
    command = PasswordSignIn(email, Secret(sent.password.get_secret_value()), address.value)
    return writes.run(
        _answered(lambda uow: identity.sign_in(uow).with_password(command)),
        view=SignInView,
        reload=_resumed(identity),
    )


@router.post("/code-requests", status_code=202, response_model=CodeRequestView)
def request_sign_in_code(
    sent: SentPhone, writes: AnonymousWrites, identity: CurrentIdentity, address: CurrentAddress
) -> Any:
    """The answer is the same whether or not the number has an account."""
    phone = phone_number(sent.phone)
    identity.throttle.code_request(phone, address.neighbourhood)

    def work(uow: UnitOfWork) -> CodeRequestView:
        identity.sign_in(uow).request_code(phone)
        return CodeRequestView(valid_for_seconds=int(VALID_FOR.total_seconds()))

    return writes.run(work, view=CodeRequestView, status_code=202)


@router.post("/code", response_model=SignInView)
@replays(ONE_LIVE_TOKEN)
def sign_in_with_code(
    sent: SentCode, writes: AnonymousWrites, identity: CurrentIdentity, address: CurrentAddress
) -> Any:
    phone = phone_number(sent.phone)
    identity.throttle.code(phone, address.neighbourhood)
    command = CodeSignIn(phone, Secret(sent.code.get_secret_value()), address.value)
    return writes.run(
        _answered(lambda uow: identity.sign_in(uow).with_code(command)),
        view=SignInView,
        reload=_resumed(identity),
    )
