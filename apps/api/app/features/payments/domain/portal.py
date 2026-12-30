"""Reads the statement that a person exported from M-Pesa's portal. Whoever hands it in can have
changed it, so it proves nothing by itself: it shows where to look, and it never makes money."""

import csv
import io
import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from itertools import pairwise

from app.features.payments.domain.errors import PaymentError
from app.features.payments.domain.matching import ZONE

MOST_CHARACTERS = 2_000_000
MOST_ROWS = 20_000
ROWS_BEFORE_THE_TABLE = 30
MOST_CHARGE = Decimal(300)
"""A withdrawal above this is no charge, whatever it calls itself."""
SHOWN_ROWS = 5
NOT_TEXT = ("PK", "%PDF", "\xd0\xcf", "{\\rtf")

_RECEIPT = re.compile(r"[A-Z0-9]{8,14}")
_AMOUNT = re.compile(r"-?(?:[0-9]{1,10}|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{1,2})?")
_SHORT_CODE = re.compile(r"short\s*code\D{0,20}([0-9]{5,7})", re.IGNORECASE)
_FORMS = (
    "%Y-%m-%d %H:%M:%S",
    "%d-%m-%Y %H:%M:%S",
    "%d/%m/%Y %H:%M:%S",
    "%d.%m.%Y %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%d-%m-%Y %H:%M",
    "%d/%m/%Y %H:%M",
)
_NEEDED = ("receiptno", "completiontime", "paidin", "withdrawn")


class PortalProblem(str, Enum):
    NOT_A_TABLE = "not_a_table"
    TOO_LONG = "too_long"
    NO_HEADINGS = "no_headings"
    OTHER_SHORT_CODE = "other_short_code"
    UNREADABLE_ROWS = "unreadable_rows"
    WRONG_MONTH = "wrong_month"
    ROWS_DISAGREE = "rows_disagree"
    EMPTY = "empty"


class PortalFileError(PaymentError):
    code = "portal_file"

    def __init__(self, problem: PortalProblem, rows: Sequence[int] = ()) -> None:
        super().__init__(problem.value)
        self.problem = problem
        self.rows = tuple(rows[:SHOWN_ROWS])


class PortalKind(str, Enum):
    PAYMENT = "payment"
    REVERSAL = "reversal"
    CHARGE = "charge"
    OTHER = "other"


@dataclass(frozen=True)
class PortalLine:
    """`about` is a receipt that the row names besides its own. Names and phones are not read."""

    receipt: str = field(repr=False)
    at: datetime
    amount: Decimal
    is_out: bool
    kind: PortalKind
    about: str | None = field(default=None, repr=False)

    @property
    def key(self) -> tuple[str, bool, PortalKind]:
        return self.receipt, self.is_out, self.kind


@dataclass(frozen=True)
class PortalStatement:
    """`is_unbroken`: each balance follows from the one before, so no row was taken out or changed
    without care."""

    lines: tuple[PortalLine, ...]
    repeated: int
    not_completed: int
    is_unbroken: bool

    @property
    def begins_at(self) -> datetime:
        return min(line.at for line in self.lines)

    @property
    def ends_at(self) -> datetime:
        return max(line.at for line in self.lines)


def read_statement(text: str, first: date, after: date, shortcode: str | None) -> PortalStatement:
    """Takes all of the file or nothing. Raises PortalFileError."""
    text = text.removeprefix("\ufeff")
    if text.startswith(NOT_TEXT) or "\x00" in text:
        raise PortalFileError(PortalProblem.NOT_A_TABLE)
    if len(text) > MOST_CHARACTERS:
        raise PortalFileError(PortalProblem.TOO_LONG)
    head = "\n".join(text.splitlines()[:ROWS_BEFORE_THE_TABLE])
    named = _SHORT_CODE.search(head)
    if named and shortcode and named.group(1) != shortcode:
        raise PortalFileError(PortalProblem.OTHER_SHORT_CODE)
    lines: dict[tuple[str, bool, PortalKind], PortalLine] = {}
    balances: list[tuple[Decimal, Decimal | None]] = []
    unreadable, foreign, disagree = [], [], []
    repeated = not_completed = 0
    seen: set[tuple[str, ...]] = set()
    for number, row, cells in _rows(text):
        if cells in seen:
            repeated += 1
            continue
        seen.add(cells)
        if row.get("transactionstatus", "completed").casefold() != "completed":
            not_completed += 1
            continue
        line = _line(row)
        if line is None:
            unreadable.append(number)
            continue
        if not first <= line.at.date() < after:
            foreign.append(number)
        if lines.setdefault(line.key, line) != line:
            disagree.append(number)
        balances.append(
            (-line.amount if line.is_out else line.amount, _amount(row.get("balance", "")))
        )
    for problem, rows in (
        (PortalProblem.UNREADABLE_ROWS, unreadable),
        (PortalProblem.WRONG_MONTH, foreign),
        (PortalProblem.ROWS_DISAGREE, disagree),
    ):
        if rows:
            raise PortalFileError(problem, rows)
    if not lines:
        raise PortalFileError(PortalProblem.EMPTY)
    return PortalStatement(tuple(lines.values()), repeated, not_completed, _is_unbroken(balances))


