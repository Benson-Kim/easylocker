from collections.abc import Callable
from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.features.identity.commands.sign_in import CodeSignIn, PasswordSignIn, SignedIn
from app.features.identity.domain.contact import email_address, phone_number
from app.features.identity.domain.login_code import VALID_FOR
from app.features.identity.router.shared import (
    CheckPassword,
    Code,
    CurrentIdentity,
    Email,
    Password,
    Phone,
    Throttle,
)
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
    code: Code | None = Field(
        None,
        description=(
            "Platform staff need one. Leave it out first: when the password is right, the refusal"
            " is code_needed and a code is on its way. Send both then, under a new key."
        ),
    )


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
    sent: SentPassword,
    writes: AnonymousWrites,
    identity: CurrentIdentity,
    address: CurrentAddress,
    throttle: Throttle,
    passwords: CheckPassword,
) -> Any:
    email = email_address(sent.email)
    throttle.password(email, address.neighbourhood)
    password = Secret(sent.password.get_secret_value())
    proof = passwords.check(email, password)
    code = Secret(sent.code.get_secret_value()) if sent.code is not None else None
    command = PasswordSignIn(email, password, proof, code, address.value)
    return writes.run(
        _answered(lambda uow: identity.sign_in(uow).with_password(command)),
        view=SignInView,
        reload=_resumed(identity),
    )


@router.post("/code-requests", status_code=202, response_model=CodeRequestView)
def request_sign_in_code(
    sent: SentPhone,
    writes: AnonymousWrites,
    identity: CurrentIdentity,
    address: CurrentAddress,
    throttle: Throttle,
) -> Any:
    """The answer is the same whether or not the number has an account."""
    phone = phone_number(sent.phone)
    throttle.code_request(phone, address.neighbourhood)

    def work(uow: UnitOfWork) -> CodeRequestView:
        identity.sign_in(uow).request_code(phone)
        return CodeRequestView(valid_for_seconds=int(VALID_FOR.total_seconds()))

    return writes.run(work, view=CodeRequestView, status_code=202)


@router.post("/code", response_model=SignInView)
@replays(ONE_LIVE_TOKEN)
def sign_in_with_code(
    sent: SentCode,
    writes: AnonymousWrites,
    identity: CurrentIdentity,
    address: CurrentAddress,
    throttle: Throttle,
) -> Any:
    """Platform staff are refused with password_needed, even when the code is right."""
    phone = phone_number(sent.phone)
    known_place = throttle.code(phone, address.neighbourhood)
    code = Secret(sent.code.get_secret_value())
    command = CodeSignIn(phone, code, address.value, known_place)
    return writes.run(
        _answered(lambda uow: identity.sign_in(uow).with_code(command)),
        view=SignInView,
        reload=_resumed(identity),
    )
