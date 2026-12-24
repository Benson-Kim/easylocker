from typing import Annotated

from fastapi import Depends, Query
from pydantic import ConfigDict, Field

from app.shared.errors import ValidationFailed
from app.shared.http.dependencies import RequestModel
from easylocker_rules import ParcelSize

LONGEST_MM = 10_000
HEAVIEST_G = 1_000_000

Millimetres = Annotated[int, Field(ge=1, le=LONGEST_MM, strict=True)]
Grams = Annotated[int, Field(ge=1, le=HEAVIEST_G, strict=True)]
MillimetresQuery = Annotated[int | None, Query(ge=1, le=LONGEST_MM)]


class Size(RequestModel):
    model_config = ConfigDict(from_attributes=True)

    length_mm: Millimetres
    width_mm: Millimetres
    height_mm: Millimetres
    weight_g: Grams

    def to_rule(self) -> ParcelSize:
        return ParcelSize(self.length_mm, self.width_mm, self.height_mm, self.weight_g)


def fits_parcel(
    length_mm: MillimetresQuery = None,
    width_mm: MillimetresQuery = None,
    height_mm: MillimetresQuery = None,
    weight_g: Annotated[int | None, Query(ge=1, le=HEAVIEST_G)] = None,
) -> ParcelSize | None:
    if length_mm and width_mm and height_mm and weight_g:
        return ParcelSize(length_mm, width_mm, height_mm, weight_g)
    if length_mm or width_mm or height_mm or weight_g:
        raise ValidationFailed("Send all three sides and the weight.", code="incomplete_size")
    return None


FitsParcel = Annotated[ParcelSize | None, Depends(fits_parcel)]
