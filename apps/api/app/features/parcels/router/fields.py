"""Limits on what a client may send. A length here is the only limit on a text column."""

import unicodedata
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, Field

LINE_BREAKS = "\n\r\t"


def _printable(text: str) -> str:
    """Control characters have no place in a label, and the database refuses the zero byte."""
    if any(unicodedata.category(mark) == "Cc" and mark not in LINE_BREAKS for mark in text):
        raise ValueError("remove the control characters")
    return text


Name = Annotated[str, Field(min_length=1, max_length=120), AfterValidator(_printable)]
Phone = Annotated[str, Field(min_length=7, max_length=24), AfterValidator(_printable)]
Email = Annotated[
    str,
    Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
    AfterValidator(_printable),
]
Description = Annotated[str, Field(min_length=1, max_length=200), AfterValidator(_printable)]
Note = Annotated[str, Field(max_length=500), AfterValidator(_printable)]
Reason = Annotated[str, Field(min_length=1, max_length=1000), AfterValidator(_printable)]
AddressText = Annotated[str, Field(min_length=3, max_length=500), AfterValidator(_printable)]
Landmark = Annotated[str, Field(min_length=1, max_length=200), AfterValidator(_printable)]
Area = Annotated[str, Field(min_length=1, max_length=200), AfterValidator(_printable)]
SearchText = Annotated[str, Field(max_length=120), AfterValidator(_printable)]
Version = Annotated[int, Field(ge=1, le=2_147_483_646, strict=True)]
Millimetres = Annotated[int, Field(ge=1, le=5_000, strict=True)]
Grams = Annotated[int, Field(ge=1, le=1_000_000, strict=True)]
Amount = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
