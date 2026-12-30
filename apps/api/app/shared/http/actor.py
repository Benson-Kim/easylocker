from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.shared.http.kernel import Kernel, get_kernel
from app.shared.request_context import Actor
from app.shared.secret import Secret

_bearer = HTTPBearer(auto_error=False, scheme_name="SignIn")


def presented_token(
    sent: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Secret | None:
    return Secret(sent.credentials) if sent else None


PresentedToken = Annotated[Secret | None, Depends(presented_token)]


def current_person(kernel: Annotated[Kernel, Depends(get_kernel)], token: PresentedToken) -> Actor:
    return kernel.authenticate(token)


CurrentPerson = Annotated[Actor, Depends(current_person)]