def _rows(text: str) -> Iterator[tuple[int, Mapping[str, str], tuple[str, ...]]]:
    """Each row below the headings with its number in the file."""
    names: list[str] | None = None
    delimiter = max(",;\t", key=text[:5000].count)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    try:
        for count, cells in enumerate(reader):
            if count > MOST_ROWS + ROWS_BEFORE_THE_TABLE:
                raise PortalFileError(PortalProblem.TOO_LONG)
            if names is None:
                found = [re.sub(r"[^a-z]", "", cell.casefold()) for cell in cells]
                if set(_NEEDED) <= set(found):
                    names = found
                elif count >= ROWS_BEFORE_THE_TABLE:
                    break
                continue
            trimmed = tuple(cell.strip() for cell in cells)
            if any(trimmed):
                yield reader.line_num, dict(zip(names, trimmed, strict=False)), trimmed
    except csv.Error:
        raise PortalFileError(PortalProblem.NOT_A_TABLE) from None
    if names is None:
        raise PortalFileError(PortalProblem.NO_HEADINGS)


def _line(row: Mapping[str, str]) -> PortalLine | None:
    receipt, at = row.get("receiptno", ""), _moment(row.get("completiontime", ""))
    came, went = (_amount(row.get(name, "") or "0") for name in ("paidin", "withdrawn"))
    if not _RECEIPT.fullmatch(receipt) or at is None or came is None or went is None:
        return None
    went = abs(went)
    if came < 0 or (came > 0) is (went > 0):
        return None
    is_out, amount = went > 0, went or came
    kind = _kind(row, amount, is_out=is_out)
    return PortalLine(receipt, at, amount, is_out, kind, _about(row, receipt))


def _kind(row: Mapping[str, str], amount: Decimal, *, is_out: bool) -> PortalKind:
    """The details can hold what one of our own staff typed, so they never make a withdrawal look
    harmless. Only M-Pesa's own reason does that, and only for a small one."""
    reason, details = row.get("reasontype", "").casefold(), row.get("details", "").casefold()
    if "revers" in reason or "revers" in details:
        return PortalKind.REVERSAL
    if is_out and "charge" in reason and amount <= MOST_CHARGE:
        return PortalKind.CHARGE
    return PortalKind.OTHER if is_out else PortalKind.PAYMENT


def _about(row: Mapping[str, str], receipt: str) -> str | None:
    text = f"{row.get('linkedtransactionid', '')} {row.get('details', '')}"
    return next(
        (
            word
            for word in _RECEIPT.findall(text)
            if word != receipt and not word.isdigit() and not word.isalpha()
        ),
        None,
    )


def _amount(text: str) -> Decimal | None:
    return Decimal(text.replace(",", "")) if _AMOUNT.fullmatch(text) else None


def _moment(text: str) -> datetime | None:
    for form in _FORMS:
        try:
            return datetime.strptime(text, form).replace(tzinfo=ZONE)
        except ValueError:
            continue
    return None


def _is_unbroken(rows: Sequence[tuple[Decimal, Decimal | None]]) -> bool:
    """With the oldest first or the newest first."""
    known = [(change, balance) for change, balance in rows if balance is not None]
    if len(known) != len(rows):
        return False
    pairs = list(pairwise(known))
    oldest_first = all(before + change == after for (_, before), (change, after) in pairs)
    newest_first = all(before + change == after for (change, after), (_, before) in pairs)
    return oldest_first or newest_first
