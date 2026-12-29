"""How a parcel is named in a text: by its last five digits, or by the whole number."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from uuid import UUID

DIGITS_SHOWN = 5
LISTED = 3


@dataclass(frozen=True)
class ParcelNumber:
    parcel_id: UUID
    digits: str = field(repr=False)
    is_new: bool = False
    """The recipient was not sent the whole number yet. Without it nobody can find their parcel."""
    is_warned: bool = True
    """A text about it has said that we never send payment links."""

    @property
    def end(self) -> str:
        """People tell their parcels apart by it."""
        return self.digits[-DIGITS_SHOWN:]

    @property
    def whole(self) -> str:
        """In the groups that the label and the page show."""
        return f"{self.digits[:4]} {self.digits[4:8]} {self.digits[8:]}"


@dataclass(frozen=True)
class Naming:
    parcel: str = field(repr=False)
    parcels: str = field(repr=False)
    given_whole: Sequence[UUID] = ()


def namings(numbers: Sequence[ParcelNumber], *, whole_if_it_fits: bool) -> Iterator[Naming]:
    """The best one first. The last has to do."""
    if len(numbers) > 1:
        yield from _lists(numbers)
        return
    for number in numbers:
        if number.is_new or whole_if_it_fits:
            yield Naming(number.whole, number.whole, (number.parcel_id,))
        if not number.is_new:
            yield Naming(number.end, number.end)


def _lists(numbers: Sequence[ParcelNumber]) -> Iterator[Naming]:
    """As many new ones whole as fit. The next message about one of the others makes up for it."""
    ordered = sorted(numbers, key=lambda number: not number.is_new)
    listed, more = ordered[:LISTED], len(ordered) - LISTED
    for whole in range(sum(number.is_new for number in listed), -1, -1):
        names = [n.whole if place < whole else n.end for place, n in enumerate(listed)]
        text = ", ".join(names) + (f" +{more}" if more > 0 else "")
        yield Naming(names[0], text, [number.parcel_id for number in listed[:whole]])
