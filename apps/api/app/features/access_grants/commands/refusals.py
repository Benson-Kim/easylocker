from collections.abc import Iterator
from contextlib import contextmanager

from app.features.access_grants.domain.errors import (
    AccessGrantError,
    GrantNotLiveError,
    TooManyCodesError,
)
from app.features.access_grants.domain.needs import ParcelFacts
from app.shared.errors import Conflict, ValidationFailed


@contextmanager
def refusals() -> Iterator[None]:
    """Turns what the domain refuses into answers. The domain's own messages hold no secrets, but
    they are written for programmers, so none is passed on."""
    try:
        yield
    except GrantNotLiveError:
        raise Conflict(
            "This code was already used or replaced.", code=GrantNotLiveError.code
        ) from None
    except TooManyCodesError:
        raise Conflict(
            "No more codes can be made for this hand-off until support has checked the parties.",
            code=TooManyCodesError.code,
        ) from None
    except AccessGrantError as error:
        raise ValidationFailed(code=error.code) from None


def require_no_hold(parcel: ParcelFacts) -> None:
    """The same words whatever the reason is."""
    if parcel.is_on_hold:
        raise Conflict("This parcel cannot move for now.", code="parcel_on_hold")
