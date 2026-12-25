import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import ValidationFailed

_TILL = re.compile(r"[1-9][0-9]{4,6}")
_GAPS = re.compile(r"[\s-]")
SHOWN_DIGITS = 2


def till_number(typed: str) -> str:
    """Checks the form only. Whether the till exists, and whose it is, nobody checked."""
    number = _GAPS.sub("", typed)
    if not _TILL.fullmatch(number):
        raise ValidationFailed(
            "A till number has 5 to 7 digits. A phone or PayBill account does not work here.",
            code="invalid_till",
        )
    return number


@dataclass
class SellerTill:
    """Where the seller's recipients pay on delivery."""

    id: UUID
    seller_id: UUID
    number: str = field(repr=False)
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def first(cls, seller_id: UUID, number: str, now: datetime) -> "SellerTill":
        return cls(uuid4(), seller_id, number, 1, now, now)

    def change(self, number: str, now: datetime) -> None:
        self.number = number
        self.version += 1
        self.updated_at = now


def change_snapshot(before: str | None, after: str) -> dict[str, Any]:
    """Enough to tell two tills apart when a seller asks who changed it, and no more."""
    return {
        "before_ends_in": before[-SHOWN_DIGITS:] if before else None,
        "after_ends_in": after[-SHOWN_DIGITS:],
    }
