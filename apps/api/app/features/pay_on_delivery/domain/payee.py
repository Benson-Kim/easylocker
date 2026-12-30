import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from app.shared.errors import ValidationFailed
from easylocker_rules import normalise_phone

_TILL = re.compile(r"[1-9][0-9]{4,6}")
_GAPS = re.compile(r"[\s-]")
_NOT_IN_A_NAME = re.compile(
    r"://|@|www\.|\.(com|co|ke|me|ly|net|org|app|link|shop|site)\b", re.IGNORECASE
)
KENYA, KENYAN = "KE", "+254"
SHOWN_DIGITS = 2
NAME_LENGTH = range(2, 81)
DIGITS_IN_A_NAME = 4


class PayeeKind(str, Enum):
    """POCHI is Pochi la Biashara: a phone number that receives business payments, which the payer
    chooses in a menu of its own."""

    TILL = "TILL"
    POCHI = "POCHI"


def till_number(typed: str) -> str:
    """Checks the form only. Whether the till exists, and whose it is, nobody checked."""
    number = _GAPS.sub("", typed)
    if not _TILL.fullmatch(number):
        raise ValidationFailed(
            "A till number has 5 to 7 digits. A phone or PayBill account does not work here.",
            code="invalid_till",
        )
    return number


def pochi_number(typed: str) -> str:
    """Checks the form only. Nobody can look up whether a number has Pochi, so the seller says
    so."""
    number = normalise_phone(typed, KENYA)
    if number is None or not number.startswith(KENYAN):
        raise ValidationFailed(
            "Type the Kenyan mobile number of your Pochi la Biashara.", code="invalid_pochi"
        )
    return number


def payee_name(typed: str) -> str:
    """The name the buyer compares with what M-Pesa shows. It may not lead them to pay elsewhere,
    so it holds no number and no address."""
    name = " ".join(typed.split())
    digits = sum(letter.isdigit() for letter in name)
    if (
        len(name) not in NAME_LENGTH
        or not name.isprintable()
        or not any(letter.isalpha() for letter in name)
        or digits > DIGITS_IN_A_NAME
        or _NOT_IN_A_NAME.search(name)
    ):
        raise ValidationFailed(
            "Type the name as M-Pesa shows it, without a phone number or a link.",
            code="invalid_payee_name",
        )
    return name


@dataclass(frozen=True)
class Payee:
    """Where a seller's recipients pay on delivery. registered_name is what the seller typed, and
    None on a till that was set before names were asked."""

    kind: PayeeKind
    number: str = field(repr=False)
    registered_name: str | None = field(repr=False)

    @classmethod
    def till(cls, typed: str, name: str | None) -> "Payee":
        return cls(PayeeKind.TILL, till_number(typed), payee_name(name) if name else None)

    @classmethod
    def pochi(cls, typed: str, name: str | None, *, declared: bool) -> "Payee":
        number = pochi_number(typed)
        if not declared:
            raise ValidationFailed(
                "Say that this number receives payments with Pochi la Biashara. An ordinary"
                " personal number does not work here.",
                code="pochi_not_declared",
            )
        return cls(PayeeKind.POCHI, number, payee_name(name or ""))

    @property
    def ends_in(self) -> str:
        return self.number[-SHOWN_DIGITS:]

    @property
    def described(self) -> str:
        kind = "till" if self.kind is PayeeKind.TILL else "Pochi la Biashara"
        return f"{kind} ending {self.ends_in}"

    @property
    def public_number(self) -> str | None:
        """A Pochi number is somebody's phone number. Only who has to pay it sees all of it."""
        return self.number if self.kind is PayeeKind.TILL else None


def payee_from(till: str | None, pochi: str | None, name: str | None) -> Payee | None:
    if pochi is not None:
        return Payee(PayeeKind.POCHI, pochi, name)
    return Payee(PayeeKind.TILL, till, name) if till is not None else None


def stored_payee(payee: Payee | None) -> tuple[str | None, str | None, str | None]:
    """The till, the Pochi number and the name, as payee_from takes them."""
    if payee is None:
        return None, None, None
    if payee.kind is PayeeKind.POCHI:
        return None, payee.number, payee.registered_name
    return payee.number, None, payee.registered_name


@dataclass
class SellerPayee:
    id: UUID
    seller_id: UUID
    payee: Payee
    version: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def first(cls, seller_id: UUID, payee: Payee, now: datetime) -> "SellerPayee":
        return cls(uuid4(), seller_id, payee, 1, now, now)

    def change(self, payee: Payee, now: datetime) -> None:
        self.payee = payee
        self.version += 1
        self.updated_at = now


def change_snapshot(before: Payee | None, after: Payee) -> dict[str, Any]:
    """Enough to tell two payees apart when a seller asks who changed it, and no more."""
    return {
        "before_kind": before.kind.value if before else None,
        "before_ends_in": before.ends_in if before else None,
        "after_kind": after.kind.value,
        "after_ends_in": after.ends_in,
        "name_changed": before is not None and before.registered_name != after.registered_name,
    }
