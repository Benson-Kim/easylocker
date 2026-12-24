from typing import Annotated, Any

from fastapi import Depends, Request
from pydantic import Field, SecretStr

from app.features.identity.wiring import Identity
from app.shared.errors import Unauthenticated
from app.shared.http.actor import PresentedToken
from app.shared.secret import Secret


def get_identity(request: Request) -> Identity:
    identity: Identity = request.app.state.identity
    return identity


def own_token(token: PresentedToken) -> Secret:
    if token is None:
        raise Unauthenticated
    return token


CurrentIdentity = Annotated[Identity, Depends(get_identity)]
OwnToken = Annotated[Secret, Depends(own_token)]

Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Name = Annotated[str, Field(min_length=1, max_length=200)]
Phone = Annotated[str, Field(min_length=4, max_length=32, examples=["0712 345 678"])]
Email = Annotated[str, Field(min_length=3, max_length=254)]
Password = Annotated[SecretStr, Field(min_length=1, max_length=128)]
Code = Annotated[SecretStr, Field(min_length=6, max_length=6)]


def kept_id(result: Any) -> dict[str, str]:
    """What a repeated request needs to load its answer again."""
    return {"id": str(result.id)}
