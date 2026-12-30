from typing import Annotated, Any

from fastapi import Depends, Request
from pydantic import Field, SecretStr

from app.features.identity.commands.sign_in import PasswordCheck
from app.features.identity.commands.throttle import SignInThrottle
from app.features.identity.wiring import Identity
from app.shared.errors import Unauthenticated
from app.shared.http.actor import PresentedToken
from app.shared.http.dependencies import CurrentKernel
from app.shared.secret import Secret


def get_identity(request: Request) -> Identity:
    identity: Identity = request.app.state.identity
    return identity


def own_token(token: PresentedToken) -> Secret:
    if token is None:
        raise Unauthenticated
    return token


CurrentIdentity = Annotated[Identity, Depends(get_identity)]


def get_throttle(identity: CurrentIdentity, kernel: CurrentKernel) -> SignInThrottle:
    return identity.throttle(kernel.transactions, kernel.clock)


def get_password_check(identity: CurrentIdentity, kernel: CurrentKernel) -> PasswordCheck:
    return identity.password_check(kernel.transactions, kernel.clock)


Throttle = Annotated[SignInThrottle, Depends(get_throttle)]
CheckPassword = Annotated[PasswordCheck, Depends(get_password_check)]
OwnToken = Annotated[Secret, Depends(own_token)]

Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Name = Annotated[str, Field(min_length=1, max_length=200)]
Phone = Annotated[str, Field(min_length=4, max_length=32, examples=["0712 345 678"])]
Email = Annotated[str, Field(min_length=3, max_length=254)]
Password = Annotated[SecretStr, Field(min_length=1, max_length=128)]
Reason = Annotated[
    str,
    Field(
        min_length=5,
        max_length=300,
        description=(
            "Needed when platform staff change the people of another organisation. It is kept for"
            " good, so leave out names, numbers and other personal details."
        ),
    ),
]
Code = Annotated[SecretStr, Field(min_length=6, max_length=6)]


def kept_id(result: Any) -> dict[str, str]:
    """What a repeated request needs to load its answer again."""
    return {"id": str(result.id)}
